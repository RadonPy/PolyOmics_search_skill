"""Captured MCP descriptors with synthetic SDK responses and PNG bytes."""

import asyncio
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from uuid import UUID

import jsonschema
from mcp import types
from PIL import Image
import pytest

import check_depiction as depiction
from live_contract import CheckFailure


WIRE = json.loads((Path(__file__).parent / "fixtures/depiction_descriptors.json").read_bytes())
TOOLS = {item["name"]: types.Tool.model_validate(item) for item in WIRE["tools"]}
DRAW, RENDER = depiction.DRAW, depiction.RENDER
APP = depiction.RESOURCE_MIME
URI = depiction.URI
KIND = depiction.KIND


def png(size=(800, 400), *, color="white", format="PNG"):
    with BytesIO() as output:
        Image.new("RGB", size, color).save(output, format)
        return output.getvalue()


def sdk_result(name, smiles="CCO", *, code=None, image=None):
    if code:
        status = {"ok": False, "kind": KIND, "warnings": [],
                  "error": {"code": code, "message": "Synthetic diagnostic", "details": {}}}
    else:
        data = image if image is not None else png(color="white" if smiles.strip() == "CCO" else "gray")
        status = {"ok": True, "kind": KIND, "format": "png", "mime_type": "image/png",
                  "width": 800, "height": 400, "canonical_smiles": "C", "warnings": [],
                  "png_sha256": sha256(data).hexdigest()}
        packet = {"mimeType": "image/png", "data": b64encode(data).decode(), "sha256": status["png_sha256"]}
    if name == DRAW:
        parts = [types.TextContent(type="text", text=json.dumps(status))]
        if not code:
            parts.append(types.ImageContent(type="image", data=packet["data"], mimeType=packet["mimeType"]))
        return types.CallToolResult(content=parts, isError=False)
    parts = [types.TextContent(type="text", text="Synthetic render explanation")]
    if code:
        return types.CallToolResult(content=parts, structuredContent=status, isError=True)
    return types.CallToolResult(content=parts, structuredContent={**status, "input_smiles": smiles},
                                _meta={"polyomics": {"version": 1, "image": packet}}, isError=False)


def validate(name, result, smiles="CCO"):
    if name == DRAW:
        return depiction.validate_draw_result(result, TOOLS[name].outputSchema)
    return depiction.validate_render_result(result, smiles, TOOLS[name].outputSchema)


@pytest.mark.parametrize("name", [DRAW, RENDER])
@pytest.mark.parametrize("smiles", [depiction.PS, "CCO", " CCO "])
def test_dp01_dp02_success_and_exact_input(name, smiles):
    response = sdk_result(name, smiles)
    round_trip = types.CallToolResult.model_validate_json(response.model_dump_json(by_alias=True))
    assert ("_meta" in response.model_dump(by_alias=True, exclude_none=True)) == (name == RENDER)
    result = validate(name, round_trip, smiles)
    assert result["image_count"] == 1 and (result["width"], result["height"]) == (800, 400)


@pytest.mark.parametrize("name", [DRAW, RENDER])
@pytest.mark.parametrize(("smiles", "code"), [
    ("invalid(", "INVALID_STRUCTURE"), ("", "INVALID_ARGUMENT"), ("CCO\n", "INVALID_ARGUMENT"),
    ("C C", "INVALID_STRUCTURE"), ("CCO |foo|", "INVALID_STRUCTURE"), ("C" * 257, "QUERY_TOO_COMPLEX"),
])
def test_dp05_dp06_typed_errors_are_not_images(name, smiles, code):
    assert validate(name, sdk_result(name, smiles, code=code), smiles) == {
        "ok": False, "error_code": code, "image_count": 0,
    }


def test_dp06_schema_rejection_is_distinct_from_domain_error():
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"smiles": "C" * 1025}, TOOLS[RENDER].inputSchema)
    assert validate(DRAW, sdk_result(DRAW, code="QUERY_TOO_COMPLEX"))["error_code"] == "QUERY_TOO_COMPLEX"


@pytest.mark.parametrize("name", [DRAW, RENDER])
@pytest.mark.parametrize(("codes", "passes", "expected_calls"), [
    (["SERVER_BUSY", None], True, 2), (["SERVER_BUSY", "SERVER_BUSY"], False, 2),
    (["TIMEOUT"], False, 1), (["INVALID_STRUCTURE"], False, 1),
])
def test_dp07_retry_is_bounded_and_keeps_same_tool_and_input(monkeypatch, name, codes, passes, expected_calls):
    calls, delays = [], []

    async def invoke(tool, args):
        calls.append((tool, args))
        return sdk_result(tool, args["smiles"], code=codes[len(calls) - 1])

    async def sleep(delay):
        delays.append(delay)

    monkeypatch.setattr(depiction.asyncio, "sleep", sleep)
    job = depiction.depict(invoke, TOOLS, name, "CCO")
    if passes:
        assert asyncio.run(job)["attempts"] == 2
    else:
        with pytest.raises(CheckFailure, match="unexpected status"):
            asyncio.run(job)
    assert calls == [(name, {"smiles": "CCO"})] * expected_calls
    assert delays == [0.25] * (expected_calls - 1)


@pytest.mark.parametrize("name", [DRAW, RENDER])
@pytest.mark.parametrize("image", [b"\x89PNG\r\n\x1a\nnot-valid", png((801, 400)), png(format="GIF")])
def test_dp11_corruption_size_and_format_rejected(name, image):
    with pytest.raises(CheckFailure):
        validate(name, sdk_result(name, image=image))


@pytest.mark.parametrize("name", [DRAW, RENDER])
@pytest.mark.parametrize("kind", ["base64", "limit", "hash", "mime", "width"])
def test_dp11_png_fields_strict(name, kind):
    result = sdk_result(name)
    if name == RENDER:
        packet = result.meta["polyomics"]["image"]
        status = result.structuredContent
    else:
        part = result.content[1]
        packet = {"data": part.data, "mimeType": part.mimeType}
        status = json.loads(result.content[0].text)
    if kind == "base64":
        packet["data"] = "!!!"
    elif kind == "limit":
        packet["data"] = "A" * (4 * ((depiction.PNG_LIMIT + 2) // 3) + 4)
    elif kind == "hash":
        status["png_sha256"] = "0" * 64
        packet["sha256"] = "0" * 64
    elif kind == "mime":
        packet["mimeType"] = "image/gif"
    else:
        status["width"] = 1
    if name == DRAW:
        result.content[1] = types.ImageContent(type="image", data=packet["data"], mimeType=packet["mimeType"])
        result.content[0].text = json.dumps(status)
    with pytest.raises((CheckFailure, jsonschema.ValidationError)):
        validate(name, result)


@pytest.mark.parametrize("count", [0, 2])
def test_dp11_draw_rejects_missing_or_extra_images(count):
    result = sdk_result(DRAW)
    result.content = result.content[:1] + [result.content[1]] * count
    with pytest.raises(CheckFailure, match="requires one PNG"):
        validate(DRAW, result)


@pytest.mark.parametrize("fault", ["missing_meta", "version", "bool_version", "missing_sha", "meta_sha",
                                   "error_with_image", "error_with_meta", "wrong_is_error", "different_input",
                                   "duplicated_in_text", "duplicated_as_image", "extra_base64_key", "extra_status_field"])
def test_dp12_render_envelope_rejects_inconsistent_results(fault):
    result = sdk_result(RENDER)
    image = result.meta["polyomics"]["image"]
    if fault == "missing_meta":
        result.meta = None
    elif fault in {"version", "bool_version"}:
        result.meta["polyomics"]["version"] = 2 if fault == "version" else True
    elif fault == "missing_sha":
        del image["sha256"]
    elif fault == "meta_sha":
        image["sha256"] = "0" * 64
    elif fault == "error_with_image":
        result = sdk_result(RENDER, code="INVALID_STRUCTURE")
        result.content.append(sdk_result(DRAW).content[1])
    elif fault == "error_with_meta":
        result = sdk_result(RENDER, code="INVALID_STRUCTURE").model_copy(update={"meta": result.meta})
    elif fault == "wrong_is_error":
        result.isError = True
    elif fault == "different_input":
        result.structuredContent["input_smiles"] = "CC"
    elif fault == "duplicated_in_text":
        result.content[0].text = image["data"]
    elif fault == "duplicated_as_image":
        result.content.append(sdk_result(DRAW).content[1])
    elif fault == "extra_base64_key":
        image["duplicate"] = image["data"]
    else:
        result.structuredContent["unexpected"] = "failure"
    with pytest.raises((CheckFailure, jsonschema.ValidationError)):
        validate(RENDER, result)


class Resources:
    def __init__(self, fault=None):
        self.fault = fault

    async def list_resources(self, cursor=None):
        resources = [] if self.fault == "missing" else [types.Resource(uri=URI, name="Chemical structure", mimeType=APP)]
        return types.ListResourcesResult(resources=resources)

    async def read_resource(self, uri):
        assert uri == URI
        if self.fault == "read":
            raise RuntimeError("synthetic resource failure")
        return types.ReadResourceResult(contents=[types.TextResourceContents(
            uri=URI if self.fault != "uri" else "ui://other/example.html",
            mimeType=APP if self.fault != "mime" else "text/plain",
            text="<html></html>" if self.fault != "empty" else " ",
        )])


@pytest.mark.parametrize("fault", ["missing", "read", "uri", "mime", "empty", "metadata"])
def test_dp12_dp14_resource_required(fault):
    tool = TOOLS[RENDER].model_copy(update={"meta": {}}) if fault == "metadata" else TOOLS[RENDER]
    with pytest.raises((CheckFailure, RuntimeError)):
        asyncio.run(depiction.verify_resource(Resources(fault), tool))


UUID1, UUID2 = [str(UUID(int=i)) for i in (1, 2)]
SMALL = {"UUID": UUID1, "DP": 1, "search_smiles": " CCO "}
SIMILAR = {"UUID": UUID2, "similarity": 1.0, "search_smiles": "*CCCCCC*"}


def test_dp03_dp04_dp08_dp09_dp10_calls_and_receipt():
    calls = []

    async def invoke(tool, args):
        smiles = args["smiles"]
        calls.append((tool, smiles))
        return sdk_result(tool, smiles, code="INVALID_STRUCTURE" if smiles == "invalid(" else None)

    async def call(tool, args):
        calls.append((tool, args))
        return {"results": [{"UUID": UUID1}], "returned_count": 1}

    report = {"checks": {}}
    asyncio.run(depiction.verify_depiction(Resources(), invoke, call, report, TOOLS, [SMALL], [SIMILAR]))
    assert (DRAW, " CCO ") in calls and (RENDER, " CCO ") in calls
    assert (DRAW, "*CCCCCC*") in calls and (RENDER, "*CCCCCC*") in calls
    assert calls[-6:-1] == [(RENDER, "CCO"), (RENDER, depiction.PS), (RENDER, "CCO"),
                            (DRAW, "CCO"), (DRAW, "CCO")]
    assert calls[-1][0] == "search_polymers" and report["checks"]["DP-10"] is True
    serialized = json.dumps(report)
    assert "CCO" not in serialized and UUID1 not in serialized and "iVBOR" not in serialized


@pytest.mark.parametrize("record,passes", [
    ({**SMALL, "search_smiles": " CCO "}, True),
    ({**SMALL, "UUID": UUID2}, False),
    ({**SMALL, "search_smiles": None, "canonical_search_smiles": "CCO"}, False),
    ({**SMALL, "DP": True}, False),
])
def test_dp15_missing_raw_requires_matching_detail(record, passes):
    async def call(tool, args):
        assert tool == "get_polymer" and args == {"uuid": UUID1, "fields": ["UUID", "search_smiles", "DP"]}
        return {"record": record}

    candidate = [{**SMALL, "search_smiles": None, "canonical_search_smiles": "CC"}]
    if passes:
        assert asyncio.run(depiction.candidate_smiles(call, candidate, small=True)) == " CCO "
    else:
        with pytest.raises(CheckFailure):
            asyncio.run(depiction.candidate_smiles(call, candidate, small=True))
