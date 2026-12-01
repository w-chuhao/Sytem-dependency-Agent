# Company transfers

Latest handbook handoff: [R12 document versioning plan](company_handover_document_versioning_r12_2026-11-27/README.md).
Five Markdown destination files only, additive to the existing handbook. Unzip
locally and compare/copy individual files into Coder. No rebuild or migration.
Prepared; sending/live copying unverified. See [the ledger](versions.md).

Latest prepared runtime overlay: [R44 reviewed learning](company_evidence_reviewed_memory_r44_2026-11-19/README.md),
requiring R43/R42 and their recorded baseline. Copy individual files after local
extraction and live comparison; see the [single ledger](versions.md) for status.

Latest explanation follow-up: [R43 answer interpretation](company_evidence_answer_explanation_r43_2026-11-19/README.md).
Two prompt files and three guides, additive to R42. Copy R42 first if not yet
applied, then R43 replacements before one shared backend rebuild. Existing R42
ZIP is unchanged. Prepared; sending/live behavior/deployment unverified.

Latest chat-context handoff: [R42 bounded context assembly](company_evidence_context_assembly_r42_2026-11-19/README.md).
Narrow runtime/docs overlay from the synchronized company snapshot. Copy the
individual files after local extraction, then rebuild the shared backend image
and recreate its three consumers. Prepared; sending/deployment unverified.

Latest evaluator handoff: [R41 clean report](company_evidence_rag_clean_report_r41_2026-11-17/README.md).
Narrow code/docs overlay; reviewed Recall/NDCG, concise full report, unchanged
workspace output. Prepared; sending/deployment unverified.

Current evaluator output handoff: [R40 workspace JSON](company_evidence_rag_workspace_output_r40_2026-11-17/README.md).
Additive runner/ignore/docs update for direct Coder workspace output. Requires
existing evaluator baseline and backend rebuild; no model/data/mount changes.
Prepared, sending/deployment unverified. Earlier pending archives retained.

Current documentation handoff: [R11 current guides](company_handover_current_docs_r11_2026-11-17/README.md).
Only affected company Markdown files: concise print/save commands, the requested
report directory and current-system wording. No runtime update or rebuild.
Prepared; sending/live copying unverified. Earlier pending packages retained.

Previous narrow documentation handoff: [R10 evaluator guide](company_handover_evaluator_docs_r10_2026-11-17/README.md).
Five changed handover pages only: detailed/compact operation, flow, scoring and
explained shortcuts. Additive to the existing handbook; R39 runtime is separate.
Prepared, sending/installation unverified. Copying docs needs no rebuild.

Current evaluator handoff: [R39 report v23](company_evidence_rag_context_evaluator_r39_2026-11-17/README.md).
Narrow seven-file evaluator overlay; default detailed output and bounded context
expansion with separate child coverage. Prepared, sending/deployment unverified.
Unzip locally, compare and copy individual files into Coder; no tests/private data.
Prerequisites, verification and artifact hash are in [versions.md](versions.md).

Latest answer-presentation handoff: [R38 AI explanation](company_evidence_ai_explanation_r38_2026-11-06/README.md).
Non-simple investigations request explanation; simple lookups remain concise.
Includes R37 prompt layout plus UI heading. Backend and frontend rebuild needed;
no env/data change. Prepared, live output/installation unverified.


Previous prompt-only handoff: [R37 answer layout](company_evidence_answer_layout_r37_2026-11-06/README.md).
Two prompt files align writer/verifier placement for outage/next-step questions;
no universal format check or V6 implementation. R36 code rollback remains separate
if V6 is still installed. Prepared; live deployment/quality unverified.


Current Markdown-only handoff: [R9](company_handover_md_r9_2026-11-11/README.md).
108 destination files include R7's full docs, R8 shortcuts and repository-takeover
updates throughout maintained guidance. Access is assumed, storage/configuration/
data checks retained, CA setup conditional. R5 templates and runtime changes
remain separate. No rebuild for docs; sending/installation unconfirmed.


Current evidence handoff: [R36 V5 restore](company_evidence_v5_restore_r36_2026-11-06/README.md).
V6/R34 is withdrawn and its temporary artifacts retired. V6 remains a suggestion
only. R36 includes reviewed replacement files and explicit source-removal steps;
no database deletion/backfill is required. Minimal environment examples R5 and
other handover files remain separate. Prepared/sent/live rollback are distinct.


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
