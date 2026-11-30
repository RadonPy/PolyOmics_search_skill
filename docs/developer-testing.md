# Development and testing

Run from the repository root with Python 3.12:

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python scripts/package_releases.py
python scripts/validate_package.py
python scripts/check_english_text.py
python scripts/check_live_mcp.py --smarts --evidence require --similarity require --output .cache/live-mcp-similarity-cellulose.json
```

Create the output directory before writing a live report. Strict mode requires all ten public tools and usable Direct, Indirect, and member examples. It checks class definitions, real query formats, index provenance, evidence and the five original MD input schemas. The two options independently support `auto` to tolerate an absent feature and `off` to skip that feature. A partial deployment fails when enabled. Reports keep schema hashes, tool annotations, release metadata, counts, timings and public Evidence IDs.

Download the two official schemas to `.cache/schemas/`. Run `python scripts/validate_package.py --schema-dir .cache/schemas` to validate the package. CI checks that the tracked ZIPs reproduce and tests a workspace binding with a synthetic ID in a temporary directory. The workflow's manual live run uses strict mode. [Plugin schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json) · [MCP schema](https://agent-plugins.org/schemas/1.0.0/mcp.schema.json)

The English checker scans repository-authored UTF-8 text, decoded JSON/YAML strings, archive text, and relative Markdown file links. It detects Japanese-script characters and permits scientific symbols such as R², µm, and °C. Review English prose manually as well. To check a generated private ZIP, add `--archive .local/dist/polyomics-search-web-plugin.zip`.

Synthetic fixtures cover Evidence v1.2 and v1.5, including supported and incompatible Direct inputs, optional R², reliability rules, and exact-predictor and proxy-only Indirect branches. The optional local check accepts trusted Evidence envelopes and an additional `estimate_request` on stdin. For live assessment, resolve an eligible Direct property via the catalog, retrieve an actual public candidate, and check definitions, units and conditions before evaluating the equation. For an Indirect result fetch the separate validation links and establish whether the fitted predictor is obtainable. Record a specific blocker when the public release lacks the necessary facts. [Helper reference](../skills/polyomics-search/references/evidence-interpretation.md#optional-local-check)

After the reviewed update, use a fresh chat with the full installed plugin for host acceptance. [Web acceptance](web-compatibility.md#web-acceptance) · [Similarity and CELL acceptance](similarity-acceptance.md) · [Evidence evaluation cases](evaluation-cases.md)
