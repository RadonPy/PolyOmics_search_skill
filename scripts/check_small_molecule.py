"""Check the public numeric DP class and its search and index contracts."""

import math
from uuid import UUID

from live_contract import require


SMALL = "SMALL_MOLECULE"
INTEGER_TYPES = {
    "TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT",
    "UTINYINT", "USMALLINT", "UINTEGER", "UBIGINT", "UHUGEINT",
}
FIELDS = ["UUID", "DP", "search_smiles", "density"]


def numeric(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def dp_field(info):
    return next((field for field in info.get("fields", []) if field["name"] == "DP"), {})


def dp_is_searchable(info):
    field = dp_field(info)
    dtype = field.get("dtype", "")
    return field.get("searchable") is True and (
        dtype in INTEGER_TYPES | {"FLOAT", "DOUBLE"} or dtype.startswith("DECIMAL(")
    )


def small_molecule_status(info, mode):
    if mode == "off":
        return "off"
    codes = info.get("polymer_class_codes", [])
    if SMALL not in codes:
        return "not_available"
    definition = info.get("polymer_class_definitions", {}).get(SMALL, {})
    value = definition.get("value")
    require(codes.count(SMALL) == 1 and definition.get("source_field") == "DP"
            and definition.get("operator") == "equals" and numeric(value) and value == 1
            and dp_is_searchable(info), "Invalid SMALL_MOLECULE definition or DP field")
    return "checking"


def valid_uuid(value):
    if not isinstance(value, str):
        return False
    try:
        return str(UUID(value)) == value.lower()
    except ValueError:
        return False


def checked_rows(reply, limit):
    rows, total = reply["results"], reply["total_matches"]
    require(type(total) is int and total >= 0 and reply["count_is_exact"] is True
            and len(rows) == min(limit, total) == reply["returned_count"]
            and reply["has_more"] is (total > len(rows)), "Small-molecule search counts disagree")
    return rows, total


async def verify_small_molecule(call, report, info):
    checks = report["checks"]
    checks["SM-01"] = True
    cohort = {"polymer_classes": [SMALL]}
    view = {"fields": FIELDS, "limit": 3, "include_total_count": True}

    async def search(filters):
        reply = await call("search_polymers", {"request": {**view, **filters}})
        require(reply.get("dataset_revision") == report["dataset_revision"],
                "Small-molecule search changed Dataset revision")
        return checked_rows(reply, view["limit"])

    rows, total = await search(cohort)
    require(len(rows) == 3 and all(valid_uuid(row.get("UUID")) and numeric(row.get("DP"))
            and row["DP"] == 1 and "search_smiles" in row and "density" in row for row in rows)
            and len({row["UUID"] for row in rows}) == len(rows), "Invalid SMALL_MOLECULE search row")
    checks["SM-02"] = {"matched": total, "returned": len(rows)}
    bounds = {"property_filters": [{"field": "DP", "min": 1, "max": 1}]}
    numeric_rows, numeric_total = await search(bounds)
    require(numeric_total == total and numeric_rows == rows, "Numeric DP and class searches disagree")
    checks["SM-03"] = True
    aggregate = await call("aggregate_polymers", {"request": {**cohort, "properties": ["density"],
                                                            "statistics": ["min", "max", "mean"]}})
    require(aggregate.get("dataset_revision") == report["dataset_revision"]
            and aggregate["count_is_exact"] is True
            and aggregate["matching_record_count"] == total, "Small-molecule aggregate count disagrees")
    groups = aggregate["groups"]
    require(len(groups) == 1 and groups[0]["matching_record_count"] == total,
            "Small-molecule aggregate group count disagrees")
    density_count = groups[0]["properties"]["density"]["non_null_count"]
    require(type(density_count) is int and 0 <= density_count <= total, "Invalid finite density count")
    checks["SM-04"] = {"cohort": total, "finite_density": density_count}
    filtered, count = await search({**cohort, "property_filters": [{"field": "density", "min": 0}]})
    require(count <= total and all(numeric(row.get("DP")) and row["DP"] == 1
            and numeric(row.get("density")) and row["density"] >= 0 for row in filtered),
            "Small-molecule density filter disagrees")
    checks["SM-05"] = {"matched": count}
    require("CELL" in info["polymer_class_codes"], "CELL is missing from the class catalog")
    cell_view = {"fields": [*FIELDS, "polymer_class"]}
    cell_rows, cell_total = await search({"polymer_classes": ["CELL"], **cell_view})
    pair = {"polymer_classes": [SMALL, "CELL"], **cell_view}
    union_rows, union = await search({**pair, "class_logic": "any"})
    common_rows, common = await search({**pair, "class_logic": "all"})

    def is_small(row):
        return numeric(row.get("DP")) and row["DP"] == 1

    def is_cell(row):
        return row.get("polymer_class") == 23

    require(all(map(is_cell, cell_rows)) and all(is_cell(row) or is_small(row) for row in union_rows)
            and all(is_cell(row) and is_small(row) for row in common_rows)
            and 0 <= common <= min(total, cell_total) and union == total + cell_total - common,
            "Small-molecule CELL class union or intersection disagrees")
    checks["SM-06"] = {"cell": cell_total, "any": union, "all": common}
    field = dp_field(info)
    # DOUBLE alone does not advertise that the scientific value is integral.
    if field.get("dtype") in INTEGER_TYPES:
        polymers, polymer_count = await search({"property_filters": [{"field": "DP", "min": 2}]})
        require(all(numeric(row.get("DP")) and row["DP"] >= 2 for row in polymers),
                "Explicit DP minimum returned an ineligible record")
        checks["SM-11"] = {"matched": polymer_count}
    else:
        checks["SM-11"] = {"status": "skipped", "reason": "DP integrality is not advertised by its dtype"}
    report["small_molecule_status"] = "validated"
    return rows, total


async def verify_small_similarity(call, report, total, check_counts):
    await call("search_similar_polymers", {"request": {"query": "CCO", "query_format": "repeat_smiles"}},
               expected_error="UNSUPPORTED_QUERY_STRUCTURE")
    report["checks"]["SM-09"] = {"error_code": "UNSUPPORTED_QUERY_STRUCTURE"}
    request = {"query": "*CC*", "polymer_classes": [SMALL], "query_format": "repeat_smiles", "limit": 3}
    result = await call("search_similar_polymers", {"request": request})
    check_counts(result, request)
    require(result["filtered_record_count"] == total, "Small-molecule index and search cohort differ")
    report["checks"]["SM-10"] = {key: result[key] for key in (
        "filtered_record_count", "indexed_filtered_record_count",
        "excluded_filtered_record_count", "matching_record_count",
    )}
