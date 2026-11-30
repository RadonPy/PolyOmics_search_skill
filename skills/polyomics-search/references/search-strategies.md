# Exploration strategies

## Reference-based search

Confirm the polymer's precise structure or use a known UUID or stored trimer. Discover the method, request a bounded Top-K and compare the actual reported scores and MD properties. For alternatives, explain what excluding the reference structure removes. Resolve simple requests with the smallest useful set of calls.

## Property-constrained similarity

Check the reference's MD value or relevant cohort statistic at the same Dataset revision. Establish the target direction, field definition and unit. Apply the property and structural constraints in the same similarity request. The bounds are inclusive. Filter away ties after retrieval for a strict improvement request and disclose that the original server Top-K included ties if it affects completeness. An experimental benchmark remains distinct from an MD baseline.

Example for PS-like structures containing a specified ester motif. Adjust the query or motif only to reflect the requested representation and chemistry.

<!-- mcp: search_similar_polymers -->
```json
{"request":{"query":"*CC(c1ccccc1)*","query_format":"repeat_smiles","structure":{"format":"smarts","query":"[#6][CX3](=[OX1])[OX2][#6]"},"exclude_self":true,"limit":15}}
```

Preserve hard requirements when yields are low. Adjust an illustrative similarity threshold or other soft constraints only within the user's intent and record the adjustment. Use ordinary search for global property ranking.

## Multiple reference structures

Use genuinely different representative seeds and separate requests with a comparable method, filter set and snapshot. For example, confirm the repeat units or UUIDs for PET, PBT and PEN individually. Combine results by `(dataset_revision, structure_id)` within the same index release. Retain observed scores and source UUIDs per seed. Keep records with distinct simulation conditions separate when comparing their properties. In physical-record mode use `(dataset_revision, file_row_number)` to distinguish records even when UUIDs are duplicated or null.

The maximum of observed seed scores can serve as a shortlist order. A score from a seed that did not return a structure remains unknown. Independent Top-K lists give a partial union of candidates, and the observed maximum ranks only that union. Re-fetch or separate results after a revision or index change. Choose chemistry families, property compliance and Evidence suitability alongside peak score.

## Bounded iterative exploration

1. List hard application criteria, soft preferences, available direct MD properties, plausible proxies and unevaluated requirements.
2. Create independent starting cohorts with property, class and exact substructure search. Use distribution or quantile summaries where they inform thresholds.
3. Choose a small chemically diverse set of qualifying seeds. Search their neighborhoods while retaining the independent cohorts.
4. Compare candidates against hard constraints, check missing values and assess applicable published Evidence. Keep synthesis, processing, degradation and other outcomes that lack evidence as open questions.
5. Stop when enough plausible candidates are found, new searches add little diversity or the budget is exhausted. For a complex search start with roughly 2–4 seeds, 10–30 results per seed and at most 1–2 additional rounds when useful. Adjust to user scope, evidence and server conditions. Avoid duplicate requests and large parallel batches.

For example, an application screen for biodegradable fishing nets can start from several plausible polymer families under the mechanical, moisture and service conditions of interest. Use released degradation data only when it exists and applies. Keep marine degradation, entanglement, processing or service-life assertions separate from available database evidence. See [MCP workflows](mcp-workflows.md) and [evidence interpretation](evidence-interpretation.md).
