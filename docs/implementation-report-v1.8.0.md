# PolyOmics Search 1.8.0 local implementation report

The local candidate is based on `13926ab6879229e1afca40b10e080f8e6a56b002` in the
`.cache-skill-depiction` checkout on `feature/small-molecule-depiction`. The
starting tree held uncommitted v1.8.0 changes to the skill, plugin manifest,
packager allowlist, changelog and candidate ZIPs. The previous 250-test run
was the starting reference. The edited YAML description remains 848
characters after decoding and trimming, down from the 1,079-character version
described in the review. The manifest is v1.8.0 and the changelog marks it
Unreleased.

## Deliverables and review findings

| IDs | Implementation and verification | Result |
|---|---|---|
| R01 | Skill metadata and description length checked by the package validator and standard Skill validator. | PASS |
| A1, R02, R03 | `scripts/check_live_mcp.py` uses the SDK caller and shared timing and count records. `check_small_molecule.py` and `check_depiction.py` validate the new contracts. `live_contract.py` supplies controlled diagnostics. | PASS |
| A2, R02 | `tests/test_small_molecule_contract.py` covers class declarations, counts, aggregation, filter combinations, similarity and malformed results. | PASS |
| A3, R03 | `tests/test_depiction_contract.py` uses SDK Tool, Resource and CallToolResult classes and synthetic PNGs. The captured descriptor fixture contains only public MCP schemas and descriptors. | PASS |
| A4, R08 | `tests/test_live_mcp.py` covers the legacy and new discovery paths and redaction. `tests/test_similarity_contract.py` checks all nine documented examples and fails malformed examples. The historical ten-tool schema fixture is intact. | PASS |
| A5, R08 | `.github/workflows/validate.yml` adds the two require flags to the manual Live job. Phase A collection and execution passed before final ZIP generation. | PASS |
| B1, R05, R06, R07 | `SKILL.md` and `references/structure-depiction.md` cover the direct depiction route, explicit tool and fallback rules, exact raw record identity, and DP limits. | PASS |
| B2, R08 | Workflow, example, output, and similarity references cover the same routing and formats. Nine examples were validated, including the four historical examples. | PASS |
| B3, R09 | Agent dependency copy describes the new search and depiction features. Package validation checked the listing identity, subtitle, and connection contract. | PASS |
| B4, R08 | Developer testing, release checklist, MCP compatibility, Web compatibility, installation and depiction acceptance documents were updated. Host cases UI-01 through UI-11 are defined and recorded as NOT_RUN. | PASS |
| B5, R04 | Version and changelog reviewed. Two reproducible candidate ZIPs passed official schema validation. Synthetic workspace tests passed. | PASS |
| B6 | This report records the coverage, commands, hashes, and local and external gates. | PASS |

## Contract coverage

The SDK descriptor fixture comes from the Phase 0.2 public wire capture.
Depiction status details were checked against the supplied server snapshot and
local source. The ZIP copies of schema.py, depiction.py, depiction_mcp.py and
ui_resources.py matched the local reference files byte for byte. Test PNGs
and cohorts are synthetic. Only the separate strict Live receipt records
fresh public observations.

| Case | Passing coverage | Public Live |
|---|---|---|
| SM-01 | `test_sm01_class_definition_and_no_boolean_field` checks one class and its numeric metadata. | PASS |
| SM-02, SM-03 | `test_sm02_to_sm06_and_sm11_counts_and_dp_bounds` checks three identified rows and equivalent numeric DP search. | PASS |
| SM-04, SM-05 | Same test checks finite density count separately and verifies numeric density AND DP constraints. | PASS |
| SM-06 | Same test checks CELL overlap and empty intersection with inclusion-exclusion counts. | PASS |
| SM-07 | `test_sm07_session_small_molecule_modes` and `test_sm07_sm08_unadvertised_class_and_dp_capability` check availability and numeric fallback prerequisites. The Skill documents the fallback. | Offline and host definition |
| SM-08 | `test_sm07_sm08_unadvertised_class_and_dp_capability` exercises missing, nonnumeric, and non-searchable DP. | Offline and host definition |
| SM-09, SM-10 | `test_sm09_sm10_similarity_error_and_coverage` checks the zero-dummy query error and both indexed and unindexed cohorts. | PASS |
| SM-11 | `test_sm02_to_sm06_and_sm11_counts_and_dp_bounds` and `test_sm11_double_dp_does_not_establish_integrality` exercise integer-DP filtering and the conditional skip. The Skill describes intersecting constraints and surfacing contradictions. | Conditional skip. The advertised dtype does not establish integrality. |
| SM-12 | `test_sm12_wrong_definition_types`, `test_sm12_missing_definition`, `test_sm12_bad_rows_counts_and_snapshot` reject malformed definition, counts, rows and revision drift. | Offline |
| DP-01, DP-02 | `test_dp01_dp02_success_and_exact_input` checks PS and CCO, including exact outer whitespace in render. | PASS |
| DP-03, DP-04 | `test_dp03_dp04_dp08_dp09_dp10_calls_and_receipt` checks exact selected inputs from both cohorts and the sanitized receipt. | PASS |
| DP-05, DP-06 | `test_dp05_dp06_typed_errors_are_not_images` and `test_dp06_schema_rejection_is_distinct_from_domain_error` check application errors and schema rejection. | Invalid SMILES PASS. Remaining boundaries offline. |
| DP-07 | `test_dp07_retry_is_bounded_and_keeps_same_tool_and_input` checks the retry limit and identical call parameters. | Synthetic contention |
| DP-08, DP-09, DP-10 | `test_dp03_dp04_dp08_dp09_dp10_calls_and_receipt` checks ordered repeated inputs, matching CCO digests, and MD after depiction. | PASS |
| DP-11 | `test_dp11_corruption_size_and_format_rejected`, `test_dp11_png_fields_strict`, and `test_dp11_draw_rejects_missing_or_extra_images` check Base64, size, format, hash, MIME, dimensions, and image count. | Normal images PASS. Faults offline. |
| DP-12 | `test_dp12_render_envelope_rejects_inconsistent_results` and `test_dp12_dp14_resource_required` cover bad or duplicated metadata, conflicting status, and resource failures. | Resource and result envelopes PASS. Faults offline. |
| DP-13 | `test_dp13_cli_depiction_failure_is_redacted_and_nonzero` checks timeout and exception behavior. Existing offline network test also runs. | Offline |
| DP-14 | `test_dp14_session_depiction_modes_and_linked_skips` covers auto, require, off, partial deployment and missing linked features. `test_dp12_dp14_resource_required` covers missing resources. | Both tools and resource PASS |
| DP-15 | `test_dp15_missing_raw_requires_matching_detail` verifies bounded detail lookup, UUID and DP identity, and rejection of canonical substitutes. | Exact raw inputs verified. Detail fallback exercised offline. |

## Validation commands and gates

Python 3.12.14, MCP 1.30.0, pytest 9.2.0, Pillow 12.3.0, PyYAML 6.0.4,
jsonschema 4.26.0 and httpx 0.29.0 were used in the local virtual environment.
The existing requirements file installed successfully. The four Phase A modules
collected and passed 139 tests. The full suite passed 360 tests with zero
failures, skips, xfails, or collection errors. The synthetic Workspace profile
passed 22 tests independently.

Commands used the checkout virtual environment. On Windows the pytest runs used
separate `--basetemp` directories beside the checkout.

```text
python -m pip install -r requirements-dev.txt
python -m pip check
python scripts/check_live_mcp.py --help
python -m pytest --collect-only -q tests/test_small_molecule_contract.py tests/test_depiction_contract.py tests/test_live_mcp.py tests/test_similarity_contract.py
python -m pytest -q tests/test_small_molecule_contract.py tests/test_depiction_contract.py tests/test_live_mcp.py tests/test_similarity_contract.py
python scripts/package_releases.py
python scripts/validate_package.py --schema-dir .cache/schemas
python -m pytest -q --junitxml=.cache/v180-pytest.xml
python -m pytest -q tests/test_workspace_package.py
python scripts/package_releases.py --output-dir .cache/v180-build-a
python scripts/package_releases.py --output-dir .cache/v180-build-b
python scripts/validate_package.py --output-dir .cache/v180-build-a --schema-dir .cache/schemas
python scripts/validate_package.py --output-dir .cache/v180-build-b --schema-dir .cache/schemas
python scripts/check_english_text.py
python scripts/check_live_mcp.py --smarts --evidence require --similarity require --small-molecule require --depiction require --output .cache/live-mcp-v1.8.0-candidate.json
git diff --check
git status --short
git diff --stat
```

| Gate | Evidence | Result |
|---|---|---|
| G01 | Decoded description is 848 characters. Standard Skill and package validators passed. | PASS |
| G02 | SM-01 through SM-12 exercised and linked to the checker, with host-only behavior defined in the acceptance cases. | PASS |
| G03 | DP-01 through DP-15 exercised with SDK objects and synthetic malformed responses. | PASS |
| G04 | Skill and references agree on the direct route and explicit DP constraints. UI-01 through UI-11 are specified. | PASS |
| G05 | All required docs, nine examples, manual CI command, metadata, English and relative links checked. | PASS |
| G06 | v1.8.0 Unreleased. Both ZIPs built and 22 synthetic Workspace tests passed. | PASS |
| G07 | 360 offline tests passed. The 139 Phase A cases collected. Source and ZIPs agreed. Both independent builds matched dist byte for byte. | PASS |
| G08 | The implementation and validation ran in a local checkout before PR submission. Archive member lists and private-identifier patterns were checked. | PASS |
| E01 | Official Agent Plugins 1.0.0 plugin and MCP schemas downloaded and used for validation. | PASS |
| E02 | Read-only public Streamable HTTP strict check. See the receipt details below. | PASS |
| E03 | Installed-plugin acceptance in Chat, Work, and portable hosts. | NOT_RUN |
| E04 | Remote deployment, publication and post-release user access. | NOT_RUN |

| Artifact | Bytes | Members | SHA-256 |
|---|---:|---:|---|
| `dist/skill.zip` | 103509 | 11 | `9b9d32a01bbdad5cee6832f5fe55d75e81b6815363b7abf0e2cac931653ea774` |
| `dist/polyomics-search-plugin.zip` | 156086 | 15 | `1857abbdbe877d3137500f21b2f04d00b5a21a116e8c919d8e08f2c1537f1f02` |

The member lists and archive hashes are in
`.cache/v180-build-verification.json`. Workspace used synthetic ID tests.
Public test receipts contain hashes and counts rather than image bodies or raw
record structures. The Search repository was the only tracked change scope.
Server, Dataset, Index, Evidence and registered App were outside it.

**LOCAL_IMPLEMENTATION_PASS**. Host activation and visual acceptance remain
separate from successful PNG delivery and the local package gate.

## Changed files

- `.github/workflows/validate.yml`
- `CHANGELOG.md`
- `README.md`
- `dist/polyomics-search-plugin.zip`
- `dist/skill.zip`
- `docs/developer-testing.md`
- `docs/installation.md`
- `docs/mcp-compatibility.md`
- `docs/public-submission.md`
- `docs/release-checklist.md`
- `docs/web-compatibility.md`
- `plugin.json`
- `scripts/check_live_mcp.py`
- `scripts/package_releases.py`
- `skills/polyomics-search/SKILL.md`
- `skills/polyomics-search/agents/openai.yaml`
- `skills/polyomics-search/references/example-prompts.md`
- `skills/polyomics-search/references/mcp-workflows.md`
- `skills/polyomics-search/references/output-rules.md`
- `skills/polyomics-search/references/structural-similarity.md`
- `tests/test_live_mcp.py`
- `tests/test_similarity_contract.py`
- `docs/depiction-acceptance.md`
- `docs/implementation-report-v1.8.0.md`
- `scripts/check_depiction.py`
- `scripts/check_small_molecule.py`
- `scripts/live_contract.py`
- `skills/polyomics-search/references/structure-depiction.md`
- `tests/fixtures/depiction_descriptors.json`
- `tests/test_depiction_contract.py`
- `tests/test_small_molecule_contract.py`

## Live receipt details

The final strict public run at 2026-12-08T08:54:36.390808+00:00 used protocol
`2025-11-25`. It discovered all twelve tools and executed
59 calls. All nine examples passed against the advertised
schemas and catalog. The public dataset revision was
`b2fb24784c13911d613fff740fb3b6b634e4e421`. The small-molecule cohort had
28159 records and the current periodic index included
0 from that cohort. Both drawing routes
returned INVALID_STRUCTURE for invalid input with zero images. The HTML
resource SHA-256 was `d469b897ccd49280c4ca03d4393058674beabe5b0a562dc671fd96e551af9f5c`.

The public catalog did not establish DP integrality from its advertised dtype.
The checker recorded the conditional SM-11 Live case as skipped. The equivalent
integer-DP and non-integral-metadata branches both passed offline. Full schema
hashes, Evidence and index revisions, PNG dimensions and digests, and the case
results are in `.cache/live-mcp-v1.8.0-candidate.json`.
