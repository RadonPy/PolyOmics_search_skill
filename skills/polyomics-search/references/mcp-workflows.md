# Public simulation search

- Use live tool schemas, including the `request` wrapper for search, aggregation and similarity. Resolve fields and units before constructing filters. Use units as reported, mark unknown units and convert only when definitions and the conversion are clear.
- For constraints, use `search_polymers` with bounded `limit`, specific output fields, discovered numeric ranges, raw class codes and `class_logic`. Request a reproducible property sort when ranking globally by property. For SMILES/SMARTS, use the `structure` input. The server applies exact RDKit matching to any component of the raw finite `search_smiles` graph. Explain chirality choices and invalid-target or timeout warnings. Clarify when a motif could occur in a side chain as well as the backbone. Use [structural similarity](structural-similarity.md) for periodic local environments.
- Only apply `check_eq`, `check_tc` or other quality flags for a stated reason relevant to the task. Report flags applied, missing property values, sample sizes and the duplicate policy. A UUID identifies a simulation record; the same structure may have several runs. Use a server-defined structure key if exposed, otherwise do not imply deduplication by UUID removes duplicate structures. Preserve distinguishable runs when comparing replicate behavior.
- Use `get_polymer` with a reported UUID and the subset of public fields needed. Use `aggregate_polymers` for the complete filtered MD cohort, not statistics computed on the visible search page. Report valid-value count versus total, grouping and null treatment as applicable. Keep cursor, filters, sort, and revision consistent between pages; restart or explain if a cursor becomes stale. A zero-match result differs from an empty catalog, invalid query, or outage.

## Tool routing and arguments

| Tool | Argument shape |
|---|---|
| `get_dataset_info` | `{}` for source revision and provenance |
| `list_search_fields` | Optional `category` of `all`, `property`, `class` or null |
| `search_polymers` | `request` with shared filters, output fields, sort, limit, cursor and optional exact count |
| `get_polymer` | `uuid` plus optional `fields` and `config` |
| `aggregate_polymers` | `request` with shared filters, `properties`, optional grouping, statistics and quantiles |
| `get_similarity_methods` | `{}` for live method, index state and available provenance |
| `search_similar_polymers` | `request` with query, similarity controls and shared filters. See [similarity contract](structural-similarity.md). |
| `get_sim2real_catalog` | Optional property query, property and metric definitions, and locale |
| `search_sim2real_evidence` | Top-level evidence type, property IDs, population, sort, limit, cursor and filters |
| `get_sim2real_evidence` | `evidence_id` with optional `detail_level` and `evidence_revision` |
| `draw_chemical_structure` | Top-level `smiles`; JSON status plus a native PNG on success |
| `render_chemical_structure` | Top-level `smiles`; structured status and app-only PNG metadata on success |

Use the tool names the host exposes. Match any host namespace to the actual public tool. For search and Evidence, reject transport failure, MCP tool errors, and unusable or conflicting envelopes. Apply the [dedicated depiction contracts](structure-depiction.md) for image responses and host routing. Decode JSON from structured content or JSON text and check the application's `ok` before using results. Resolve `INVALID_ARGUMENT`, `UNKNOWN_FIELD` and `INVALID_FIELD_TYPE` against schema and user intent. On `STALE_CURSOR`, restart against a consistent snapshot. Evidence unavailability leaves the independent MD route available when its own calls succeed.

## Polymer classes

Discover `polymer_class_codes` and `polymer_class_definitions` in `list_search_fields`. Most codes select a boolean `class_<CODE>` flag. `CELL` selects cellulose-based polymers through `source_field: polymer_class`, `operator: equals`, and numeric `value: 23`. Use the raw code only when advertised. A field called `class_CELL` does not establish CELL availability. If the class is absent, explain the limitation and use a corroborated exact motif only if it addresses the question. Treat DB classification and chemical classification separately. `SMALL_MOLECULE` selects numeric DP=1. Use the [DP rules](structure-depiction.md) for explicit polymer-only requests, small-molecule exclusion, and the numeric fallback when the class is absent.

All three request tools use `polymer_classes`; `class_logic: "any"` is OR and `"all"` is AND. Filter groups combine with AND. A physical row may belong to multiple classes, so class-group counts can overlap. For cellulose generally start with the class. Add an exact SMARTS constraint when a derivative requires a specified motif.

<!-- mcp: search_polymers -->
```json
{"request":{"polymer_classes":["CELL"],"fields":["UUID","smiles_list","polymer_class","density"],"limit":20,"include_total_count":true}}
```

<!-- mcp: aggregate_polymers -->
```json
{"request":{"polymer_classes":["CELL","PEST"],"class_logic":"any","properties":["density"],"group_by":"class"}}
```

Check present-day index eligibility independently of ordinary CELL search or aggregation. CELL rows were present in the November 30, 2026 public release and all were excluded from that similarity index. A live index can have different coverage. The `EXCLUDED_SMALL_MOLECULE` status describes server eligibility for a representation such as one without the required terminal dummies. It gives no measured molecular weight.

# Experimental and application workflow

1. For experimental or application tasks, resolve target properties and operating conditions. For a thermally conductive insulating film, consider thermal conductivity in the relevant direction, electrical conductivity or resistivity, dielectric breakdown strength when relevant, and the service temperature relative to Tg. Permittivity and dielectric loss characterize response to an electric field and leave the insulation constraint unresolved on their own. Identify which constraints are required. Simulation-only requests follow the MD workflow and can omit Evidence.
2. Use `get_dataset_info` and `list_search_fields` for current MD definitions, units, quality flags and revision. Use `get_sim2real_catalog` with a property query and `include_metric_definitions` for canonical IDs, aliases, role-specific coverage, permitted use and release metadata. An absent tool, blocked call, unsupported property, tool error, and a successful empty result each require a different explanation.
3. Use bounded `search_sim2real_evidence` queries by canonical target and relevant source. For Indirect, `md_property_id` selects the predicted Source MD property and `experimental_property_id` the measured target. Check strong associations of either sign. Use absolute-value sorts or confirmed separate positive/negative queries where supported. Check returned sort metadata and page completeness before claiming an ordering. Keep filters and sort fixed when following `next_cursor`. Stop on null, repeated cursors, or changed release.
4. Fetch shortlisted `get_sim2real_evidence` records at the returned `evidence_revision`. Fetch member and independent Source validation by their separate IDs where relevant. Keep Catalog, Search, Detail and validation within one Evidence release. Record the searched MD revision, Evidence revision and original source MD revision separately. Preserve `not_recorded` as unknown.
5. Retrieve bounded MD candidate records or a legitimately available exact predictor for each target. Verify axes, definitions, conditions and authorization, then choose an estimate, proxy, hypothesis or explicit gap. Where an eligible fit guides selection, apply it to the relevant predictor and retain the user's other constraints. For an uncomputed target, use relevant Indirect Evidence and corroborating chemistry to identify candidate screening variables. [Evidence interpretation](evidence-interpretation.md)
6. When similarity produced the shortlist, carry its seed, index release and score separately from candidate MD properties and Evidence. Resolve Evidence applicability for the actual candidate conditions. Leave unknown or uncomputed outcomes as gaps. Keep Tanimoto, MD values and Evidence metrics on their own scales.

## Small-molecule and depiction requests

<!-- mcp: search_polymers -->
```json
{"request":{"polymer_classes":["SMALL_MOLECULE"],"fields":["UUID","DP","search_smiles","density"],"limit":3,"include_total_count":true}}
```

<!-- mcp: aggregate_polymers -->
```json
{"request":{"polymer_classes":["SMALL_MOLECULE"],"properties":["density"],"statistics":["mean","min","max"]}}
```

Use this minimum only for an explicit polymer-only request when numeric and
filterable DP is defined as an integer degree of polymerization.

<!-- mcp: search_polymers -->
```json
{"request":{"property_filters":[{"field":"DP","min":2}],"fields":["UUID","DP","search_smiles"],"limit":3}}
```

<!-- mcp: draw_chemical_structure -->
```json
{"smiles":"*CC(c1ccccc1)*"}
```

<!-- mcp: render_chemical_structure -->
```json
{"smiles":"CCO"}
```
