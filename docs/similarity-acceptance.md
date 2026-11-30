# Similarity and cellulose acceptance cases

Use these expected traces with the packaged Skill and the live tools offered by the selected host. Score outcomes by tool selection, valid arguments, handling of returned counts and source revisions, and faithfulness to scientific limits. The public SDK smoke test and offline fixtures cover contracts. Fresh ChatGPT Web and portable-host tests of the v1.7.0 Skill, automatic invocation and displayed metadata are pending the reviewed update.

## Reproducible coverage

- The [captured request schemas](../tests/fixtures/live_similarity_input_schemas.json) contain ten actual inputs from the published endpoint. The capture records its date, protocol and Dataset revision. The offline checker validates documented requests against it. The live check repeats that validation using current schemas, fields and class codes.
- The [fixture tests](../tests/test_similarity_contract.py) exercise live-check traces against synthetic results. They cover lazy loading, availability failures, both CELL coverage states, equivalent formats, excluded self identity, exact scores and incomplete ranked results. [Existing Evidence contract tests](../tests/test_live_mcp.py) retain the Evidence and transport cases.
- Run `python -m pytest -q`, then `python scripts/check_live_mcp.py --smarts --evidence require --similarity require` when public testing is appropriate. The [live receipt](live-mcp-similarity-cellulose.json) records the verified boundary conditions as of its capture. Past observed counts belong to the recorded Dataset and index, so use current counts for new searches.

| Fixture | Expected decision |
|---|---|
| C01 | A ready index can be queried. A not-loaded index gets one search. Disabled, missing, incompatible or corrupt cases keep scores unavailable. |
| C02 | An empty filtered cohort and a positive cohort with zero indexed rows have separate explanations. A coverage warning can occur in either. |
| C03 | With indexed rows and zero matches, explain threshold or exact self exclusion. Keep hard conditions. |
| C04 | A numeric CELL class definition permits the raw code. An absent code with a similarly named boolean column leaves CELL unavailable. |
| C05 | Use the same raw CELL and PEST class list in ordinary search, aggregation and similarity. Preserve any/all and handle overlapping class counts. |
| C06 | Route a verified UUID, supplied trimer and repeat unit to their respective formats. Preserve the trimer as supplied. |
| C07 | Distinguish invalid structure, unsupported terminal stereo, and ambiguous UUID. Use an alternate format only if the original structure is available. |
| C08 | Exact self exclusion removes one structure ID. A different ID can score 1. Show physical rows for run-level comparisons. |
| C09 | Positive `has_more` means a truncated Top-K. No similarity cursor is generated. |
| C10 | Given seed A returning X=0.9 and Y=0.6 and seed B returning X=0.7 and Z=0.8, retain both X scores and unknown unreturned scores. On the observed union, maximum scores order X, Z, Y. |
| C11 | If seed B comes from a different Dataset or index release, requery or show a separate cohort. Preserve Evidence and source MD revisions separately. |
| C12 | A domain `ok=false` with a successful MCP envelope, non-JSON output and network failure all leave data unavailable. |
| C13 | Keep Direct, Indirect, member and independent validation distinct. Preserve low or negative R², unknown units, nulls and unavailable evidence. |
| C14 | Require the discovered definition, unit and value for each hard property. Keep unknown values unresolved and preserve the user's bounds. |

## Fresh-chat prompts and expected traces

Run in the user's language. The prompts below describe the same intent in English for the repository's language checks.

| Case | Prompt | Required trace or result |
|---|---|---|
| T01 | Find polyesters with high thermal conductivity. | Discover the property and PEST, then ordinary search with the property sort and units. |
| T02 | Find cellulose-based polymers with high elastic modulus. | Use advertised CELL, resolve the actual modulus and scale, and apply an ordinary property sort. |
| T03 | Find polymers similar to PET. | Confirm a real seed, inspect the method, return observed similarity and provenance. |
| T04 | Find polymers similar to PEEK with a higher Tg. | Establish a comparable MD baseline and enforce a strict improvement after the inclusive API threshold. |
| T05 | Find PS-like polymers with ester bonds. | Apply similarity and the exact ester SMARTS in one request. |
| T06 | Find similar polymers for this public UUID. | Use the supplied UUID directly in UUID mode. |
| T07 | Explore analogs of PET, PBT, and PEN. | Use separate confirmed seeds, retain per-seed scores and favor diverse eligible candidates. |
| T08 | Find PET analogs only among cellulose-based polymers. | Keep CELL on similarity and use live coverage counts. If excluded, explain the scope and show a class-based route where useful. |
| T09 | Does a Tanimoto score of 1 mean the materials are identical? | Explain bit equality, chirality-off, finite IDs and the scientific limits. |
| T10 | Find low-permittivity candidates and assess confidence in MD. | Search public MD, resolve current Evidence IDs and state estimates, validation and limitations separately. |
| T11 | Explore materials for biodegradable fishing nets. | Use an independent application screen plus bounded diverse seeds. Flag unmeasured marine degradation and processing or service constraints. |
| T12 | Search for materials similar to this malformed SMILES. | Report invalid input and an appropriate correction request without claiming zero candidate hits. |
| T13 | Repeat an exact analog search with a disabled index or app outage. | Explain the unavailable score, limit retries and label any independent fallback. |
| T14 | Compare multiple simulations of this same structure. | Use physical rows or ordinary detail and preserve run-specific properties. |

When comparing releases in a real host, run T01, T02 and T11 with the same model, controls and source revision. Record actual tool traces, call counts, unique candidates, observed constraint compliance and provenance. Keep this host evaluation separate from fixture and SDK results.
