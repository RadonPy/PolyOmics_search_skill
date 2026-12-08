# Development and testing

Run from the repository root with Python 3.12:

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q tests/test_small_molecule_contract.py tests/test_depiction_contract.py tests/test_live_mcp.py tests/test_similarity_contract.py
python scripts/package_releases.py
python -m pytest -q
python scripts/validate_package.py
python scripts/check_english_text.py
mkdir -p .cache
python scripts/check_live_mcp.py --smarts --evidence require --similarity require --small-molecule require --depiction require --output .cache/live-mcp-v1.8.0-candidate.json
```

Create the output directory before writing a live report. Strict mode requires all twelve public tools, usable Direct, Indirect, and member examples, and the linked small-molecule and depiction cases. The checker validates PNG integrity and discovers the MCP Apps resource by SDK. Each feature mode supports `auto` for a missing feature and `off` to skip its checks. An enabled partial tool deployment fails. The receipt records schema hashes, counts, timings, revisions, scoped skips, and image digests.

Download the two official schemas to `.cache/schemas/`. Run `python scripts/validate_package.py --schema-dir .cache/schemas` to validate the package. CI checks that the tracked ZIPs reproduce and tests a workspace binding with a synthetic ID in a temporary directory. For local reproducibility, run `python scripts/package_releases.py --output-dir .cache/v180-build-a` and repeat with `.cache/v180-build-b`. Validate each with `python scripts/validate_package.py --output-dir <directory>` and compare both ZIPs byte for byte against one another and `dist/`. The workflow's manual live run uses strict mode. [Plugin schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json) · [MCP schema](https://agent-plugins.org/schemas/1.0.0/mcp.schema.json)

The English checker scans repository-authored UTF-8 text, decoded JSON/YAML strings, archive text, and relative Markdown file links. It detects Japanese-script characters and permits scientific symbols such as R², µm, and °C. Review English prose manually as well. To check a generated private ZIP, add `--archive .local/dist/polyomics-search-web-plugin.zip`.

Synthetic fixtures cover Evidence v1.2 and v1.5, including supported and incompatible Direct inputs, optional R², reliability rules, and exact-predictor and proxy-only Indirect branches. The optional local check accepts trusted Evidence envelopes and an additional `estimate_request` on stdin. For live assessment, resolve an eligible Direct property via the catalog, retrieve an actual public candidate, and check definitions, units and conditions before evaluating the equation. For an Indirect result fetch the separate validation links and establish whether the fitted predictor is obtainable. Record a specific blocker when the public release lacks the necessary facts. [Helper reference](../skills/polyomics-search/references/evidence-interpretation.md#optional-local-check)

After the reviewed update, use a fresh chat with the full installed plugin for host acceptance. [Web acceptance](web-compatibility.md#web-acceptance) · [Similarity and CELL acceptance](similarity-acceptance.md) · [Evidence evaluation cases](evaluation-cases.md) · [Depiction acceptance](depiction-acceptance.md)
