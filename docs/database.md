# Database Overview

This project currently uses two main data stores:

- Neo4j stores the dependency graph that powers system impact and root-cause
  analysis.
- Postgres stores durable AI chat memory, session state, session event history,
  and user preference memory.

Future architecture may add OpenSearch as a separate search and analytics
backend for operational evidence such as runbooks, incidents, tickets, alerts,
raw logs when OpenSearch is the chosen log store, log summaries, long-term
memory search projections, and investigation artifacts. Long-term memory
search projections are optional later work; the current memory retrieval path
uses Postgres with `pgvector`. OpenSearch is not currently part of the active
database setup documented here.

If OpenSearch is unavailable, the fallback RAG architecture uses Postgres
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
```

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
- Sessions inactive beyond the configured retention window can be deleted.
- Deleting a session cascades to its `session_events` and `session_state`.
- `user_preferences.source_session_id` is set to `NULL` if the source session
  is deleted.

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

Stores long-term user preference memory keyed by anonymous browser `user_id`.

Main purpose:

- Remember user-confirmed preferences across chat sessions.
- Let graph chat recall preferences through the controlled
  `recallUserPreferences` tool.
- Let graph chat save confirmed preferences through the controlled
  `saveUserPreference` tool.

Important fields:

- `user_id` identifies the browser user.
- `preference_key` is the normalized preference name.
- `preference_value` stores the preference text.
- `source_session_id` optionally points to the chat session where the
  preference came from.
- `confidence` stores a bounded confidence score from `0.00` to `1.00`.
- `created_at` and `updated_at` track lifecycle timestamps.

Important behavior:

- The primary key is `(user_id, preference_key)`.
- Saving the same key for the same user updates the existing value.
- Preferences are advisory context only. Current user instructions and current
  graph/tool results take precedence.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `user_id` | `TEXT` | Anonymous browser user identifier. Preferences are scoped to this user. |
| `preference_key` | `TEXT` | Normalized preference name, such as an answer style or display preference. Combined with `user_id` as the primary key. |
| `preference_value` | `TEXT` | Saved preference value. The backend only stores values after validation through the preference service/tool path. |
| `source_session_id` | `UUID` | Optional foreign key to the chat session where the preference was captured. Set to `NULL` if that session is deleted. |
| `confidence` | `NUMERIC(3,2)` | Confidence score from `0.00` to `1.00`, bounded by the service before saving. |
| `created_at` | `TIMESTAMPTZ` | Timestamp when the preference was first created. |
| `updated_at` | `TIMESTAMPTZ` | Timestamp when the preference was last changed. Updated on upsert. |

### `long_term_memories`

Stores governed cross-session investigation memory and failure patterns. This
is the richer long-term memory table used by `recallLongTermMemory` and
`proposeLongTermMemory`.

Main purpose:

- Persist compact investigation summaries, resolution notes, durable
  preferences, and reusable failure patterns.
- Link memories to anonymous browser `user_id` values and stable graph
  `systemId` values.
- Store evidence references and source session metadata for audit.
- Store backend-generated pgvector embeddings for semantic recall.

Important behavior:

- `status` controls lifecycle and recall visibility. Active, unexpired rows are
  eligible for recall.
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
| `user_id` | `TEXT` | Anonymous browser user identifier. |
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

## Relationship Summary

```text
agent_sessions
  ├── session_events
  └── session_state

user_preferences
  └── optional source_session_id -> agent_sessions.id

long_term_memories
  └── optional source_session_id -> agent_sessions.id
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
SELECT id, user_id, memory_type, title, summary, system_ids, confidence, updated_at
FROM long_term_memories
WHERE status = 'active'
  AND (expires_at IS NULL OR expires_at > now())
ORDER BY updated_at DESC
LIMIT 50;
```
