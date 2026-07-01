# AI Agent Architecture

This document is the detailed AI, tool-use, and memory reference for the
system dependency platform. Use it when changing graph chat, LangGraph workflow
behavior, tool safety, structured evidence, verifier behavior, or memory.

For the current end-to-end request flow, see `structure.md`. For RAG and
OpenSearch evidence architecture, see `docs/rag-architecture.md`. If
OpenSearch is unavailable, use `docs/rag-plan-b-without-opensearch.md` for the
Postgres/pgvector, Loki, and Prometheus fallback design. For durable repo
rules, see `AGENTS.md`.

## Current AI Graph Chat

The current graph chat is a bounded investigation workflow backed by Gemini,
LangGraph, LangChain `StructuredTool` wrappers, Neo4j graph services, Postgres
session/preference memory, answer verification, and frontend-ready structured
references.

Current implementation:

```text
backend/app/services/graph_chat/chat_service.py
-> backend/app/services/ai_agent/graph_chat_workflow.py
-> backend/app/services/ai_agent/tool_providers.py
-> backend/app/services/ai_agent/user_preference_tool_provider.py
-> backend/app/services/ai_agent/session_memory_tool_provider.py
```

The compiled LangGraph workflow uses these ReAct-style nodes:

```text
prepare_request
-> agent
-> tools
-> agent
-> normalize_evidence
-> finalize
```

Unsafe or unsupported states route to:

```text
unsupported
```

The browser and model do not run database queries directly. The frontend calls
FastAPI, the model chooses from approved tools, and backend services own query
construction and execution.

Text-to-SQL is not part of the agent architecture. The model must not generate
SQL for execution; structured-data questions should be implemented through
approved typed tools backed by repository-owned parameterized queries. The AI
retrieval roadmap is text-focused and does not include geospatial search,
image/audio embeddings, or schema/database-per-tenant storage. The same rule
applies to text-to-Cypher, OpenSearch DSL, PromQL, and log-query generation in
the normal user workflow: the model may choose approved tools and fill
validated parameters, but backend services own query construction.

LangGraph is the primary orchestration layer because graph chat and future
incident-investigation flows need explicit routing, state, tool guards,
evidence normalization, verification, and persistence. PydanticAI may be
evaluated for narrow helper nodes such as structured answer synthesis or schema
validation, but it should not replace LangGraph unless a future implementation
proves it improves safety, observability, and testability.

## Current Tool Providers

`DependencyGraphToolProvider` exposes read-only dependency graph tools backed by
`GraphService` and Neo4j repositories:

```text
resolveSystemReference
getSystemById
listSystems
countSystems
listSystemTypes
listProtocols
getEdgesByProtocol
getSystemsByType
groupSystemsByType
getDownstreamGraph
listAffectedSystems
listRootCauses
getFullGraph
```

These tools use the current tier-aware Neo4j graph schema. `System` nodes may
include `displayName`, `systemType`, `tier`, `componentKind`, `ownerDomain`,
and `ownerDomain`. Directed `AFFECTS` relationships may include `protocol`,
`interactionType`, `impact`, `propagate`, and `reason`; the relationship
direction is failure-impact direction.

`UserPreferenceToolProvider` exposes controlled profile-memory tools:

```text
recallUserPreferences
saveUserPreference
```

`saveUserPreference` is a write tool only for user-confirmed preferences tied
to the current `userId`. Graph chat itself remains read-only for Neo4j graph
data.

`SessionMemoryToolProvider` exposes an advisory same-session memory proposal
tool:

```text
proposeSessionMemoryUpdate
```

This tool does not persist by itself. It appends a proposal to the current
agent context. `GraphChatMemoryCoordinator` and `MemoryWriteGuard` validate
proposals before merging them into `session_state`.

## Tool Safety And Audit Shape

Tool-use safety is deterministic and Python-side before execution.

- Reject unknown tools, missing metadata, non-read-only graph tools, malformed
  arguments, blank `systemId` values, and unsupported domains.
- Normalize tool failures into stable statuses such as `invalid_tool_name`,
  `invalid_tool_args`, `missing_required_resolution`, `tool_runtime_error`, and
  `unsupported_domain`.
- Keep `toolTrace` structured with tool name, args summary, status, error type,
  duration, result summary, and selection reason.
- Keep evidence and references structured for frontend display and future
  persistence.
- Keep model-generated database queries out of the execution path.

Prefer generic typed tools that cover families of safe queries instead of a
large number of single-purpose tools or free-form generated queries. Examples:

- `queryDependencyImpact(startSystemId, direction, maxDepth, filters, returnOptions)`
- `searchOperationalEvidence(query, sources, filters, limit)`
- `aggregateOperationalEvents(metric, groupBy, filters, timeRange)`

The model fills the structured arguments. Backend services validate the shape,
enforce limits, and translate the request into Cypher, SQL, OpenSearch DSL,
PromQL, or log-store queries.

When SQL audit persistence expands, store agent runs, tool calls, tool errors,
evidence references, verifier outcomes, and memory references in tables linked
to chat sessions and stable system IDs where available.

## Current Memory Implementation

Current memory is implemented with Postgres-backed session, user preference,
and long-term memory services. It is still not the full RAG/OpenSearch roadmap
architecture.

Implemented pieces:

```text
backend/app/services/memory/session_memory.py
backend/app/services/memory/long_term_memory.py
backend/app/services/memory/long_term_memory_pipeline.py
backend/app/services/memory/rag_evidence_verifier.py
backend/app/repositories/postgres_session_repository.py
backend/app/repositories/user_preference_repository.py
backend/app/repositories/long_term_memory_repository.py
backend/app/services/graph_chat/memory_coordinator.py
backend/app/services/graph_chat/memory_write_guard.py
backend/app/services/graph_chat/short_term_memory.py
```

Current short-term/session memory includes:

- `agent_sessions` for active chat sessions.
- `session_events` for user messages, assistant messages, tool calls, and state
  updates.
- `session_state` for quick-access state such as current goal, selected systems,
  resolved systems, visited system IDs, filters, task progress, last tool
  results, evidence, and references.
- Frontend replay through `GET /api/ai/chat-sessions/{session_id}/history`.

Current long-term/profile memory includes:

- `user_preferences` keyed by anonymous browser `userId`.
- `recallUserPreferences` for retrieving saved preferences.
- `saveUserPreference` for user-confirmed preference writes.
- `memoryReferences` in graph-chat responses when preferences influence the
  answer.
- `long_term_memories` for governed cross-session memories such as
  investigation summaries, resolution notes, and failure patterns.
- `proposeLongTermMemory` for advisory long-term memory proposals that must
  pass backend validation before persistence.
- `recallLongTermMemory` for retrieving active, unexpired long-term memories by
  user, query, memory type, and related `systemId` values.
- Backend-generated Gemini embeddings stored in Postgres `pgvector` for
  semantic long-term memory recall.
- Automatic best-effort long-term memory recall after a system is resolved for
  outage, incident, troubleshooting, dependency-impact, or system-status
  prompts.

Memory is advisory context. Neo4j graph data and current tool results remain the
source of truth for dependency questions.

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
4. Recalled user preferences and other long-term memory.
5. General model knowledge.

Memory must not silently override current graph/tool evidence. If memory
influences an answer, return structured memory references where possible.

## Roadmap Memory Direction

Future memory should make investigations resumable and useful across sessions
without weakening graph safety.

Roadmap items:

- Expand richer completed-investigation summaries and lifecycle management.
- Continue storing root-cause learnings as `failure_pattern` memories in the
  near term. In the future, the project may add a dedicated
  `root_cause_cases` table if structured case tracking, confirmed-vs-suspected
  status, prediction evaluation, or root-cause analytics become important.
- Continue hardening long-term memory records with type, source metadata,
  confidence, timestamps, stable system links, correction, deletion, and
  supersession flows.
- Continue using Postgres plus `pgvector` for semantic memory retrieval.
  Embedding generation is owned by backend services that call the chosen
  embedding model provider and write vectors to Postgres; `pgai` is not part of
  the project direction.
- Add OpenSearch as the large-scale operational evidence search backend when
  the product starts ingesting runbooks, incidents, tickets, logs, alert
  records, and investigation documents that need hybrid keyword/vector search
  and filtering.
- If OpenSearch is not available, use the Plan B retrieval path: store compact
  runbook, incident, investigation, Loki finding, and Prometheus finding
  summaries in Postgres; index them with Postgres full-text search and
  `pgvector`; keep raw logs in Loki and raw metrics in Prometheus.
- Keep the existing Postgres plus `pgvector` long-term memory retrieval path as
  the near-term memory implementation. OpenSearch should be added first for
  operational evidence such as runbooks, incident notes, reports, alerts, logs,
  and log summaries.
- If unified search across operational evidence and long-term memory becomes
  useful later, index selected long-term memories as a rebuildable
  `memory_chunks` search projection keyed back to Postgres memory IDs. Do not
  make OpenSearch the authoritative memory store.
- Add a memory retrieval node to the LangGraph workflow before answer generation
  or deeper investigation.
- Return memory citations for prior sessions, incidents, runbooks, documents,
  or solved tasks when used.

RAG is the retrieval pattern, not the memory source of truth. Raw session events,
tool traces, durable memory records, and OpenSearch evidence records should
remain auditable and citeable.

Use Postgres and `pgvector` for durable memory summaries, user-scoped memory,
investigation summaries, and metadata-rich records that belong to the app.
The backend should generate and update memory embeddings through an explicit
embedding service rather than a database-side `pgai` vectorizer.
Use OpenSearch for high-volume or text-heavy operational evidence such as
runbook chunks, incident documents, tickets, log events or log summaries, and
searchable investigation artifacts. OpenSearch may also hold a derived
search/vector copy of selected long-term memory records later, but that
projection should not be part of the first OpenSearch slice while the current
Postgres/pgvector memory retrieval works well. Neo4j remains the source of
truth for dependency relationships.

The durable memory split should be:

```text
Postgres owns memory:
  identity, user/tenant scope, confidence, source session/tool run, status,
  expiry, deletion, supersession, and audit metadata

OpenSearch finds memory:
  searchable text, tags, system IDs, optional embedding, score, and sourceId
  pointing back to the Postgres memory record
```

This gives the AI strong retrieval without weakening governance. If a user
corrects, deletes, or supersedes a memory, update Postgres first and then
delete or reindex the OpenSearch projection. If OpenSearch is unavailable, the
memory still exists and can be reindexed later.

Vectorize compact long-term summaries and failure patterns, not short-term
session state, raw logs, or raw metric samples. The backend embedding service
should build the compact embedding text, call the configured embedding model,
store the resulting vector in `pgvector`, and record the provider/model used.
This keeps embedding behavior testable and replaceable without requiring
database-side AI extensions such as `pgai`.

## Roadmap Agent Architecture

Use one LangGraph workflow with multiple typed backend tools as the default AI
architecture. Treat Neo4j, logs, metrics, incidents, runbooks, and memory as
data sources behind services and tools, not as autonomous agents per database.

Future investigation workflows may add:

- log tools
- metric tools
- Kubernetes event tools
- incident tools
- runbook retrieval tools
- Postgres/pgvector RAG tools for Plan B operational evidence search
- OpenSearch hybrid search tools
- richer memory retrieval tools
- channel delivery tools for approved alert or suggestion notifications

Keep the same safety model: route intent, plan evidence gathering, call typed
tools, normalize evidence, verify claims, and return frontend-ready references.
Separate LangGraph workflows should be added only when a capability becomes
genuinely distinct, such as full incident investigation or Kubernetes health
analysis.

Channel tools should be used sparingly and behind explicit backend policy.
Telegram should be the first external channel MVP for alerts, suggestions, and
queries. A later Microsoft Teams bot is feasible as a separate adapter, but the
agent workflow should still use the same typed backend tools and audit trail.
The model should not send arbitrary outbound messages directly; backend code
should decide which alert or suggestion is allowed, who can receive it, and what
evidence references are included.

## Bounded Parallel Evidence Gathering

Future incident and observability workflows should use bounded parallelism for
independent evidence lookups. After the workflow resolves the relevant systems
and narrows the scope, it can query independent sources concurrently:

```text
resolve systems and graph scope
-> plan evidence needs
-> in parallel, with limits:
   - graph context
   - metrics
   - logs
   - incidents
   - runbooks
   - long-term memory
-> normalize evidence
-> verify
-> finalize
```

Parallelism should be dependency-aware. Resolve system IDs and use the graph to
narrow the candidate blast radius before launching high-fanout log, metric,
Postgres RAG, or OpenSearch queries.

Use semaphores or equivalent concurrency gates at multiple levels:

- global investigation limit
- per-session limit
- per-incident limit
- per-backend limits for OpenSearch, metrics, logs, databases, and model calls

Tool failures should be normalized as partial evidence instead of failing the
entire investigation whenever possible. For example, an answer can use Neo4j
and Prometheus evidence while reporting that OpenSearch log or evidence search
timed out.

## Retrieval And Evaluation Roadmap

RAG-backed retrieval should be introduced through ingestion and evaluation, not
only through a search API. A useful future ingestion lifecycle is:

```text
Bronze/raw source
-> Silver extracted text and metadata
-> Gold enriched chunks, embeddings, summaries, and evidence references
-> Postgres/pgvector retrieval tables or OpenSearch indexes
```

For this project, source types may include runbooks, incident reports, tickets,
alert summaries, log summaries, Prometheus metric summaries, deployment notes,
and prior investigation summaries. Each record should carry stable `systemId`
values where possible so retrieval results can be connected back to Neo4j graph
paths and frontend graph highlights.

Chunking strategy should be measured. Short chunks tend to improve precision by
reducing unrelated text around an answer, while long chunks tend to improve
coverage by keeping answer spans together. Future evaluation jobs should compare
chunking strategies with at least:

- coverage: whether a known answer appears fully inside at least one retrieved
  or indexed chunk
- precision/noise: how much non-answer text surrounds the answer in the chunk

Evaluation results should guide default chunk size, overlap, source-specific
pipelines, and whether a retrieval answer should fetch the full source document
or a wider source window after finding a relevant chunk.
