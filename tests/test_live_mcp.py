import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import jsonschema
from mcp import types
import pytest

import check_live_mcp as live
from check_evidence import DIRECT, INDIRECT, VALIDATION
from fixtures.synthetic_evidence_v15 import SOURCE, TARGET, STAMP, catalog, comparison, member
from test_depiction_contract import Resources, TOOLS, sdk_result
from test_small_molecule_contract import CATALOG as SMALL_CATALOG


INPUTS = json.loads((Path(__file__).parent / "fixtures/live_similarity_input_schemas.json").read_bytes())["input_schemas"]
INFO = {"fields": [{"name": name} for name in ("UUID", "DP", "density", "search_smiles", "thermal_conductivity", "polymer_class", "smiles_list")],
        "polymer_class_codes": ["PEST", "CELL", "PIMD"]}
INFO["fields"][1].update(dtype="DOUBLE", searchable=True)


class FakeSession(Resources):
    def __init__(self, available=live.EVIDENCE, *, fault=None):
        super().__init__()
        self.names = sorted(live.SEARCH | set(available))
        self.calls = []
        self.fault = fault

    async def list_tools(self, cursor=None):
        names = self.names[4:] if cursor else self.names[:4]
        tools = [TOOLS[name].model_copy(deep=True) if name in TOOLS else
                 types.Tool(name=name, inputSchema=INPUTS[name]) for name in names]
        if self.fault == "output_schema":
            for tool in tools:
                tool.outputSchema = {"type": "object", "required": ["intentionally_missing"]}
        return SimpleNamespace(tools=tools, nextCursor="page2" if cursor is None else None)

    async def call_tool(self, name, arguments):
        self.calls.append(name)
        if name in TOOLS:
            smiles = arguments["smiles"]
            return sdk_result(name, smiles, code="INVALID_STRUCTURE" if smiles == "invalid(" else None)
        if name == "search_polymers":
            return types.CallToolResult(content=[], structuredContent={
                "ok": True, "dataset_revision": "different-MD-revision", "results": [{}], "returned_count": 1,
            })
        if self.fault == "network":
            raise httpx.ConnectError("private payload must never enter the report")
        if name == live.CATALOG:
            out = catalog()
            if self.fault == "empty":
                out["record_counts"] = dict.fromkeys(out["record_counts"], 0)
        elif name == live.DETAIL:
            identifier = arguments["evidence_id"]
            known = {value["record"]["evidence_id"]: value for value in (comparison(DIRECT), comparison(INDIRECT), member())}
            out = known.get(identifier, {"ok": False, "error": {"code": "NOT_FOUND"}})
            if self.fault == "fit" and identifier == "synthetic:" + INDIRECT:
                out["record"]["linear_fit"]["scope"] = "unknown_scale"
            if self.fault == "wrong_error" and not out["ok"]:
                out["error"]["code"] = "OTHER"
        else:
            kind = arguments.get("evidence_type")
            out = {**STAMP, "items": [], "total_matches": 0, "status": "no_records", "next_cursor": None, "offset": 0}
            if "experimental_property_id" in arguments and arguments["experimental_property_id"] != TARGET:
                out = {"ok": False, "error": {"code": "UNKNOWN_PROPERTY"}}
            elif kind == DIRECT:
                out.update(items=[comparison(DIRECT)["record"]], total_matches=1, property_resolutions={
                    "md_property_id": {"resolved_property_id": SOURCE},
                })
            elif kind == INDIRECT:
                rows = [comparison(INDIRECT)["record"] for _ in range(3)]
                rows[1]["evidence_id"] += ":2"
                rows[2]["evidence_id"] += ":3"
                if "cursor" in arguments or "filters" in arguments:
                    out.update(items=rows[2:], total_matches=3, offset=2)
                    if self.fault == "cursor_loop":
                        out["next_cursor"] = "next"
                else:
                    out.update(items=rows[:2], total_matches=3, next_cursor="next")
                if self.fault == "revision":
                    out["evidence_dataset_revision"] = "a" * 40
        if name == live.CATALOG:
            return SimpleNamespace(isError=False, structuredContent=None,
                                   content=[SimpleNamespace(type="text", text=json.dumps(out))])
        return SimpleNamespace(isError=False, structuredContent=out, content=[])


@pytest.fixture
def fake_live(monkeypatch, tmp_path):
    base = tmp_path / "baseline.json"
    base.write_text(json.dumps({"tools": {name: live.fingerprint(INPUTS[name]) for name in live.SEARCH}}))
    monkeypatch.setattr(live, "BASELINE", base)
    async def md(call, report, include_smarts):
        report["dataset_revision"] = "different-MD-revision"
        return INFO
    monkeypatch.setattr(live, "verify_md", md)
    return live


def test_fake_session_uses_all_evidence_tools_and_local_guard(fake_live):
    session, report = FakeSession(), {}
    asyncio.run(live.verify_session(session, report, False, "require"))
    assert report["evidence_status"] == "validated"
    assert set(session.calls) == live.EVIDENCE
    assert report["checks"]["L08_independent_validation"] == "not_provided"
    assert report["checks"]["L07_member_validation"]["members"] == 471
    with pytest.raises(live.CheckFailure, match="validator rejected"):
        asyncio.run(live.verify_session(FakeSession(fault="fit"), {}, False, "require"))


@pytest.mark.parametrize("available,mode,status,failed", [
    ([], "auto", "not_deployed", False),
    ([], "require", "not_deployed", True),
    ([live.CATALOG], "auto", "partial_deployment", True),
    ([live.CATALOG, live.DETAIL], "require", "partial_deployment", True),
    (live.EVIDENCE, "off", "off", False),
])
def test_discovery_modes(fake_live, available, mode, status, failed):
    report, session = {}, FakeSession(available)
    if failed:
        with pytest.raises(live.CheckFailure):
            asyncio.run(live.verify_session(session, report, False, mode))
    else:
        asyncio.run(live.verify_session(session, report, False, mode))
    assert report["evidence_status"] == status and not session.calls


@pytest.mark.parametrize(("available", "mode", "expected"), [
    (set(), "require", "not_deployed"),
    ({live.METHODS}, "auto", "partial_deployment"),
])
def test_similarity_discovery_fails_when_required_or_partial(fake_live, available, mode, expected):
    report = {}
    with pytest.raises(live.CheckFailure, match="[Ss]imilarity tools"):
        asyncio.run(live.verify_session(FakeSession(available), report, False, "off", mode))
    assert report["similarity_status"] == expected


def test_empty_catalog_checks_search_but_fails_release_gate(fake_live):
    session, report = FakeSession(fault="empty"), {}
    asyncio.run(live.verify_session(session, report, False, "auto"))
    assert report["evidence_status"] == "empty_catalog" and session.calls == [live.CATALOG, live.FIND]
    with pytest.raises(live.CheckFailure, match="no public records"):
        asyncio.run(live.verify_session(session, {}, False, "require"))


@pytest.mark.parametrize("fault,failure", [
    ("revision", live.CheckFailure), ("cursor_loop", live.CheckFailure),
    ("output_schema", jsonschema.ValidationError), ("wrong_error", live.CheckFailure),
])
def test_contract_errors_fail_release_gate(fake_live, fault, failure):
    with pytest.raises(failure):
        asyncio.run(live.verify_session(FakeSession(fault=fault), {}, False, "require"))


def test_cli_network_failure_is_redacted_and_nonzero(monkeypatch, tmp_path):
    destination = tmp_path / "receipt.json"
    async def offline(*args):
        raise httpx.ConnectError("private payload must never enter the report")
    monkeypatch.setattr(live, "verify", offline)
    monkeypatch.setattr(live.sys, "argv", ["check_live_mcp.py", "--evidence", "require", "--output", str(destination)])
    with pytest.raises(SystemExit) as exit_error:
        live.main()
    receipt = json.loads(destination.read_bytes())
    assert exit_error.value.code == 1 and receipt["evidence_status"] == "unreachable" and receipt["ok"] is False
    assert "private payload" not in destination.read_text()


@pytest.mark.parametrize(("mode", "advertised", "status", "fails"), [
    ("auto", set(), "not_deployed", False),
    ("require", set(), "not_deployed", True),
    ("off", set(), "off", False),
    ("auto", {"draw_chemical_structure"}, "partial_deployment", True),
    ("require", {"render_chemical_structure"}, "partial_deployment", True),
    ("off", {"draw_chemical_structure"}, "off", False),
    ("off", live.DEPICTION, "off", False),
    ("auto", live.DEPICTION, "validated", False),
    ("require", live.DEPICTION, "validated", False),
])
def test_dp14_session_depiction_modes_and_linked_skips(fake_live, mode, advertised, status, fails):
    report, session = {}, FakeSession(advertised)
    run = live.verify_session(session, report, False, "off", depiction=mode)
    if fails:
        with pytest.raises(live.CheckFailure, match="[Dd]epiction tools|some depiction tools"):
            asyncio.run(run)
    else:
        asyncio.run(run)
    assert report["depiction_status"] == status
    if status == "validated":
        assert report["checks"]["DP-03"]["status"] == report["checks"]["DP-04"]["status"] == "skipped"
        assert report["checks"]["DP-10"] is True
        assert {"draw_chemical_structure", "render_chemical_structure"} <= set(session.calls)
    else:
        assert not session.calls


@pytest.mark.parametrize(("mode", "status", "fails"), [
    ("auto", "not_available", False), ("off", "off", False), ("require", "not_available", True),
])
def test_sm07_session_small_molecule_modes(fake_live, mode, status, fails):
    report = {}
    run = live.verify_session(FakeSession([]), report, False, "off", small_molecule=mode)
    if fails:
        with pytest.raises(live.CheckFailure, match="SMALL_MOLECULE is required"):
            asyncio.run(run)
    else:
        asyncio.run(run)
    assert report["small_molecule_status"] == status


def test_session_rejects_advertised_invalid_small_molecule(fake_live, monkeypatch):
    async def md(call, report, include_smarts):
        return {**INFO, "polymer_class_codes": SMALL_CATALOG["polymer_class_codes"]}

    monkeypatch.setattr(live, "verify_md", md)
    with pytest.raises(live.CheckFailure, match="Invalid SMALL_MOLECULE"):
        asyncio.run(live.verify_session(FakeSession([]), {}, False, "off"))


@pytest.mark.parametrize("error", [TimeoutError("secret exception"), RuntimeError("stripped payload")])
def test_dp13_cli_depiction_failure_is_redacted_and_nonzero(monkeypatch, tmp_path, error):
    destination = tmp_path / "receipt.json"

    async def failed(endpoint, report, *args):
        report.update(active_feature="depiction", depiction_status="checking")
        raise error

    monkeypatch.setattr(live, "verify", failed)
    monkeypatch.setattr(live.sys, "argv", ["check_live_mcp.py", "--depiction", "require", "--output", str(destination)])
    with pytest.raises(SystemExit) as exit_error:
        live.main()
    raw = destination.read_text(encoding="utf-8")
    receipt = json.loads(raw)
    assert exit_error.value.code == 1
    assert receipt["failed_feature"] == "depiction" and receipt["depiction_status"] == "failed"
    assert str(error) not in raw
