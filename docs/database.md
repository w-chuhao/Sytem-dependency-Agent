# Database Overview

This project currently uses two main data stores:

- Neo4j stores the dependency graph that powers system impact and root-cause
  analysis.
- Postgres stores durable AI chat memory, session state, session event history,
  and user preference memory.

The RAG architecture uses Postgres
full-text search and `pgvector` over curated operational summaries and chunks.
That Plan B keeps Postgres authoritative for app-owned source metadata,
ingestion jobs, memory records, lifecycle, and audit, while Loki remains the
raw log store and Prometheus remains the raw metrics store.

Postgres is configured through `POSTGRES_DSN`, for example:

```text
postgresql://htx:your_password@localhost:5432/system
```

## Neo4j

Neo4j is the source of truth for dependency graph data.

It stores:

- `System` nodes identified by stable `systemId` values.
- Node metadata such as `displayName`, `systemType`, `tier`,
  `componentKind`, and `ownerDomain`.
- Directed `AFFECTS` relationships between systems.
- Relationship properties such as `protocol`, `interactionType`, `impact`,
  `propagate`, and `reason`.
- System metadata used by the graph UI, filters, dependency lookup, affected
  system lookup, and root-cause lookup.

`AFFECTS` uses failure-impact direction. A relationship from source to target
means the target may be affected when the source is down, degraded, or changed.

The frontend graph visualization, graph filters, CSV dependency import, and
read-only AI graph tools all depend on this data. AI should use approved
backend graph tools instead of generating or executing database queries itself.

## Postgres

Postgres supports the AI chat and memory layer. It is not the source of truth
for system dependencies; Neo4j remains responsible for that.

The current Postgres memory schema is created by:

```text
backend/migrations/001_agent_memory.sql
backend/migrations/002_long_term_memory.sql
backend/migrations/003_long_term_memory_hnsw_index.sql
backend/migrations/004_long_term_memory_pipeline.sql
backend/migrations/005_shared_long_term_memory_scope.sql
```

SQL-side table inventory:

```text
agent_sessions
session_events
session_state
user_preferences
long_term_memories
long_term_memory_ingestion_jobs
long_term_memory_sources
long_term_memory_chunks
long_term_memory_pipeline_evaluations
```

At a high level:

| Table | Stores |
| --- | --- |
| `agent_sessions` | Durable chat-session ownership, title, status, and lifecycle timestamps. |
| `session_events` | Append-only user, assistant, tool-call, state-update, and error events for a session. |
| `session_state` | Latest quick-access working memory JSON for one session. |
| `user_preferences` | User-confirmed profile preferences keyed by `user_id` and preference key. |
| `long_term_memories` | Authoritative governed long-term operational memories, embeddings, lifecycle, and audit fields. |
| `long_term_memory_ingestion_jobs` | Async pipeline jobs that process accepted long-term memory proposals. |
| `long_term_memory_sources` | Redacted source text and raw proposal payload captured for a memory pipeline job. |
| `long_term_memory_chunks` | Chunked memory text, metadata, and pgvector embeddings for chunk-level recall/evaluation. |
| `long_term_memory_pipeline_evaluations` | Pipeline quality checks, retrieval metrics, and warnings for indexed memories. |

### `agent_sessions`

Stores one durable AI chat session per browser user conversation.

Main purpose:

- Track active or ended chat sessions.
- Associate a session with an anonymous browser `user_id`.
- Store a readable session `title`, usually derived from the first question.
- Track `created_at`, `updated_at`, and optional `ended_at` timestamps.
- Provide the parent record for session events and session state.

Important behavior:

- `status` is currently limited to `active` or `ended`.
- Sessions inactive for more than 12 hours are deleted during memory
  preparation and chat-session listing.
- Deleting a session cascades to its `session_events` and `session_state`.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | `UUID` | Primary key for the chat session. Frontend requests use this as `sessionId` when resuming a conversation. |
| `user_id` | `TEXT` | Anonymous browser user identifier. Used to keep one user's sessions separate from another user's sessions. |
| `title` | `TEXT` | Human-readable chat title. The backend sets it from the first user question if it is empty. |
| `status` | `TEXT` | Session lifecycle state. Currently either `active` or `ended`; active sessions appear in the recent chat list. |
| `created_at` | `TIMESTAMPTZ` | Timestamp when the session row was created. |
| `updated_at` | `TIMESTAMPTZ` | Timestamp of latest session activity. Updated when new events are appended and used for sorting and expiry. |
| `ended_at` | `TIMESTAMPTZ` | Optional timestamp for when a session was ended. Currently reserved for ended-session lifecycle tracking. |

### `session_events`

Stores the append-only event log for a chat session.

Main purpose:

- Persist user messages.
- Persist assistant messages used for frontend chat replay.
- Persist tool-call traces from the graph chat workflow.
- Persist session state update events.
- Persist error events if needed.

Allowed `event_type` values:

- `user_message`
- `assistant_message`
- `tool_call`
- `state_update`
- `error`

Important fields:

- `session_id` links the event to `agent_sessions`.
- `role` identifies `user`, `assistant`, or `system` event authors.
- `content` stores display text or a compact event label.
- `payload` stores structured JSONB details such as assistant responses,
  tool traces, state snapshots, message metadata, and future audit fields.
- `created_at` preserves event ordering.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | `UUID` | Primary key for one event record. Generated when the backend appends an event. |
| `session_id` | `UUID` | Foreign key to `agent_sessions.id`. Identifies which chat session this event belongs to. |
| `event_type` | `TEXT` | Kind of event: `user_message`, `assistant_message`, `tool_call`, `state_update`, or `error`. |
| `role` | `TEXT` | Author category for the event: `user`, `assistant`, or `system`. Tool calls and state updates are usually `system`. |
| `content` | `TEXT` | Display text or compact label. For messages, this is the user question or assistant answer text; for tool calls it can be the tool name. |
| `payload` | `JSONB` | Structured event details. Stores message metadata, full assistant response objects, tool trace objects, state snapshots, and other audit data. |
| `created_at` | `TIMESTAMPTZ` | Timestamp when the event was appended. Used to load recent history and replay visible chat messages in order. |

### `session_state`

Stores the latest quick-access working memory for one chat session.

Main purpose:

- Avoid rebuilding all useful session context from the full event stream on
  every request.
- Store the latest structured state used by graph chat prompts and routing.
- Keep resumable session context for follow-up questions.

The JSONB `state` currently includes fields such as:

- `currentGoal`
- `recentContext`
- `selectedSystems`
- `resolvedSystems`
- `visitedSystemIds`
- `temporaryFilters`
- `taskProgress`
- `sessionPreferences`
- `pendingClarification`
- `lastToolResults`
- `lastResultSet`
- `references`
- `evidence`

Important behavior:

- There is one `session_state` row per `agent_sessions` row.
- `version` increments each time the state is updated.
- `updated_at` records the last state write.
- State is session-scoped and should not override current graph/tool evidence.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `session_id` | `UUID` | Primary key and foreign key to `agent_sessions.id`. There is one current state row per session. |
| `state` | `JSONB` | Latest structured working memory for the chat session, including selected systems, filters, evidence, references, and recent context. |
| `version` | `INTEGER` | Monotonic counter incremented on each state update. Useful for debugging whether state changed between requests. |
| `updated_at` | `TIMESTAMPTZ` | Timestamp when the session state was last written. |

### `user_preferences`

Stores user-confirmed durable profile preferences.

Main purpose:

- Persist preferences that are explicitly safe to reuse for the same user.
- Keep profile-style memory separate from session working memory.
- Attribute each preference to the session that produced it when available.
- Support future preference recall without scanning chat transcripts.

Important behavior:

- The primary key is `(user_id, preference_key)`, so each user has at most one
  current value for a preference key.
- `source_session_id` is nullable and uses `ON DELETE SET NULL` so session
  cleanup does not delete the preference itself.
- This table is for confirmed profile preferences, not operational graph facts,
  incident summaries, or cross-team failure patterns. Those belong in
  `long_term_memories`.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `user_id` | `TEXT` | User identifier that owns the preference. |
| `preference_key` | `TEXT` | Stable preference key. Together with `user_id`, this is the primary key. |
| `preference_value` | `TEXT` | Stored preference value. |
| `source_session_id` | `UUID` | Optional session that produced or confirmed the preference. |
| `confidence` | `NUMERIC(3,2)` | Confidence assigned to the stored preference. Defaults to `1.00`. |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | Preference lifecycle timestamps. |

### `long_term_memories`

Stores governed cross-session investigation memory and failure patterns. This
is the richer long-term memory table used by `recallLongTermMemory` and
`proposeLongTermMemory`.

Main purpose:

- Persist compact investigation summaries, resolution notes, team-wide durable
  operational preferences, and reusable failure patterns.
- Share memories by `scope_id`, currently defaulting to `default-team`.
- Keep `user_id` and `source_session_id` as attribution and audit fields.
- Link memories to stable graph `systemId` values.
- Store evidence references and source session metadata for audit.
- Store backend-generated pgvector embeddings for semantic recall.

Important behavior:

- `status` controls lifecycle and recall visibility. Active, unexpired rows are
  eligible for recall.
- `scope_id` controls team/workspace visibility. Recall uses scope, not
  individual `user_id`.
- `system_ids` lets recall filter memories to systems resolved in the current
  graph-chat turn.
- `embedding_text`, `embedding_provider`, `embedding_model`, and `embedding`
  record the searchable text and vector generated by backend services.
- Semantic recall embeds the current query and orders active memories by
  pgvector cosine distance.

Near-term root-cause learning also uses this table. Store reusable suspected or
confirmed root-cause outcomes as `memory_type = 'failure_pattern'`, with compact
symptoms, signals, dependency paths, probable or confirmed cause, resolution,
confidence, and evidence references in `summary`, `details`, `system_ids`, and
`evidence_references`. Do not store raw logs, raw metric samples, or full chat
transcripts in `long_term_memories`.

In the future, the project may add a dedicated `root_cause_cases` table if
root-cause history needs structured suspected/confirmed status, prediction
evaluation, recurring-cause analytics, or dashboards. Until then,
`long_term_memories.failure_pattern` is the authoritative root-cause learning
record.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | `UUID` | Stable memory ID. |
| `user_id` | `TEXT` | User attribution for who/source created the memory. It is not the recall visibility boundary. |
| `scope_id` | `TEXT` | Team/workspace memory scope. Defaults to `default-team` for shared operational memory. |
| `memory_type` | `TEXT` | One of `durable_preference`, `investigation_summary`, `resolution_note`, or `failure_pattern`. |
| `title` | `TEXT` | Short readable memory title. |
| `summary` | `TEXT` | Compact memory summary used in answers and citations. |
| `details` | `JSONB` | Optional structured metadata such as likely cause, impact, or resolution. |
| `system_ids` | `TEXT[]` | Related graph system IDs. |
| `source_session_id` | `UUID` | Optional chat session where the memory was captured. |
| `source_event_ids` | `UUID[]` | Optional event IDs that contributed to the memory. |
| `evidence_references` | `JSONB` | Structured evidence/tool references used to justify the memory. |
| `confidence` | `NUMERIC(3,2)` | Bounded confidence score. |
| `status` | `TEXT` | Lifecycle state: `active`, `inactive`, `deleted`, `expired`, or `superseded`. |
| `embedding_text` | `TEXT` | Compact text sent to the embedding provider. |
| `embedding_provider` | `TEXT` | Embedding provider name. |
| `embedding_model` | `TEXT` | Embedding model name. |
| `embedding` | `vector(768)` | pgvector embedding for semantic recall. |
| `embedding_updated_at` | `TIMESTAMPTZ` | Timestamp of the last embedding write. |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | Memory lifecycle timestamps. |
| `expires_at` | `TIMESTAMPTZ` | Optional expiry timestamp. |

### `long_term_memory_ingestion_jobs`

Tracks asynchronous ingestion work for accepted long-term memory proposals.

Main purpose:

- Decouple proposal acceptance from heavier processing steps such as
  enrichment, chunking, embedding, indexing, and evaluation.
- Preserve the raw validated proposal and pipeline configuration used for a
  memory write.
- Track retries, stage progress, failures, and completion status.
- Link the final indexed memory back to the job that produced it.

Important behavior:

- `status` tracks job lifecycle: `queued`, `processing`, `completed`,
  `completed_with_warnings`, or `failed`.
- `stage` tracks the current pipeline step: `ingestion`, `processing`,
  `enrichment`, `chunking`, `embedding`, `indexing`, or `evaluation`.
- `scope_id` defaults to `default-team`, matching shared long-term memory
  visibility.
- `proposal` is JSONB so the system can audit what the model proposed and what
  the backend accepted for pipeline processing.
- Pipeline failures do not corrupt chat sessions; they remain inspectable jobs
  that can be retried or debugged.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | `UUID` | Stable job ID returned in memory references while processing is pending. |
| `user_id` | `TEXT` | User attribution for who triggered the proposal. |
| `scope_id` | `TEXT` | Team/workspace scope for the memory being processed. Defaults to `default-team`. |
| `source_session_id` | `UUID` | Optional chat session that produced the proposal. |
| `source_event_ids` | `UUID[]` | Optional event IDs that contributed to the proposal. |
| `memory_id` | `UUID` | Final `long_term_memories.id` after indexing, when available. |
| `status` | `TEXT` | Job lifecycle status. |
| `stage` | `TEXT` | Current pipeline stage. |
| `attempts` / `max_attempts` | `INTEGER` | Retry accounting for failed or claimed jobs. |
| `proposal` | `JSONB` | Validated long-term memory proposal. |
| `config` | `JSONB` | Pipeline configuration snapshot, such as chunking and evaluation settings. |
| `error_message` | `TEXT` | Last failure message, if the job failed. |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | Job lifecycle timestamps. |
| `started_at` / `completed_at` | `TIMESTAMPTZ` | Processing start and completion timestamps. |

### `long_term_memory_sources`

Stores the source material captured for one long-term memory pipeline job.

Main purpose:

- Keep the redacted source text used to build memory chunks.
- Preserve the raw proposal payload for audit and later debugging.
- Link source text back to the session and events that produced it when known.
- Provide the parent source record for generated chunks.

Important behavior:

- `source_text` is compacted and redacted by the backend pipeline before
  storage.
- `source_type` currently identifies chat-originated long-term memory proposals.
- A source row belongs to exactly one ingestion job and cascades when the job is
  deleted.
- `scope_id` lets future inspection and maintenance jobs filter by workspace.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | `UUID` | Stable source ID. |
| `job_id` | `UUID` | Parent `long_term_memory_ingestion_jobs.id`. |
| `user_id` | `TEXT` | User attribution copied from the job. |
| `scope_id` | `TEXT` | Team/workspace scope copied from the job. |
| `source_type` | `TEXT` | Source category, currently chat long-term memory proposal text. |
| `source_text` | `TEXT` | Redacted compact source text used by the pipeline. |
| `raw_payload` | `JSONB` | Raw proposal payload retained for audit. |
| `source_session_id` | `UUID` | Optional source chat session. |
| `source_event_ids` | `UUID[]` | Optional source event IDs. |
| `created_at` | `TIMESTAMPTZ` | Timestamp when the source record was inserted. |

### `long_term_memory_chunks`

Stores chunk-level text and embeddings derived from long-term memory sources.

Main purpose:

- Support chunk-level semantic retrieval with `pgvector`.
- Evaluate whether newly indexed memories can retrieve themselves.
- Keep chunk metadata such as token window, memory type, related systems, and
  source type.
- Provide a future bridge to OpenSearch `memory_chunks` if unified evidence
  search is added later.

Important behavior:

- Chunks are derived from accepted memory proposals, not raw logs, raw metrics,
  or full chat transcripts.
- `memory_id` links chunks to the authoritative `long_term_memories` row and
  uses cascade delete when the memory is deleted.
- `UNIQUE (memory_id, chunk_index)` prevents duplicate chunk positions for one
  memory.
- `embedding` uses `vector(768)` and has an HNSW cosine index for semantic
  chunk recall.
- `scope_id` makes chunk retrieval align with shared team/workspace memory
  visibility rather than individual `user_id` visibility.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | `UUID` | Stable chunk ID. |
| `job_id` | `UUID` | Ingestion job that produced the chunk. |
| `source_id` | `UUID` | Source row used to produce the chunk. |
| `memory_id` | `UUID` | Authoritative long-term memory row represented by the chunk. |
| `user_id` | `TEXT` | User attribution copied from the job/source. |
| `scope_id` | `TEXT` | Team/workspace scope for retrieval. |
| `chunk_index` | `INTEGER` | Zero-based chunk position for the memory. |
| `chunk_text` | `TEXT` | Text embedded and retrieved at chunk granularity. |
| `token_count` | `INTEGER` | Approximate token count used by the pipeline. |
| `metadata` | `JSONB` | Chunk metadata such as memory type, system IDs, and token window. |
| `embedding_provider` | `TEXT` | Provider used to create the chunk embedding. |
| `embedding_model` | `TEXT` | Embedding model used for the chunk. |
| `embedding` | `vector(768)` | pgvector embedding for semantic chunk search. |
| `embedding_updated_at` | `TIMESTAMPTZ` | Timestamp of the last chunk embedding write. |
| `created_at` | `TIMESTAMPTZ` | Timestamp when the chunk was inserted. |

### `long_term_memory_pipeline_evaluations`

Stores quality and retrieval checks for processed memory pipeline jobs.

Main purpose:

- Record whether pipeline evaluation passed, warned, or failed.
- Store metrics such as chunk count, embedded chunk count, self-retrieval hit,
  best similarity, and RAG verifier output.
- Store warnings such as missing evidence, low retrieval similarity, or verifier
  uncertainty.
- Make memory indexing quality auditable without re-running the pipeline.

Important behavior:

- Evaluation rows belong to an ingestion job and cascade when the job is
  deleted.
- `memory_id` links the evaluation to the resulting long-term memory when
  indexing succeeded.
- A warning status does not necessarily mean the memory is unusable; it means
  the pipeline found quality concerns worth surfacing.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | `UUID` | Stable evaluation ID. |
| `job_id` | `UUID` | Parent ingestion job. |
| `memory_id` | `UUID` | Evaluated long-term memory row, when available. |
| `status` | `TEXT` | Evaluation result: `passed`, `warning`, or `failed`. |
| `metrics` | `JSONB` | Structured evaluation metrics. |
| `warnings` | `JSONB` | Structured warnings collected during processing and evaluation. |
| `created_at` | `TIMESTAMPTZ` | Timestamp when evaluation was recorded. |

## Memory Architecture Implications

The current memory architecture separates session continuity from durable
operational learning:

- `agent_sessions`, `session_events`, and `session_state` keep one chat
  conversation resumable and auditable.
- `user_preferences` stores user-scoped profile preferences.
- `long_term_memories` stores governed shared operational memory.
- `long_term_memory_ingestion_jobs`, `long_term_memory_sources`,
  `long_term_memory_chunks`, and `long_term_memory_pipeline_evaluations`
  provide the asynchronous processing and quality layer for long-term memory.

The `scope_id` columns added by `005_shared_long_term_memory_scope.sql` are
important. Long-term operational memory is recalled by team/workspace scope,
not by individual `user_id`. `user_id` remains useful for attribution, audit,
and future authorization, but it is not the current visibility boundary for
failure patterns, investigation summaries, and resolution notes.

This means a Telegram user, a browser user, or another future channel can all
benefit from the same `default-team` operational memories once they are routed
through the backend memory tools. Current graph/tool evidence still takes
precedence over recalled memory; memory is advisory context, not a replacement
for Neo4j dependency truth or live observability evidence.

## Relationship Summary

```text
agent_sessions
  ├── session_events
  ├── session_state
  ├── user_preferences.source_session_id
  ├── long_term_memories.source_session_id
  ├── long_term_memory_ingestion_jobs.source_session_id
  └── long_term_memory_sources.source_session_id

long_term_memories
  ├── long_term_memory_chunks
  ├── long_term_memory_pipeline_evaluations
  └── optional source_session_id -> agent_sessions.id

long_term_memory_ingestion_jobs
  ├── long_term_memory_sources
  ├── long_term_memory_chunks
  └── long_term_memory_pipeline_evaluations
```

## Future Plan B Postgres RAG Role

When OpenSearch is not available, Postgres can support a corporate-grade
fallback for curated RAG data if it is kept disciplined. It should store
summaries, chunks, source metadata, embeddings, and evidence references, not raw
observability firehose data.

Useful future tables:

```text
rag_sources
  source identity, type, title, URI/reference, system IDs, environment,
  lifecycle status, deletion/supersession state, and source metadata

rag_chunks
  chunk text, token count, source window, system IDs, metadata, full-text search
  vector, embedding provider/model/dimensions, pgvector embedding, status

ingestion_jobs
  source type, source URI/reference, stage/status, record and chunk counts,
  indexed count, error count, error summary, timestamps, retry information
```

The Plan B ingestion lifecycle should mirror the RAG pipeline:

```text
Bronze/raw
  original source or source reference, such as a runbook, incident report,
  Loki query window, or Prometheus query window

Silver/extracted
  text, source IDs, timestamps, system IDs, signal type, severity, and
  normalized metadata

Gold/enriched
  compact summaries, chunks, full-text vectors, pgvector embeddings, labels,
  and evidence references stored in Postgres
```

Postgres full-text search should cover exact terms such as system IDs, incident
IDs, error codes, exception names, Kubernetes object names, and configuration
keys. `pgvector` should support semantic retrieval over compact summaries,
runbook chunks, incident summaries, investigation summaries, and
`failure_pattern` memories.

For Loki and Prometheus evidence, Postgres should store compact findings and
references:

```text
service or system ID
signal type
time window
log or metric query reference
short result summary
related dependency path
confidence and source incident/session IDs when available
```

Do not store raw log lines, raw metric samples, full Prometheus time series, or
large trace payloads in Postgres RAG tables. Those remain in the selected
observability backends.

## Future OpenSearch Role

OpenSearch should be treated as a search database for text-heavy operational
evidence, not as the source of truth for dependencies, sessions, app-owned
memory records, or raw metrics.
It can support:

- full-text search over runbooks, incidents, tickets, and investigation notes
- raw log storage and search if the deployment chooses OpenSearch as the log
  platform
- vector or hybrid keyword/vector retrieval for RAG
- filtering by `systemId`, source type, time range, severity, status,
  environment, owner domain, and tags
- aggregations over indexed operational records
- citeable evidence records for the AI assistant and frontend evidence panels
- optional rebuildable search/vector copies of selected Postgres long-term
  memories, only when unified evidence-and-memory search is needed

Recommended future indexes:

```text
runbook_chunks
incident_chunks
ticket_chunks
alert_summaries
log_events
log_summaries
investigation_summaries
memory_chunks
```

`memory_chunks` is not required for the first OpenSearch implementation while
Postgres plus `pgvector` memory recall works well. Add it later only if the
backend needs one OpenSearch-backed retrieval surface across operational
evidence and selected long-term memories.

Recommended indexed fields:

| Field | Meaning |
| --- | --- |
| `source_type` | Runbook, incident, ticket, alert, log summary, or investigation summary |
| `source_id` | Stable ID from the source system |
| `chunk_id` | Stable chunk identifier for citations |
| `title` | Human-readable title |
| `chunk_text` | Text used for full-text and semantic retrieval |
| `system_ids` | Stable graph `systemId` values connected to the record |
| `environment` | Environment such as dev, uat, or prod |
| `severity` / `status` | Operational classification when available |
| `timestamp` / `time_range` | Time metadata for filtering |
| `tags` | Source-specific labels |
| `embedding` | Vector embedding when semantic retrieval is enabled |
| `source_uri` | Link or reference back to the original source |

OpenSearch records should store references back to original sources. If
OpenSearch stores raw logs, those log records are still observability data, not
Postgres memory. Postgres memory should store compact summaries and evidence
references, not duplicate large raw documents, raw logs, or raw metric samples.
Neo4j remains authoritative for dependency relationships; OpenSearch evidence
can support an answer but should not silently override the graph.

## Future Long-Term Memory Split

Long-term memory should use Postgres as the source of truth and OpenSearch only
as a search projection when richer unified retrieval is needed. The near-term
implementation should keep long-term memory recall in Postgres with `pgvector`
and use OpenSearch first for operational evidence.

Postgres should own:

- stable memory IDs
- user or tenant ownership
- memory type, confidence, and source metadata
- source session, incident, or tool-call references
- compact `embedding_text`, `embedding_provider`, `embedding_model`, and
  `pgvector` embeddings generated by backend services
- status such as active, deleted, expired, or superseded
- audit fields for creation, correction, deletion, and reindexing

OpenSearch `memory_chunks` should own:

- searchable memory text
- tags, system IDs, and memory type filters
- optional embedding vectors
- relevance scoring fields
- `sourceId` pointing back to the Postgres memory ID

The duplication is intentional:

```text
Postgres owns whether a memory is valid and visible.
OpenSearch finds memories relevant to a question.
```

When a memory is created or updated, the backend should write Postgres first,
then generate or refresh the memory embedding through the backend embedding
service. The project should not depend on `pgai` or database-side embedding
generation. If OpenSearch is later used for `memory_chunks`, the backend can
index or update that projection after the authoritative Postgres write. If
OpenSearch indexing fails, the memory still exists in Postgres and can be
reindexed later. A future implementation may track `search_index_status`,
`search_indexed_at`, and `search_index_error` on memory rows or ingestion jobs.

## Useful Inspection Queries

List Postgres tables:

```sql
SELECT table_schema, table_name
FROM information_schema.tables
WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY table_schema, table_name;
```

Preview active sessions:

```sql
SELECT id, user_id, title, status, created_at, updated_at, ended_at
FROM agent_sessions
ORDER BY updated_at DESC
LIMIT 50;
```

Preview session events:

```sql
SELECT session_id, event_type, role, content, payload, created_at
FROM session_events
ORDER BY created_at DESC
LIMIT 100;
```

Preview memory proposal validation results:

```sql
SELECT created_at,
       payload->'response'->'longTermMemoryProposals' AS proposals,
       payload->'response'->'memoryWriteResults' AS write_results,
       payload->'response'->'memoryReferences' AS memory_refs,
       payload->'response'->'toolTrace' AS tool_trace
FROM session_events
WHERE event_type = 'assistant_message'
ORDER BY created_at DESC
LIMIT 10;
```

Preview session state:

```sql
SELECT session_id, version, state, updated_at
FROM session_state
ORDER BY updated_at DESC
LIMIT 50;
```

Preview user preferences:

```sql
SELECT user_id, preference_key, preference_value, confidence, updated_at
FROM user_preferences
ORDER BY user_id, preference_key;
```

Preview active long-term memories:

```sql
SELECT id, scope_id, user_id, memory_type, title, summary, system_ids, confidence, updated_at
FROM long_term_memories
WHERE status = 'active'
  AND (expires_at IS NULL OR expires_at > now())
ORDER BY updated_at DESC
LIMIT 50;
```

Preview long-term memory pipeline jobs:

```sql
SELECT id, scope_id, user_id, status, stage, attempts, memory_id, error_message, updated_at
FROM long_term_memory_ingestion_jobs
ORDER BY updated_at DESC
LIMIT 50;
```

Preview indexed long-term memory chunks:

```sql
SELECT id, scope_id, memory_id, chunk_index, token_count, metadata, created_at
FROM long_term_memory_chunks
ORDER BY created_at DESC
LIMIT 50;
```

Preview long-term memory pipeline evaluations:

```sql
SELECT job_id, memory_id, status, metrics, warnings, created_at
FROM long_term_memory_pipeline_evaluations
ORDER BY created_at DESC
LIMIT 50;
```
