# Postgres Session Memory

Postgres supports the AI chat and memory layer. It is not the source of truth
for system dependencies; Neo4j remains responsible for that.

For a fresh database, create the current Postgres memory schema with:

```text
backend/migrations/company_backend_memory_schema_2560.sql
backend/migrations/company_frontend_evidence_schema_2560.sql
```

Apply them in that order. The first file creates session and long-term-memory
tables; the second adds the evidence and ingestion schema used by the full app.

To keep the schema but clear all memory data, run
`backend/migrations/clear_postgres_tables.sql`.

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
