# Useful Inspection Queries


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
