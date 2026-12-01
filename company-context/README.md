# Company context

Latest documentation handoff: [R12 document versioning plan](transfers/company_handover_document_versioning_r12_2026-11-27/README.md).
Whole-file replacement and retention design with roadmap agent guidance;
documentation only, snapshot synchronized, live copying unverified.

Latest runtime handoff: [R44 reviewed reusable learning](transfers/company_evidence_reviewed_memory_r44_2026-11-19/README.md).
Preview-only overviews, explicit human memory approval, independent document search
and bounded original support; authentication/authorization ownership added to handover.
Company source synchronized; 732 backend tests and frontend validation passed.
Prepared; sending and deployment unverified. Requires R43/R42 and their baseline.

Latest answer-explanation handoff: [R43 interpret the findings](transfers/company_evidence_answer_explanation_r43_2026-11-19/README.md).
Small additive prompt/docs follow-up to R42: historical incident documents count
as history, and AI explanation interprets the answer instead of listing sources.
Snapshot synchronized; 188 company tests passed. Prepared; rollout unverified.

Latest chat-context handoff: [R42 bounded context assembly](transfers/company_evidence_context_assembly_r42_2026-11-19/README.md).
The company source snapshot is synchronized, preserving its semantic selector,
JSON parser and provider clients. 185 focused offline tests passed. Prepared;
sending, live copying and deployment remain unverified.

Latest evaluator handoff: [R41 clean report](transfers/company_evidence_rag_clean_report_r41_2026-11-17/README.md).
Narrow code/docs overlay; reviewed Recall/NDCG, concise full report, unchanged
workspace output. Prepared; sending/deployment unverified.

Latest narrow docs handoff: [R11 current guides](transfers/company_handover_current_docs_r11_2026-11-17/README.md).
28 affected company Markdown pages: concise full/summary commands, report path
and current-system wording. No runtime source or mount change; no rebuild for
copying docs. Sending/live copying remain unverified.

Start here for the separate company/Linux Coder environment. Choose a folder
by purpose; dated notes and packages do not establish what is deployed live.

| Folder | What belongs here | Start with |
| --- | --- | --- |
| `environment/` | Company host, containers, TLS, storage, providers and model configuration | [Environment guide](environment/README.md) |
| `references/` | Snapshot provenance, retrieval/evaluation guidance and transfer dependencies | [Reference guide](references/README.md) |
| `transfers/` | Version ledger and temporary delivery packages | [Transfer index](transfers/README.md) |
| `company_code/` | V5 with R44 reviewed learning on R42/R43; evaluator R41 candidate; live deployment unverified | [Snapshot status](company_code/README.md) |
| `archive/` | Dated sessions, original evidence, earlier plans, legacy artifacts and cleanup records | [Archive guide](archive/README.md) |

For setup and recovery commands, use the [handover handbook](../handover/README.md)
and its [setup instructions](../handover/setup-instructions/README.md).
The source snapshot remains in [company_code/](company_code/README.md).
For a code update, compare that snapshot with the full relevant revision family
in the [ledger](transfers/versions.md), then check the live checkout.

Agents follow [AGENTS.md](AGENTS.md) and the
[company-code-context skill](../.codex/skills/company-code-context/SKILL.md).
Start with the relevant environment/reference guide; open history when it helps
explain an incident, decision, prerequisite or unverified rollout.

For the portable OpenCode workflow, see the
[export guide](../.codex/skills/company-code-context/references/workflow-export.md).
The accepted ZIP contains `.opencode/skills/workflow/SKILL.md` and its five
references. Future exports contain only the requested skill, with a README only
for required commands/setup and no transfer extras. Extract locally, then
copy/paste files into remote NGINe Coder; ZIP upload is unavailable. Context and
source snapshots are not bundled. Installing a skill deploys no app code.

Latest full prepared docs delivery: [Markdown-only handbook R9](transfers/company_handover_md_r9_2026-11-11/README.md).
108 destination files incorporate R7/R8 and the repository-takeover rule across
maintained docs. Access is assumed; storage/configuration/data checks remain.
No rebuild for copying docs. Sending/runtime installation remain unverified.

## Current company handover

The [maintained handbook](../handover/README.md) was audited on November 3
against the reconciled company source and revision ledger. Start there for
setup, recovery, source contracts and pending company acceptance. The handbook
bundled inside `company_code/handover/` was refreshed on November 6 for the
company R3/V5-R35 transfer, excluding interview and RAG V6 upgrade content.
The maintained top-level handbook remains the local editing entry point.

The [audit and source boundaries](references/current-company-code.md#handover-audit-and-current-entry-points)
record the company-specific features and verification limits. The
[dated audit record](archive/sessions/current-session-2026-11-03.md#company-context-second-pass)
records the follow-up checks. No new application revision or deployment is implied.

## Finding older paths

| Former location | Current location |
| --- | --- |
| `docs/company-context/`, later `notes/` | Environment guides in `environment/`; snapshot/RAG in `references/`; ledger in `transfers/versions.md`; dated sessions in `archive/sessions/` |
| `notes/raw/` | `archive/raw/` |
| The two dated Docling/OpenSearch plan notes under `notes/` | `archive/plans/` |
| `output/transfers/` | `transfers/` |
| `output/other_machine_context_2026-08-21/`, later `legacy/` | `archive/legacy/`; duplicate original text notes are preserved under `archive/raw/` |
| `maintenance/` | `archive/maintenance/` |

Raw evidence and audit inventories retain historical paths. Old transfer code
copies were retired after source reconciliation; links now lead to version
records rather than downloadable archives. The [version ledger](transfers/versions.md)
and [retirement audit](archive/maintenance/transfer-retirement-2026-11-03.md)
explain the policy and retained diagnostic exceptions. New ZIPs are temporary
delivery artifacts, and sending is separate from confirmed deployment.
