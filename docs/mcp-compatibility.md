# MCP compatibility

The production endpoint is `https://yhayashi1986-polyomics-mcp.hf.space/gradio_api/mcp/`. It accepts anonymous Streamable HTTP. The v1.8.0 strict check covers twelve tools and records the protocol, schema hashes and advertised annotations. [Historical similarity and CELL receipt](live-mcp-similarity-cellulose.json) · [Prior receipt](live-mcp-proactive-sim2real.json)

| MD tool | Input shape |
|---|---|
| `get_dataset_info` | No arguments |
| `list_search_fields` | Optional category: `property`, `class`, `all` |
| `search_polymers` | `request` with published property, class, structure, text and quality filters, fields, sort, limit, cursor and count options |
| `get_polymer` | `uuid` with optional `fields` and `config` |
| `aggregate_polymers` | `request` with shared search filters, properties and optional statistics, grouping and quantiles |
| `get_similarity_methods` | No arguments |
| `search_similar_polymers` | `request` with repeat SMILES, stored trimer or UUID, similarity controls and shared filters |

The search, aggregation, similarity, and Evidence responses use an `ok` JSON envelope. The live check covers snapshot consistency, a bounded class/property search, ranking, detail, aggregation and invalid input. SMARTS matches the finite graph in `search_smiles`. Read units and field names from the live schema and field catalog. The [2026-11-19 baseline](live-mcp.json) describes the five MD tools before Evidence was released.

The [Evidence 1.5.0 contract](evidence-contract-v1.5.md) covers `get_sim2real_catalog`, `search_sim2real_evidence`, and `get_sim2real_evidence`. Distinguish missing tools, an empty released catalog, an incompatible contract, and an outage. The [v1.4.0 live receipt](live-mcp-v1.5.json) remains historical. Source MD, evidence storage, and release revisions are distinct.

Discover `CELL` through `polymer_class_definitions`. It selects the numeric source field `polymer_class` equal to 23. Check the index state and current cohort counts before claiming similarity coverage. Host discovery can lag behind the public server, so verify that both similarity tools are offered by the selected app in an interactive chat. [Similarity contract](../skills/polyomics-search/references/structural-similarity.md)

`draw_chemical_structure` and `render_chemical_structure` accept a top-level
`smiles` string. Draw returns JSON status and one native PNG on success. Draw
domain errors return JSON status with no image and retain `isError=false`.
Render publishes structured status and one PNG in
`_meta.polyomics.image.data` on success. Its domain errors set `isError=true`
with structured error status and no image. Render binds
`ui://polyomics/chemical-structure-v1.html` with MIME `text/html;profile=mcp-app`.
The host determines native display and app card support. [Depiction reference](../skills/polyomics-search/references/structure-depiction.md)

The operations read a bounded public dataset. MCP tool annotations come from the server. The live report records missing flags as null. [Public submission requirements](public-submission.md)
