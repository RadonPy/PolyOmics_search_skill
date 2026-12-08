# PolyOmics Search

![PolyOmics Search icon](assets/polyomics-square.png)

PolyOmics is a large-scale public computational polymer property database based primarily on all-atom molecular dynamics (MD). Search and shortlist polymers by simulated properties, class, exact SMILES/SMARTS substructure, or periodic Morgan similarity. Find structural analogs under property and class constraints and use published Sim2Real evidence to assess estimates, proxies and design decisions. Ask application questions in your own language. The v1.8.0 local candidate adds small-molecule MD search and depiction through compatible MCP hosts.

| Distribution | Intended use | Prerequisite |
|---|---|---|
| [Standalone Skill](dist/skill.zip) | Compatible Skill runtimes | A separate PolyOmics MCP connection |
| [Portable plugin](dist/polyomics-search-plugin.zip) | Desktop, compatible portable hosts, and public remote-MCP submission preparation | A compatible host and MCP access. Direct import may be labeled Desktop only. |
| Workspace Web plugin | ChatGPT Web within a specific workspace | A registered PolyOmics cloud app, eligible workspace and role, and app access. [Build it locally](docs/web-compatibility.md). |
| Public directory plugin | Supported ChatGPT and Codex surfaces after publication | An approved, published listing and user eligibility. [Review preparation](docs/public-submission.md). |

[Installation](docs/installation.md) · [MCP compatibility](docs/mcp-compatibility.md) · [Development and tests](docs/developer-testing.md) · [v1.8.0 implementation results](docs/implementation-report-v1.8.0.md)

Try “Find candidates for a thermally conductive insulating film and assess the experimental evidence.”

Try “Find polymers similar to PET and show their simulated properties” or “Find cellulose-based polymers with high elastic modulus.” Cellulose uses the `CELL` class where advertised. For CELL analog queries, inspect the live indexed-candidate count and use ordinary class search when the source rows are outside the similarity index. Similarity describes local fingerprint environments and leaves material identity and experimental performance to separate evidence. [Search and class workflow](skills/polyomics-search/references/mcp-workflows.md) · [Similarity and coverage](skills/polyomics-search/references/structural-similarity.md)

An eligible Direct fit yields a newly calculated exploratory point estimate from the public MD value. Indirect fits need their exact published Source-only predictor or a separately verified bridge. Otherwise, the signed association may support proxy screening. The Skill reports applicability, uncertainty, and independent experimental validation status. Private matched measurements, pair identities, and Source outputs remain outside the workflow.

The [observed contract](docs/evidence-contract-v1.5.md) describes tool inputs and response shapes. The live catalog remains the source for current definitions, metrics, releases, and caveats. No package hosts another copy of the scientific data.

Use English for repository contributions, including instructions, examples, metadata, and test comments. Keep exact tool identifiers, citations, and scientific symbols. This policy does not restrict user queries or generated answers. Run the [repository check](docs/developer-testing.md) before submitting changes.

Sources: [PolyOmics dataset](https://huggingface.co/datasets/yhayashi1986/PolyOmics) ([dataset DOI](https://doi.org/10.57967/hf/7475)), [PolyOmics paper](https://doi.org/10.48550/arXiv.2511.11626), and [MCP Space](https://huggingface.co/spaces/yhayashi1986/PolyOmics_MCP). The source code follows the [BSD 3-Clause license](LICENSE). See [data sources and privacy](docs/privacy-and-data-sources.md) for data rights.
