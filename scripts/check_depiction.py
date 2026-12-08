"""Validate MCP depiction wire results without retaining image bodies or input."""

import asyncio
from base64 import b64decode
from binascii import Error as Base64Error
from hashlib import sha256
from io import BytesIO
import json
import re

import jsonschema
from PIL import Image

from check_small_molecule import numeric, valid_uuid
from live_contract import CheckFailure, require


DRAW = "draw_chemical_structure"
RENDER = "render_chemical_structure"
DEPICTION = {DRAW, RENDER}
URI = "ui://polyomics/chemical-structure-v1.html"
RESOURCE_MIME = "text/html;profile=mcp-app"
PNG_LIMIT = 512 * 1024
PNG_SIZE = (800, 400)
PNG_MIME = "image/png"
KIND = "chemical_structure_depiction"
PS = "*CC(c1ccccc1)*"


def depiction_status(tools, mode):
    if mode == "off":
        return "off"
    available = DEPICTION.intersection(tools)
    if available == DEPICTION:
        return "checking"
    return "partial_deployment" if available else "not_deployed"


def check_png(encoded, status, mime):
    require(mime == PNG_MIME and status.get("mime_type") == PNG_MIME and status.get("format") == "png"
            and (status.get("width"), status.get("height")) == PNG_SIZE
            and isinstance(status.get("canonical_smiles"), str) and status["canonical_smiles"].strip(),
            "Invalid PNG status or media type")
    require(isinstance(encoded, str) and 0 < len(encoded) <= 4 * ((PNG_LIMIT + 2) // 3),
            "Encoded PNG is missing or above the size limit")
    try:
        data = b64decode(encoded, validate=True)
    except (Base64Error, ValueError):
        raise CheckFailure("Invalid PNG Base64") from None
    require(len(data) <= PNG_LIMIT and data.startswith(b"\x89PNG\r\n\x1a\n"),
            "Invalid PNG signature or size")
    try:
        with Image.open(BytesIO(data), formats=["PNG"]) as image:
            require(image.size == PNG_SIZE, "Decoded PNG dimensions disagree")
            image.verify()
        with Image.open(BytesIO(data), formats=["PNG"]) as image:
            image.load()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        if isinstance(error, CheckFailure):
            raise
        raise CheckFailure("Unreadable PNG") from None
    digest = sha256(data).hexdigest()
    require(digest == status.get("png_sha256"), "PNG digest disagrees")
    return {"image_count": 1, "width": PNG_SIZE[0], "height": PNG_SIZE[1],
            "png_bytes": len(data), "png_sha256": digest}


def check_status(status):
    require(isinstance(status, dict) and type(status.get("ok")) is bool and status.get("kind") == KIND
            and isinstance(status.get("warnings"), list), "Invalid depiction status")
    if not status["ok"]:
        error = status.get("error")
        require(isinstance(error, dict) and isinstance(error.get("code"), str)
                and re.fullmatch(r"[A-Z][A-Z0-9_]{0,79}", error["code"])
                and isinstance(error.get("message"), str) and isinstance(error.get("details"), dict),
                "Invalid depiction error envelope")
        return {"ok": False, "error_code": error["code"], "image_count": 0}
    require("error" not in status, "Successful depiction has an error envelope")
    return {"ok": True}


def validate_draw_result(result, output_schema=None):
    parts = result.content
    require(result.isError is False and result.structuredContent is None and not result.meta
            and parts and parts[0].type == "text", "Incorrect draw result envelope")
    try:
        status = json.loads(parts[0].text)
    except (ValueError, TypeError):
        raise CheckFailure("Draw did not return JSON status") from None
    summary = check_status(status)
    if output_schema is not None:
        jsonschema.Draft202012Validator(output_schema).validate(status)
    if not summary["ok"]:
        require(len(parts) == 1, "Failed draw contains extra content")
        return summary
    require(len(parts) == 2 and parts[1].type == "image"
            and parts[1].data not in parts[0].text,
            "Successful draw requires one PNG after JSON status")
    return {**summary, **check_png(parts[1].data, status, parts[1].mimeType)}


def validate_render_result(result, smiles, output_schema):
    require(output_schema is not None and len(result.content) == 1 and result.content[0].type == "text",
            "Render requires a published output schema and one explanation")
    status = result.structuredContent
    summary = check_status(status)
    jsonschema.Draft202012Validator(output_schema).validate(status)
    require(result.isError is (not summary["ok"]), "Render isError disagrees with status")
    if not summary["ok"]:
        require(not result.meta, "Failed render contains image metadata")
        return summary
    require(status.get("input_smiles") == smiles, "Render did not preserve its input")
    meta = result.meta or {}
    bundle = meta.get("polyomics")
    require(set(meta) == {"polyomics"} and isinstance(bundle, dict) and set(bundle) == {"version", "image"}
            and type(bundle["version"]) is int and bundle["version"] == 1,
            "Missing or invalid render metadata version")
    image = bundle["image"]
    require(isinstance(image, dict) and set(image) == {"mimeType", "data", "sha256"}
            and image["sha256"] == status.get("png_sha256") and isinstance(image["data"], str)
            and image["data"] not in result.content[0].text
            and image["data"] not in json.dumps(status), "Invalid or duplicated render PNG metadata")
    return {**summary, **check_png(image["data"], status, image["mimeType"])}


async def verify_resource(session, tool):
    ui = (tool.meta or {}).get("ui", {})
    require(isinstance(ui, dict) and ui.get("resourceUri") == URI and ui.get("visibility") == ["model"],
            "Unexpected MCP Apps tool metadata")
    resources, cursors, cursor = [], set(), None
    for _ in range(8):
        page = await session.list_resources(cursor=cursor) if cursor else await session.list_resources()
        resources.extend(item for item in page.resources if str(item.uri) == URI)
        cursor = page.nextCursor
        if not cursor:
            break
        require(cursor not in cursors, "MCP resource discovery cursor loop")
        cursors.add(cursor)
    else:
        raise CheckFailure("MCP resource discovery page limit exceeded")
    require(len(resources) == 1 and resources[0].mimeType == RESOURCE_MIME, "Missing or incorrect MCP Apps resource")
    items = (await session.read_resource(URI)).contents
    require(len(items) == 1 and str(items[0].uri) == URI and items[0].mimeType == RESOURCE_MIME
            and isinstance(getattr(items[0], "text", None), str) and items[0].text.strip(),
            "Incorrect MCP Apps resource content")
    return {"resource_uri": URI, "mime_type": RESOURCE_MIME, "html_sha256": sha256(items[0].text.encode()).hexdigest()}


async def depict(invoke, tools, name, smiles, expected_error=None, *, timings=None):
    tool = tools[name]
    args = {"smiles": smiles}
    for attempt in (1, 2):
        result = await invoke(name, args)
        if name == DRAW:
            outcome = validate_draw_result(result, tool.outputSchema)
        else:
            outcome = validate_render_result(result, smiles, tool.outputSchema)
        if timings is not None:
            timings[-1].update(ok=outcome["ok"], error_code=outcome.get("error_code"), attempt=attempt)
        if outcome.get("error_code") != "SERVER_BUSY" or attempt == 2:
            break
        await asyncio.sleep(0.25)
    require(outcome.get("error_code") == expected_error and outcome["ok"] is (expected_error is None),
            "Depiction returned an unexpected status or exhausted its busy retry")
    return {"tool": name, "attempts": attempt, **outcome}


async def candidate_smiles(call, rows, *, small=False):
    for row in rows[:3]:
        uuid = row.get("UUID")
        if not valid_uuid(uuid) or (small and (not numeric(row.get("DP")) or row["DP"] != 1)):
            continue
        if row.get("search_smiles") is not None:
            if isinstance(row["search_smiles"], str) and row["search_smiles"].strip():
                return row["search_smiles"]
            continue
        fields = ["UUID", "search_smiles", "DP"] if small else ["UUID", "search_smiles"]
        detail = (await call("get_polymer", {"uuid": uuid, "fields": fields}))["record"]
        require(detail.get("UUID") == uuid and (not small or
                (numeric(detail.get("DP")) and detail["DP"] == row["DP"])), "Depiction candidate detail identity differs")
        raw = detail.get("search_smiles")
        if isinstance(raw, str) and raw.strip():
            return raw
    raise CheckFailure("No result has a verifiable UUID and raw search_smiles")


async def verify_depiction(session, invoke, call, report, tools, small_rows, similarity_rows):
    checks = report["checks"]
    report["depiction_resource"] = await verify_resource(session, tools[RENDER])

    async def checked(name, smiles, error=None):
        return await depict(invoke, tools, name, smiles, error, timings=report.get("call_timings"))

    async def paired(smiles, error=None):
        draw = await checked(DRAW, smiles, error)
        render = await checked(RENDER, smiles, error)
        require(draw.get("png_sha256") == render.get("png_sha256"), "Draw and render PNG digests disagree")
        return [draw, render]

    checks["DP-01"] = await paired(PS)
    checks["DP-02"] = await paired("CCO")
    for case, rows, is_small in (("DP-03", small_rows, True), ("DP-04", similarity_rows, False)):
        if rows is None:
            checks[case] = {"status": "skipped", "reason": "Linked search verification is unavailable or disabled"}
        else:
            checks[case] = await paired(await candidate_smiles(call, rows, small=is_small))
    checks["DP-05"] = await paired("invalid(", "INVALID_STRUCTURE")
    checks["DP-08"] = [await checked(RENDER, smiles) for smiles in ("CCO", PS, "CCO")]
    checks["DP-09"] = [await checked(DRAW, "CCO") for _ in range(2)]
    for case in ("DP-08", "DP-09"):
        results = checks[case]
        require(results[0]["png_sha256"] == results[-1]["png_sha256"], "Repeated CCO depiction digest disagrees")
    result = await call("search_polymers", {"request": {"limit": 1, "fields": ["UUID"]}})
    require(len(result["results"]) == result["returned_count"] == 1,
            "MD search did not recover after depiction")
    checks["DP-10"] = True
    report["depiction_status"] = "validated"
