# Company transfers

This is temporary delivery space. The latest company source lives in
[company_code/](../company_code/README.md); the single maintained version ledger
is [versions.md](versions.md).

1. Update and test the company snapshot, then update relevant environment,
   implementation and session context.
2. Record the new revision's purpose, exact files, prerequisites, verification
   and source provenance in the ledger. Prepare a narrow ZIP and its staging
   folder containing only requested files at destination-relative paths. Add a
   README only for required commands/setup; no copy lists, checksum files,
   manifests or helper scripts unless requested or essential to the change.
3. Compare package contents with the snapshot after documented transport
   conversions. Once recorded and verified, redundant staging copies can go.
4. Extract the ZIP into a separate local folder. Copy/paste the extracted files
   or their complete contents into remote NGINe Coder, preserving relative paths;
   the user cannot copy ZIPs into Coder. Record delivery/removal when known.
5. Confirm live application separately. Prepared, sent and confirmed deployed
   are distinct states; absence of a ZIP proves none of them.

Earlier production delivery copies were retired on November 3. Workflow export
ZIPs are present; see the ledger for delivery status. Old exact code
revisions cannot be restored from a latest-only snapshot or file hashes; record
existing Git commits/tags when available if historical recovery matters.
Do not regenerate old ZIPs merely because a historical link names one.

The accepted November 3 OpenCode handoff is `workflow-opencode.zip`: only
`.opencode/skills/workflow/SKILL.md` and its five references, without OpenAI
metadata or transfer extras. The company-code-context exports were earlier scope
mistakes, not the requested workflow skill. Unzip locally and manually copy the
skill files into the remote Coder project. The user reported the accepted workflow export sent on November 3; installation
remains unverified. Evidence retrieval V4 corresponds to R32 and is recorded
as likely sent, preserving the user's uncertainty. The next evidence revision
is recorded in the ledger; the next workflow numbered revision is R3.

Extract ZIPs locally; stage loose production files outside the remote checkout
when practical, then compare/merge only the requested relative paths. Run rebuilds in
Coder. Preserve private configuration, TLS and volumes.
Tests stay in the snapshot and are excluded from delivery unless requested.

[Retirement audit](../archive/maintenance/transfer-retirement-2026-11-03.md) |
[Diagnostic exceptions](../archive/diagnostics/README.md) |
[Company context hub](../README.md)

## Latest-sent retention

Continue each family's R sequence. Use the
[delivery table](versions.md#delivery-tracking-and-retained-copies) to see the
latest candidate, confirmed sent revision/date and retained ZIP. Keep one ZIP
of the latest confirmed-sent revision per family, plus newer pending packages.
After confirmation of a newer sent revision, retire older sent ZIPs/duplicate
staging after verification; keep their metadata. Never infer sending from a
missing file or recreate an exact sent revision from newer candidate source.
