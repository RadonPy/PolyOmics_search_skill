# Release checklist

## Local candidate

- [ ] Run the offline suite and validate standalone, portable, and workspace profile contents, including the database identity and 30-character subtitle.
- [ ] Rebuild the tracked ZIPs twice and compare their hashes. Run the English text and link check on source and package content.
- [ ] Run the optional read-only strict checks against all twelve public MCP tools. Compare the five MD schemas with the baseline. Check SMALL_MOLECULE counts, CELL, similarity provenance, draw and render envelopes, and the MCP Apps resource.
- [ ] Check a live public Direct fit and candidate for applicability and an Indirect fit for exact predictor availability and its validation scope. Record any gate that prevents a numerical example.
## Publication and host acceptance

- [ ] Open the feature PR and check its remote commit and CI status.
- [ ] Register or verify the intended cloud app and run the full [Web checks](web-compatibility.md#web-acceptance) with an eligible user.
- [ ] Run a representative portable workflow on a compatible desktop host and verify the updated metadata in the existing listing on each accessible host.

Public directory submission is a separate approval path. Verify the published listing before reporting directory availability. [Public review checklist](public-submission.md)

## Update the existing plugin after review and merge

1. In the managing workspace or personal account, verify the existing PolyOmics Search plugin's backend ID, scope, version, current release, sharing and your update permissions. Also verify the existing registered MCP app ID for a Web build. Record the old package and release for recovery.
2. Rebuild the standalone and portable ZIPs from the merged commit. Build the workspace ZIP privately with the verified app ID where appropriate. Check hashes against reproducible output and rerun package and MCP validation. [Build commands](developer-testing.md)
3. Use the owning source sync or supported update operation for the same plugin ID. Use the current release ID as an update guard where supported. Preserve the connection, users, permissions and icons.
4. Verify the new version and existing sharing, then test a fresh chat in each intended host. Confirm the app offers the expected tools, then run the CELL, Evidence, and [depiction cases](depiction-acceptance.md). If needed, restore the previous recorded release through the owner-supported recovery flow. [Acceptance cases](similarity-acceptance.md) · [Workspace Web setup](web-compatibility.md)
