import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from collections import Counter

import httpx
import jsonschema
import pytest

import check_live_mcp as live


SNAPSHOT = Path(__file__).parent / "fixtures/live_similarity_input_schemas.json"
REVISION = "a" * 40
FIELDS = {
    "polymer_class_codes": ["PEST", "CELL"],
    "polymer_class_definitions": {"CELL": {"source_field": "polymer_class", "operator": "equals", "value": 23}},
}
PROVENANCE = dict.fromkeys(("index_release_id", "index_manifest_sha256", "index_dataset_revision",
                            "index_verified_revision", "build_source_revision", "source_file_sha256"), REVISION)


def test_documented_requests_match_captured_live_inputs():
    capture = json.loads(SNAPSHOT.read_bytes())
    schemas = capture["input_schemas"]
    assert set(schemas) == live.SEARCH | live.EVIDENCE | live.SIMILARITY
    assert all(jsonschema.Draft202012Validator.check_schema(schema) is None for schema in schemas.values())
    captured_draw = json.loads((SNAPSHOT.parent / "depiction_descriptors.json").read_bytes())
    all_schemas = {**schemas, **{item["name"]: item["inputSchema"] for item in captured_draw["tools"]}}
    receipt = {}
    assert live.validate_examples(all_schemas, receipt=receipt) == 9
    assert Counter(receipt["validated_tools"]) == {
        "search_polymers": 3, "aggregate_polymers": 2, "search_similar_polymers": 2,
        "draw_chemical_structure": 1, "render_chemical_structure": 1,
    }
    assert not receipt["skipped"]
    assert live.validate_examples(schemas, excluded=dict.fromkeys(live.DEPICTION, "Legacy capture"),
                                  small_enabled=False) == 5
    similarity = schemas[live.SIMILAR]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.Draft202012Validator(similarity).validate({"query": "*CC*"})
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.Draft202012Validator(similarity).validate({"request": {"query": "*CC*", "limit": 101}})


def outcome(results=(), *, filtered=0, indexed=0, matched=0, structures=0, unique=True):
    warnings = [{"code": "STRUCTURAL_SIMILARITY_SCOPE"}]
    if not indexed:
        warnings.append({"code": "NO_INDEXED_CANDIDATES"})
    excluded = filtered - indexed
    total = structures if unique else matched
    return {
        **PROVENANCE, "ok": True, "query": {"structure_id": "a", "canonical_search_smiles": "*CCCCCC*"},
        "results": list(results), "filtered_record_count": filtered, "indexed_filtered_record_count": indexed,
        "excluded_filtered_record_count": excluded, "excluded_filtered_by_status": {"INVALID_SMILES": excluded} if excluded else {},
        "matching_record_count": matched, "matching_structure_count": structures, "total_matches": total,
        "count_is_exact": True, "returned_count": len(results), "has_more": len(results) < total, "warnings": warnings,
    }


def row(structure_id, number, **overrides):
    return {"structure_id": structure_id, "UUID": f"synthetic-{number}", "file_row_number": number,
            "similarity": 1.0, "density": 1.0, **overrides}


@pytest.mark.parametrize(("filtered", "indexed", "expected_warning"), [(0, 0, True), (4, 0, True), (4, 2, False)])
def test_successful_zero_cohorts_preserve_scope(filtered, indexed, expected_warning):
    answer = outcome(filtered=filtered, indexed=indexed)
    warnings = live.check_similarity_counts(answer, {"min_similarity": 0.9})
    assert ("NO_INDEXED_CANDIDATES" in warnings) is expected_warning
    assert answer["excluded_filtered_record_count"] == filtered - indexed


def test_scores_of_one_at_distinct_structures_and_truncated_physical_results():
    request = {"min_similarity": 1, "exclude_self": True, "unique_structures": False, "limit": 1}
    answer = outcome([row("b", 1)], filtered=3, indexed=3, matched=2, structures=1, unique=False)
    live.check_similarity_counts(answer, request)
    assert answer["has_more"] and answer["results"][0]["similarity"] == 1
    with pytest.raises(live.CheckFailure, match="excluded query"):
        live.check_similarity_counts({**answer, "results": [row("a", 0)]}, request)
    with pytest.raises(live.CheckFailure, match="threshold or ranking"):
        live.check_similarity_counts({**answer, "results": [row("b", 1, similarity=0.5)]}, request)


@pytest.mark.parametrize("eligible_cell", [False, True])
def test_lazy_loading_equivalent_formats_and_cell_different_index_coverages(eligible_cell):
    trace = []

    async def call(name, args, expected_error=None):
        request = args.get("request", {})
        trace.append((name, request))
        classes = request.get("polymer_classes", [])
        if name == "search_polymers":
            total = {"all": 1, "any": 3}[request["class_logic"]] if "PEST" in classes else 2
            return {"total_matches": total, "results": [{"polymer_class": 23}]}
        if name == "aggregate_polymers":
            return {"matching_record_count": 2, "groups": [{"group": "CELL", "matching_record_count": 2}]}
        if name == live.METHODS:
            state = "ready" if any(item[0] == live.SIMILAR for item in trace) else "not_loaded"
            return {"methods": [{"method": live.PERIODIC, "state": state, "index_release_id": REVISION,
                                 "query_formats": ["repeat_smiles", "search_smiles", "uuid"],
                                 "fingerprint": {"radius": 2, "n_bits": 2048, "include_chirality": False}}]}
        if expected_error:
            assert request["query"] == "*/C=C/*" and expected_error == "UNSUPPORTED_QUERY_STRUCTURE"
            return {"error": {"details": {"reason": "UNSUPPORTED_TERMINAL_STEREO"}}}
        if classes:
            return (outcome([row("z", 3, polymer_class=23)], filtered=2, indexed=1, matched=1, structures=1)
                    if eligible_cell else outcome(filtered=2))
        if "structure" in request:
            assert request["text_filters"][0]["value"] == "synthetic-0"
            return outcome([row("a", 0)], filtered=1, indexed=1, matched=1, structures=1)
        if request.get("exclude_self"):
            return outcome([row("b", 1)], filtered=2, indexed=2, matched=1, structures=1, unique=False)
        return outcome([row("a", 0), row("b", 1)], filtered=2, indexed=2, matched=2, structures=2)

    report = {"checks": {}, "dataset_revision": REVISION}
    asyncio.run(live.verify_similarity(call, report, FIELDS))
    assert report["similarity_status"] == "validated"
    assert report["checks"]["L17_cell_similarity"]["indexed_rows"] == int(eligible_cell)
    search = [(name, args) for name, args in trace if name in live.SIMILARITY]
    assert search[0][0] == live.METHODS and search[1][1]["query_format"] == "repeat_smiles"
    assert (search[2][1]["query"], search[2][1]["query_format"]) == ("*CCCCCC*", "search_smiles")
    assert (search[3][1]["query"], search[3][1]["query_format"]) == ("synthetic-0", "uuid")
    assert all("cursor" not in args for _, args in search)


def test_only_a_boolean_domain_envelope_counts_as_a_response():
    result = SimpleNamespace(isError=False, structuredContent={"ok": False, "error": {"code": "INVALID_STRUCTURE"}}, content=[])
    assert live.unpack(result)["ok"] is False
    for bad in (SimpleNamespace(isError=True, structuredContent={"ok": True}, content=[]),
                SimpleNamespace(isError=False, structuredContent=None, content=[])):
        with pytest.raises(live.CheckFailure):
            live.unpack(bad)


def test_cell_flag_cannot_substitute_for_the_advertised_numeric_class():
    info = {"polymer_class_codes": ["PEST"], "fields": [{"name": "class_CELL", "dtype": "BOOLEAN"}]}

    async def unexpected(*args):
        raise AssertionError("A missing class must be detected before sending a request.")

    with pytest.raises(live.CheckFailure, match="CELL class definition"):
        asyncio.run(live.verify_similarity(unexpected, {"checks": {}}, info))


@pytest.mark.parametrize("state", ["disabled", "missing", "incompatible", "unavailable"])
def test_unavailable_similarity_method_is_reported_without_retry(state):
    calls = []

    async def call(name, args):
        calls.append(name)
        if name == "search_polymers":
            return {"total_matches": 0, "results": []}
        if name == "aggregate_polymers":
            return {"matching_record_count": 0, "groups": [{"group": "CELL", "matching_record_count": 0}]}
        assert name == live.METHODS
        return {"methods": [{"method": live.PERIODIC, "state": state}]}

    with pytest.raises(live.CheckFailure, match="method is unavailable"):
        asyncio.run(live.verify_similarity(call, {"checks": {}}, FIELDS))
    assert live.SIMILAR not in calls and calls.count(live.METHODS) == 1


@pytest.mark.parametrize("failure", [live.CheckFailure("Dataset changed"), httpx.ConnectError("offline")])
def test_method_or_transport_failure_cannot_become_a_successful_zero(failure):
    async def call(*args):
        raise failure

    report = {"checks": {}}
    with pytest.raises(type(failure)):
        asyncio.run(live.verify_similarity(call, report, FIELDS))
    assert "L17_cell_similarity" not in report["checks"] and "similarity_status" not in report


@pytest.mark.parametrize("name,payload,schemas,info,diagnostic", [
    ("draw", {"request": {"smiles": "CCO"}}, {"draw": {"type": "object", "required": ["smiles"]}}, None, None),
    ("draw", {"smiles": "CCO", "extra": True}, {"draw": {"properties": {"smiles": {"type": "string"}}}}, None, "unknown"),
    ("missing", {}, {}, None, "missing"),
    ("search", {"request": {"fields": ["MISSING"]}}, {"search": {"properties": {"request": {
        "properties": {"fields": {"type": "array"}}}}}}, {"fields": [], "polymer_class_codes": []}, "absent"),
    ("search", {"request": {"polymer_classes": ["MISSING"]}}, {"search": {"properties": {"request": {
        "properties": {"polymer_classes": {"type": "array"}}}}}}, {"fields": [], "polymer_class_codes": []}, "absent"),
])
def test_example_checker_rejects_wrappers_unknown_arguments_and_missing_catalog(monkeypatch, name, payload, schemas, info, diagnostic):
    monkeypatch.setattr(live, "request_examples", lambda: iter([(name, payload)]))
    if diagnostic is None:
        with pytest.raises(jsonschema.ValidationError):
            live.validate_examples(schemas, info)
    else:
        with pytest.raises(live.CheckFailure, match=diagnostic):
            live.validate_examples(schemas, info)
