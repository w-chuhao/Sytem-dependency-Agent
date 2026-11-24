# Current Memory

## Current Memory Implementation

Current memory is implemented with Postgres-backed session and shared
long-term memory services. It is still not the full RAG/OpenSearch roadmap
architecture.

Implemented pieces:

```text
backend/app/services/memory/short_term/session_memory.py
backend/app/services/memory/long_term/service.py
backend/app/services/memory/long_term/online_evaluation/
backend/app/services/memory/ingestion/pipeline.py
backend/app/services/memory/ingestion/rag_evidence_verifier.py
backend/app/repositories/postgres_session_repository.py
backend/app/repositories/long_term_memory_repository.py
backend/app/services/memory/coordinator.py
backend/app/services/memory/short_term/write_guard.py
backend/app/services/memory/short_term/short_term_memory.py
```

Current short-term/session memory includes:

- `agent_sessions` for active chat sessions.
- `session_events` for user messages, assistant messages, tool calls, and state
  updates.
- `session_state` for quick-access state such as current goal, selected systems,
  resolved systems, visited system IDs, filters, task progress, last tool
  results, evidence, and references.
- Frontend replay through `GET /api/ai/chat-sessions/{session_id}/history`.

The shared [context assembler](current-graph-chat.md#bounded-context-assembly)
selects bounded prompt views of existing history, session hints and recalled
memory. It does not rewrite stored records or add automatic memory retrieval.
History/session hints never become current graph evidence; recalled memories
retain their historical/advisory status and supplied provenance.

Each chat request collects content-free context diagnostics across investigation
and fallback calls. For durable sessions, the assistant event stores
`payload.contextDiagnostics` beside `payload.response`, without a schema change.
The metadata includes stage/call sequence, policy version, byte limit/final size,
per-section candidate/included counts, source IDs and shortening/omission reasons.
It contains no prompt, question, passage, answer or tool-argument text. Structured
backend logs emit the same metadata. Requests without sessions use logs only.
Diagnostics are excluded from display responses, session working state, and
replayed history, and are not exposed through a new endpoint or frontend UI.

## Reviewed reusable learning

Uploaded documents belong in the knowledge base. Ingestion offers **Generate AI
overview** as an explicit, temporary preview. It never saves the overview to
source metadata, sessions, memory rows, embedding jobs or indexes. Source/file
selection changes and leaving the screen clear it. Company multi-source selection
is preserved. The legacy `/api/evidence/sources/{id}/memory-draft` POST remains
read-only with compatible response keys. The `/promote` POST returns HTTP 410;
service-level promotion is also disabled.

New long-term memory adds reusable learning, rather than summarizing documents:

| Candidate kind | Existing memory type | Required support |
| --- | --- | --- |
| `cross_case_learning` | `investigation_summary` | At least two distinct incidents and useful added insight beyond summaries |
| `recurring_pattern` | `failure_pattern` | At least three distinct incidents; scoped conditional hypothesis, never proven current cause |
| `undocumented_outcome` | `resolution_note` | Exact current user statement reporting a concrete action/outcome not yet documented, with server-bound event/session attribution |

`details.admission` records the kind, added-value rationale, conditions,
uncertainties, incident keys/dates and verbatim quotes with original source/chunk
IDs. Several documents may describe one incident; repeated chats are not new
cases. Code validates counts, scoped active sources, quotes and duplicate
fingerprints. The model interprets meaning; the human reviewer confirms incident
independence, novelty and usefulness. No new durable preferences or plain report
summaries are admitted. Suggest candidates using evidence already available in an
investigation; do not run background scans or searches just to manufacture them.

Passing/warning pipeline evaluations leave candidates `pending_review`, never
automatically `active`. Review shows cases, quotations/citations, dates,
conditions, uncertainties or the attributed user statement. Approval requires
explicit source and added-value confirmations plus distinct-incident or outcome
confirmation. Active sources and checksums are rechecked; stale/missing support
blocks approval. Only approval writes the trusted `reviewed-learning-v1` review
marker, reviewer attribution/time and confirmations, with optimistic concurrency.
A reviewer can link an undocumented outcome to a later active knowledge-base
source and supersede it. Browser identity is attribution, not authentication.

Legacy rows remain stored but are excluded from normal recall/indexing until
re-curated. They remain in review for rejection or submission of a new supported
candidate; there is no bulk activation or automatic conversion. Existing JSONB
details, references, evidence links and statuses are reused. No migration,
incident registry or semantic novelty judge is introduced. Reviewer roles and
trusted team identity remain future-team work; see the handover security roadmap.

## Retrieval and original support

Document search is independent of memory. Shared search attempts documents every
time, preserves document slots and includes at most two approved memories per
query; direct recall is capped at two too. Failed and empty retrieval are
distinct. Memory-channel failure preserves successful document results. Direct
recall, SQL/vector fallback, OpenSearch candidate checks, active projection and
stale-index reconciliation require current-policy approval and active, unexpired
Postgres records. A stale index entry cannot bypass those checks.

`getMemorySourceEvidence` accepts up to two memory IDs actually recalled in the
current run. The backend resolves stored originals, checks scope, active
status/checksum and quotations, and returns bounded cited passages and per-memory
source outcomes. It does not run RAG search or loosen `getEvidenceContext`'s
current-run document-ID restriction. Use it only when needed original details or
actions are missing; reuse already retrieved originals. It allows two calls and
six unique passage anchors per run within the existing overall tool budget,
with request-local cache reuse and no additional model call.

Writer/verifier receive source outcomes, the writer manifest and omissions
through bounded context assembly. Unavailable originals permit attributed
summary-level history only, never unsupported procedural instructions. The
writer discloses material gaps; the verifier must not approve excluded support.

```http
GET  /api/ai/memory-jobs/{job_id}?userId=...
GET  /api/ai/memories/pending-review?userId=...&memoryType=...&limit=30
GET  /api/ai/memories/{memory_id}?userId=...
POST /api/ai/memories/{memory_id}/approve
POST /api/ai/memories/{memory_id}/reject
POST /api/ai/memories/{memory_id}/supersede
```

Approval sends `confirmations`: `sourcesConfirmed`, `noveltyConfirmed` and
`distinctIncidentsConfirmed` or `outcomeConfirmed`, all true. Supersession sends
`documentedSourceId`. `userId` is attribution, never proof of permission.

After a reviewed rollout, the existing projection reconciliation command is
`python -m app.services.memory.long_term.opensearch_backfill --apply`, run from
the backend container. It changes the rebuildable memory index only, not
Postgres validity or source documents. Recall already blocks legacy records
without waiting for index reconciliation. It has not been run on company data.

## Memory Precedence

Use this precedence when memory and current evidence interact:

1. Current explicit user instruction.
2. Current graph, observability, and backend tool results.
3. Current session state and recent chat history.
4. Recalled shared long-term memory.
5. General model knowledge.

Memory must not silently override current graph/tool evidence. If memory
influences an answer, return structured memory references where possible.

Historical claims must be explicitly historical. Learning is advisory; original
passages support detailed incident causes, resolutions and procedures. User
outcomes remain attributed reports. Neither history nor memory establishes a
current outage, cause, impact or topology.
