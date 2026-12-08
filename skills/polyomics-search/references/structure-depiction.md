# Small-molecule records and structure depiction

Use `list_search_fields(category="all")` to check the class definitions and the DP
field. SMALL_MOLECULE selects numeric DP=1. CELL selects polymer_class=23. Classes may overlap.
Use class_logic any/all for OR/AND and combine class constraints with other
filters using AND. Missing DP is not 1. Do not classify oligomers by assumption.
For an explicit polymer-only request, if DP is defined as an integer degree of
polymerization, intersect the existing DP conditions with min=2. Report
contradictions and do not weaken existing filters. Otherwise use only conditions
supported by the live definition. DP>=2 does not guarantee high molecular weight
or exclusion of oligomers. Do not add implicit DP filters to ordinary searches.

For small molecules request UUID, DP, search_smiles and the desired properties.
If SMALL_MOLECULE is absent, ordinary search and aggregation can use DP min=1
and max=1 when the catalog reports a numeric `dtype`, `searchable: true`, and the
schema supports numeric property filters. Otherwise report the missing constraint.
Check the same catalog requirements before adding an explicit polymer-only bound.
A null DP establishes neither class. Keep polymer-derived Sim2Real Evidence
separate from small-molecule MD values unless applicability is independently verified.

Periodic Morgan similarity indexes connected two-terminal linear blocks. A
zero-dummy small molecule is not an indexed query. Check the advertised method
and coverage. Distinguish NO_INDEXED_CANDIDATES and UNSUPPORTED_QUERY_STRUCTURE
from a zero-result search. Offer property or exact substructure search when
appropriate. Do not invent fingerprints, add dummy atoms, or trimerize inputs.

Draw only on request or when visualization is explicitly useful. Each call
takes one SMILES. For multiple images work sequentially, respect the requested
count, and if unspecified show one to three representative candidates. On
SERVER_BUSY wait briefly and retry at most once. Report other errors.

For a depiction-only request with supplied SMILES, draw that finite graph directly.
Dataset, class, and Evidence queries are only needed for record identification or
additional requested data. For a database hit retain UUID and pass its exact raw
search_smiles. Reuse an already available raw value for the same record. If missing, retrieve it by
get_polymer. If unavailable or ambiguous, do not draw. Do not substitute
smiles_list or canonical_search_smiles. Distinguish a user-supplied repeat unit
from the stored graph. A record's DP is the MD record value and need not equal
the depicted graph's degree of polymerization. A known compound identified only
by name needs a reliable SMILES and must not be described as a database hit
without a matching record.

Pass plain SMILES only. The limits are 1024 characters and 256 atoms. The server
trims leading and trailing spaces; internal whitespace, control characters,
names, SMARTS, and CXSMILES are invalid. Never silently truncate.

Honor an explicitly named depiction tool and any prohibition on fallback. If
MCP Apps support is confirmed and render_chemical_structure is available, use
it for display. If host support is unknown and render is available, try render
once. Use draw_chemical_structure when MCP Apps are known to be unsupported
or render is unavailable, provided draw is available and the user permits it.
When the user names a tool that is unavailable, report that limitation. When
render succeeds and the host confirms display is unavailable, draw is an
option only if the user permits fallback. When display is unconfirmed, report
generation and display status separately. Avoid a duplicate call in that case. Do not bypass chemical input errors by switching
tools. Do not generate a replacement image, invent a URL, or paste Base64.

draw_chemical_structure returns JSON TextContent and one image/png ImageContent
for success. The status has ok, kind, format, mime_type, width, height,
canonical_smiles, png_sha256 and warnings. Record the submitted input separately.
Domain errors return ok=false and no image, even when isError=false.

render_chemical_structure provides structuredContent with the status and
input_smiles. The app receives one PNG in result metadata at
`_meta.polyomics.image.data`, version 1. Render echoes the exact submitted input_smiles, including outer spaces. Domain
errors set isError=true and provide structured error status without a PNG. Its static resource is
`ui://polyomics/chemical-structure-v1.html` with MIME
`text/html;profile=mcp-app`. Host rendering support varies. A successful tool
call alone does not establish that an image was received or displayed. The
render tool is MCP-only. The server shares a single worker, a 15 second budget,
and a 512 KiB PNG limit.
