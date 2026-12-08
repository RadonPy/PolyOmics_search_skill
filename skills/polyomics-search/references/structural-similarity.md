# Periodic Morgan structural similarity

SMALL_MOLECULE filters the MD cohort by numeric DP=1. Inspect index coverage
separately. A zero-dummy molecule does not meet the periodic query graph
requirements. Report an unsupported query, an unindexed cohort, and zero hits
after filtering distinctly. For an image of a database hit, use its raw
search_smiles and preserve the record UUID. [Depiction and DP rules](structure-depiction.md)

## Choose a query format

| Format | Input |
|---|---|
| `uuid` | Prefer the exact public UUID for a known PolyOmics record. Maximum 200 characters. The query record can belong to a different class from the candidates. |
| `repeat_smiles` | Default. A connected, sanitized repeat unit with two degree-one terminal dummies attached to real atoms by single bonds. Use `*` or `[*]` at both ends, or two `[1*]` dummies. The server constructs the trimer. Maximum 1,024 characters and 256 parsed atoms including dummies. |
| `search_smiles` | Pass an existing finite linear trimer as supplied. Maximum 8,192 characters and 768 parsed atoms including dummies. The server checks the graph and padding distance. The calling side establishes the supplied degree of polymerization. |

Identify the actual representation before calling. Preserve attachment sites, bond orders, and stereo. Use a stored trimer in `search_smiles` mode and verify the meaning of `smiles_list` before using it. If a material name could refer to several repeats, state a grounded assumption or ask for the structure. Use only verified UUIDs.

## Discover the method and index state

Call `get_similarity_methods` with `{}` when first using similarity in a session or when its revision or availability changes. This call reports the state for the active Dataset revision without downloading the index. Read method, algorithm and index format, query formats, limits, fingerprint, preprocessing, limitations, representative policy, coverage and available release metadata. Use only supported live settings.

| State | Action |
|---|---|
| `ready` | Run the search and verify the returned revision. |
| `not_loaded` | Make one actual similarity call to allow lazy loading. |
| `disabled` | Explain that similarity is disabled and use an independent search route if appropriate. |
| `missing`, `incompatible`, `corrupt`, `unavailable` | Treat as index failures. Explain the gap or use ordinary class, property or exact substructure search. |

Compare `index_verified_revision` with the result's `dataset_revision`. The index load or build revision can be older when the source file is byte-identical. Check `stale`, `source_file_sha256`, `index_manifest_sha256` and `index_release_id`. Refresh or keep results separate if the active Dataset revision or index release changes during exploration.

## Submit a search

Pass the body under `request`. The current method is `periodic_morgan_tanimoto` and the supported config is `all_data`. Supply a nonblank query without control characters. `limit` is an integer from 1 through 100 (default 20). `min_similarity` is finite from 0 through 1 inclusive (default 0). `unique_structures` defaults to true and `exclude_self` to false.

Shared filters are AND-combined across groups. Use up to 16 numeric `property_filters` with a real field and one or two finite inclusive bounds, up to 32 `polymer_classes` with `class_logic` (default `any`), an optional exact `structure` filter (default format `smarts`, `use_chirality: false`), up to 16 literal, case-sensitive `text_filters` (`equals` or `contains`), and up to 16 `quality_filters` for actual non-class boolean fields. Use only task-relevant quality constraints. Request up to 80 real `fields`, or omit them to use server defaults. Resolve names and units first. `sort`, `cursor`, and `include_total_count` belong to ordinary search.

Example for PS-like candidates with a refractive-index requirement, after confirming the field and scale. The thresholds belong to this example.

<!-- mcp: search_similar_polymers -->
```json
{
  "request": {
    "query": "*CC(c1ccccc1)*",
    "query_format": "repeat_smiles",
    "method": "periodic_morgan_tanimoto",
    "limit": 20,
    "min_similarity": 0.3,
    "exclude_self": true,
    "unique_structures": true,
    "property_filters": [{"field": "refractive_index", "min": 1.6}],
    "fields": ["density", "refractive_index", "tg"]
  }
}
```

## Interpret the returned cohort and rank

Check the application's `ok` before using `results`. Read `query` for the input, format, canonical finite trimer and structure ID. Rows include the UUID, stored and canonical search representation, any available `smiles_list`, `structure_id`, score, count of matching records in the structure, physical `file_row_number` and requested properties.

| Outcome | Meaning and response |
|---|---|
| `filtered_record_count = 0` | No source rows passed the filters. |
| Filtered count positive, `indexed_filtered_record_count = 0` | Source rows exist and none can be scored in this index. Report `excluded_filtered_record_count` and `excluded_filtered_by_status`. Use ordinary search or aggregation for the underlying cohort where useful. |
| Indexed count positive, `matching_record_count = 0` | No indexed rows remain after threshold and self-exclusion. Keep hard constraints. |
| Some rows excluded | State that scores cover the indexed subset. Filtered count equals indexed count plus excluded count. |
| `has_more = true` | The limit truncated the ranked results. Use a larger limit up to 100 or explicit cohort slices as appropriate. Similarity has no pagination cursor. |

`NO_INDEXED_CANDIDATES` can accompany a successful response even when the source cohort is empty. Use the counts to explain it. Carry forward `STRUCTURAL_SIMILARITY_SCOPE` and relevant warnings.

`matching_record_count` and `matching_structure_count` count records and unique finite canonical trimer IDs after threshold and self-exclusion. `total_matches` follows the selected grouping mode. Read `returned_count` and `count_is_exact` separately. `unique_structures: true` groups by structure ID and selects a representative by ascending UUID (null last), then physical row number. Report that row's property and retrieve other runs before comparing simulation conditions. `unique_structures: false` retains physical records within the same limit. `exclude_self: true` removes the query's entire structure ID. Distinct structures with score 1 can remain.

Server order is similarity descending, then structure ID, UUID with null last, and physical row number ascending. Sorting the returned candidates by a property only ranks the retrieved Top-K. Use ordinary property search for a global property optimum.

## Errors and fallback

- For `INVALID_STRUCTURE`, `INVALID_ARGUMENT`, `UNKNOWN_FIELD` or `INVALID_FIELD_TYPE`, check the supplied structure or active schema. Correct only an unambiguous input problem.
- For `UNSUPPORTED_QUERY_STRUCTURE`, read the chemistry reason. Zero-dummy molecules, unsupported topology or terminal-dependent double-bond stereo may fail. For terminal stereo, use a genuinely available stored trimer or eligible UUID. Keep the original stereo.
- For `NOT_FOUND` or `AMBIGUOUS_UUID`, recheck the supplied UUID and state the ambiguity where it remains.
- For `SIMILARITY_DISABLED`, `SIMILARITY_INDEX_MISSING`, `SIMILARITY_INDEX_INCOMPATIBLE` or `SIMILARITY_INDEX_CORRUPT`, disclose that scores were unavailable. Ordinary MD search can function independently.
- For `SERVER_BUSY`, `TIMEOUT`, `UPSTREAM_UNAVAILABLE` or transport failure, follow any server instruction and retry at most once when appropriate. Reduce admissible candidate scope or requested fields when helpful. A smaller Top-K alone may leave the same number of candidates to score. For `QUERY_TOO_COMPLEX`, split compatible conditions or fields and treat the failed call as unobserved.

If exact similarity is unavailable, label class, property and substructure candidates by how they were obtained. Keep similarity unknown for unscored candidates. Label general chemistry reasoning as database-unverified when the database could not be searched.

## Explain what the score represents

The server preserves the finite linear trimer and pads it on both sides for fingerprinting. Only the central real atoms provide Morgan centers. The current binary radius-2 (ECFP4-like), 2,048-bit fingerprint uses bond types, ring membership and redundant environments with chirality disabled. Tanimoto is the size of the common on-bit set divided by that of the union. Use server results and live method metadata.

Score 1 means matching fingerprint bits. Distinct finite structures, repeat-unit choices, stereoisomers and bit collisions can share a score of 1. The structure ID identifies a finite isomeric canonical trimer. The score does not resolve tacticity, copolymer composition or sequence, branching, molecular weight, crystallinity, orientation, synthesis or performance. A high score establishes no experimental probability or property equivalence. Use [exploration strategies](search-strategies.md) to combine score, chemical diversity, measured or simulated properties and applicable Evidence.
