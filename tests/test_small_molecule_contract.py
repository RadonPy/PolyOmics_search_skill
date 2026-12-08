"""Synthetic class cohorts exercised through the same checks as public Live."""

import asyncio
from copy import deepcopy
from uuid import UUID

import pytest

import check_live_mcp as live
from check_small_molecule import SMALL, dp_is_searchable, small_molecule_status
from test_similarity_contract import outcome, row


REVISION = "a" * 40
CATALOG = {
    "fields": [{"name": "DP", "dtype": "INTEGER", "searchable": True}],
    "polymer_class_codes": [SMALL, "CELL"],
    "polymer_class_definitions": {SMALL: {"source_field": "DP", "operator": "equals", "value": 1}},
}
DATA = [
    {"UUID": str(UUID(int=i)), "DP": dp, "search_smiles": "CCO",
     "density": density, "polymer_class": cls}
    for i, (dp, density, cls) in enumerate(
        [(1, 1.1, 23), (1, None, None), (1, 1.2, None), (2, 1.3, 23), (None, 1.5, 23)], 1
    )
]


class ClassCohort:
    def __init__(self, fault=None, overlap=True):
        self.calls = []
        self.rows = deepcopy(DATA)
        if not overlap:
            self.rows[0]["polymer_class"] = None
        self.fault = fault

    async def __call__(self, name, args):
        request = args["request"]
        self.calls.append((name, request))
        rows = self.rows
        classes = request.get("polymer_classes", [])
        if classes:
            matches = {"SMALL_MOLECULE": lambda row: row["DP"] == 1,
                       "CELL": lambda row: row["polymer_class"] == 23}
            check = all if request.get("class_logic") == "all" else any
            rows = [row for row in rows if check(matches[code](row) for code in classes)]
        rules = request.get("property_filters", [])
        for rule in rules:
            key = rule["field"]
            rows = [row for row in rows if row[key] is not None and row[key] >= rule["min"]
                    and row[key] <= rule.get("max", float("inf"))]
        total = len(rows)
        meta = {"dataset_revision": REVISION, "count_is_exact": True}
        if name == "aggregate_polymers":
            return {**meta, "matching_record_count": total + (self.fault == "aggregate_count"),
                    "groups": [{"matching_record_count": total, "properties": {
                        "density": {"non_null_count": sum(row["density"] is not None for row in rows)}}}]}
        if self.fault == "revision":
            meta["dataset_revision"] = "b" * 40
        if self.fault == "numeric_count" and rules == [{"field": "DP", "min": 1, "max": 1}]:
            rows, total = rows[:2], 2
        rows = deepcopy(rows[:request["limit"]])
        if self.fault == "row_type":
            rows[0]["DP"] = True
        if self.fault == "missing_uuid":
            rows[0]["UUID"] = None
        return {**meta, "results": rows, "total_matches": total, "returned_count": len(rows),
                "has_more": len(rows) < total}


@pytest.mark.parametrize("overlap", [True, False])
def test_sm02_to_sm06_and_sm11_counts_and_dp_bounds(overlap):
    call = ClassCohort(overlap=overlap)
    report = {"checks": {}, "dataset_revision": REVISION}
    rows, total = asyncio.run(live.verify_small_molecule(call, report, CATALOG))
    assert total == len(rows) == 3
    assert report["checks"]["SM-04"] == {"cohort": 3, "finite_density": 2}
    assert report["checks"]["SM-05"]["matched"] == 2
    assert report["checks"]["SM-06"]["all"] == int(overlap)
    assert report["checks"]["SM-11"]["matched"] == 1
    assert call.calls[-1][1]["property_filters"] == [{"field": "DP", "min": 2}]
    assert "property_filters" not in call.calls[0][1]


def test_sm01_class_definition_and_no_boolean_field():
    assert small_molecule_status(CATALOG, "require") == "checking"
    bad = deepcopy(CATALOG)
    bad["polymer_class_codes"].append(SMALL)
    with pytest.raises(live.CheckFailure, match="Invalid SMALL_MOLECULE"):
        small_molecule_status(bad, "auto")


@pytest.mark.parametrize("value", [True, "1", None, 2])
def test_sm12_wrong_definition_types(value):
    metadata = deepcopy(CATALOG)
    metadata["polymer_class_definitions"][SMALL]["value"] = value
    with pytest.raises(live.CheckFailure, match="Invalid SMALL_MOLECULE"):
        small_molecule_status(metadata, "auto")


def test_sm12_missing_definition():
    with pytest.raises(live.CheckFailure, match="Invalid SMALL_MOLECULE"):
        small_molecule_status({**CATALOG, "polymer_class_definitions": {}}, "require")


@pytest.mark.parametrize("fault,diagnostic", [
    ("row_type", "Invalid SMALL_MOLECULE search row"), ("missing_uuid", "Invalid SMALL_MOLECULE search row"),
    ("revision", "changed Dataset revision"), ("numeric_count", "class searches disagree"),
    ("aggregate_count", "aggregate count disagrees"),
])
def test_sm12_bad_rows_counts_and_snapshot(fault, diagnostic):
    with pytest.raises(live.CheckFailure, match=diagnostic):
        asyncio.run(live.verify_small_molecule(ClassCohort(fault), {"checks": {}, "dataset_revision": REVISION}, CATALOG))


@pytest.mark.parametrize("field,searchable", [
    ({"name": "DP", "dtype": "DOUBLE", "searchable": True}, True),
    ({"name": "DP", "dtype": "DECIMAL(8,0)", "searchable": True}, True),
    ({"name": "DP", "dtype": "VARCHAR", "searchable": True}, False),
    ({"name": "DP", "dtype": "DOUBLE", "searchable": False}, False),
    (None, False),
])
def test_sm07_sm08_unadvertised_class_and_dp_capability(field, searchable):
    info = {"fields": [field] if field else [], "polymer_class_codes": []}
    assert small_molecule_status(info, "auto") == "not_available"
    assert small_molecule_status(info, "off") == "off"
    assert dp_is_searchable(info) is searchable


def test_sm11_double_dp_does_not_establish_integrality():
    info = {**CATALOG, "fields": [{"name": "DP", "dtype": "DOUBLE", "searchable": True}]}
    call = ClassCohort()
    report = {"checks": {}, "dataset_revision": REVISION}
    asyncio.run(live.verify_small_molecule(call, report, info))
    assert report["checks"]["SM-11"]["status"] == "skipped"
    assert not any(req.get("property_filters") == [{"field": "DP", "min": 2}] for _, req in call.calls)


@pytest.mark.parametrize("indexed", [0, 1])
def test_sm09_sm10_similarity_error_and_coverage(indexed):
    calls = []

    async def call(name, args, expected_error=None):
        calls.append((name, args["request"], expected_error))
        hits = [row("a", 1)] if indexed else []
        return outcome(hits, filtered=3, indexed=indexed, matched=indexed, structures=indexed)

    report = {"checks": {}}
    asyncio.run(live.verify_small_similarity(call, report, 3, live.check_similarity_counts))
    assert calls[0] == (live.SIMILAR, {"query": "CCO", "query_format": "repeat_smiles"}, "UNSUPPORTED_QUERY_STRUCTURE")
    assert calls[1][1]["polymer_classes"] == [SMALL]
    assert report["checks"]["SM-10"]["indexed_filtered_record_count"] == indexed
    with pytest.raises(live.CheckFailure, match="cohort differ"):
        asyncio.run(live.verify_small_similarity(call, {"checks": {}}, 4, live.check_similarity_counts))
