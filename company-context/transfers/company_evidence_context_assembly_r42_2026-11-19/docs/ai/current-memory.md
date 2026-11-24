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

Current long-term memory includes:

- `long_term_memories` for governed cross-session memories such as
  investigation summaries, resolution notes, and failure patterns.
- `scope_id` on long-term memory rows, ingestion jobs, sources, and chunks.
  The default `default-team` scope makes operational memory visible to every
  user in the team/workspace.
- `user_id` and `session_id` remain attribution, audit, session-continuity, and
  future-auth fields. They are not the recall visibility boundary for
  long-term operational memory.
- `proposeLongTermMemory` for advisory long-term memory proposals that must
  pass backend validation before persistence.
- `recallLongTermMemory` for retrieving active, unexpired long-term memories by
  scope, query, memory type, and related `systemId` values.
- Backend-generated AI embeddings stored in Postgres `pgvector` for
  semantic long-term memory recall.
- Online recall evaluation that filters weak candidates, verifies the top
  candidates with `expected`, `acceptable`, `irrelevant`, and `unknown`
  judgments. `expected` and `acceptable` results remain verified context;
  an explicit `irrelevant` judgment is blocked; and an `unknown` or omitted
  judgment remains available as `unverified` advisory context rather than
  being silently discarded.
- Recall responses preserve structured historical details, source timestamps,
  and evidence references so the final-answer verifier can assess an incident
  date, cause, resolution, or observed signal against the retrieved memory.
- Pending-review memory lifecycle endpoints for listing, inspecting,
  approving, and rejecting proposed long-term memories before they are trusted
  as reusable context.
- `IngestionPipelineService` jobs for accepted memory proposals, including
  source capture, chunking, embedding, indexing, and evaluation status.
- Automatic best-effort long-term memory recall after a system is resolved for
  outage, incident, troubleshooting, dependency-impact, or system-status
  prompts.

Memory is advisory context. Neo4j graph data and current tool results remain the
source of truth for dependency questions.

Current review and pipeline endpoints:

```http
GET  /api/ai/memory-jobs/{job_id}?userId=...
GET  /api/ai/memories/pending-review?userId=...&memoryType=...&limit=30
GET  /api/ai/memories/{memory_id}?userId=...
POST /api/ai/memories/{memory_id}/approve
POST /api/ai/memories/{memory_id}/reject
```

Near-term root-cause learning should use the existing long-term memory path.
When an investigation produces a reusable suspected or confirmed cause, store a
compact `failure_pattern` memory with related `systemIds`, symptoms, signals,
dependency paths, resolution notes when known, and evidence references. Do not
store raw logs, raw metric samples, or full chat transcripts in the memory row.
Those should remain in their source systems or searchable evidence indexes.


## Memory Precedence

Use this precedence when memory and current evidence interact:

1. Current explicit user instruction.
2. Current graph, observability, and backend tool results.
3. Current session state and recent chat history.
4. Recalled shared long-term memory.
5. General model knowledge.

Memory must not silently override current graph/tool evidence. If memory
influences an answer, return structured memory references where possible.

Historical incident claims are a narrow exception to the current-graph-truth
rule: a claim may be retained when the recalled memory directly supports it
through its title, summary, structured details, source timestamp, or evidence
references. The answer must make the historical scope explicit. Recalled memory
must not establish a current outage, current cause, current impact, or current
dependency topology.
