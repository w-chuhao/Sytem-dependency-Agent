# November 4: V5 company transfer R33

The user requested the implemented V5 changes as a ZIP and README for manual
transfer to the company machine, invoking the company-code-context skill.

Reviewed the November 3 company snapshot, the maintained ledger and frozen
evidence-family R1/R2–R32 history, AI-agent R1–R6, chat-continuity R1–R3,
provider/environment constraints and current manual-copy/rebuild runbook.
Old exact production ZIPs were already retired; their absence was not treated
as missing source. R33 is the next evidence revision, not a new family.

Merged only the local V5 delta into the company baseline. Retained the company's
surrounding-prose JSON decoder, agent diagnostics, R6 tool/verifier behavior and
R3 semantic session-context prompts. The new follow-up helper augments retrieval
queries; it does not replace the upstream model's context selection or routing.
No model client, settings, embeddings, schema, dependencies or ingestion code
changed. The environment and provider guides were reviewed and require no new
configuration instructions.

Synchronized seven production files, the new regression suite, focused V5 docs,
snapshot README and architecture router. Updated maintained source/RAG references,
the handbook investigation chapter and the single revision ledger. The exact
production paths and prerequisites are owned by the
[R33 ledger entry](../../transfers/versions.md#company_evidence_v5_conversational_r33_2026-11-04).

Company-focused verification passed **156 tests**: conversational retrieval,
AI pipeline, shared knowledge, graph-chat memory coordinator, graph chat,
semantic context selection and V4 retrieval. Seven production Python files
parsed successfully; the deployable-source provider scan found no forbidden
client/settings/dependency names. No live model, database or runtime checks ran.

Prepared `company_evidence_v5_conversational_r33_2026-11-04.zip` and its loose
directory. Eight members: seven production files and README. ZIP CRC, exact
inventory, no JSON/test members and source/staging/member byte equality passed.
Size/hash are recorded in the ledger, not shipped as checksum artifacts.

The README specifies evidence R32's merged prerequisites and chat-continuity
R1/R3; the overlay is not cumulative. Unzip locally outside checkouts, copy/paste
individual files into remote NGINe Coder, compare/merge live edits, then build
the backend image and recreate backend plus both workers individually. No
frontend build, document refresh or index repair is needed for this update.

Status: prepared for requested handoff; sending is not confirmed. Live checkout,
private settings, TLS, containers, durable volumes and records were not changed.
The user's earlier tentative R32 delivery report is unchanged. Deployment,
live-model quality and acceptance remain pending.

## Later prompt amendment: historical context and recovery suggestions

The user requested matching edits to `REASONING_MODEL_PROMPT` in the local and
company `backend/app/services/ai_agent/constants.py`. Next-step questions now
explicitly require troubleshooting/recovery suggestions grounded in relevant
retrieved incidents. Outage-impact questions include what happened previously
and conclude with suggestions in the last paragraph of `answer`, rather than
leaving them only in `aiExplanation` or follow-up question buttons. Preserve
graph authority and conditional wording; disclose missing history and do not
invent previous incidents or successful fixes. Additional explanation must not
repeat the requested suggestions.

The existing pipeline suites passed: 12 local and 12 company tests. No new
model call, retrieval change, configuration change or live validation occurred.
The user asked for constants edits, not a replacement transfer. R33's staged
files and ZIP remain unchanged; the amended company constants are now newer
than that package. The next code-transfer number remains R34.
