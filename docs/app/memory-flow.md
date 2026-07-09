# Memory Flow


Memory service files:

```text
backend/app/services/graph_chat/memory/coordinator.py
backend/app/services/graph_chat/memory/short_term_memory.py
backend/app/services/graph_chat/memory/write_guard.py
backend/app/services/graph_chat/memory/session_memory.py
backend/app/services/graph_chat/memory/long_term_memory.py
backend/app/services/graph_chat/memory/ingestion_pipeline.py
backend/app/services/graph_chat/memory/rag_evidence_verifier.py
backend/app/repositories/postgres_session_repository.py
backend/app/repositories/long_term_memory_repository.py
backend/app/repositories/ingestion_pipeline_repository.py
```

Postgres tables:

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

Current memory behavior:

- `prepare()` creates or resumes a chat session, loads state, recent history,
  and user preferences.
- The agent sees current session state and recalled profile preferences.
- `finalize()` appends user/assistant/tool/state events and updates the latest
  session state.
- Session memory is advisory and must not override current graph/tool evidence.
- Long-term memory proposals are validated by backend guards, can be routed
  through the asynchronous memory pipeline, and become trusted recall context
  only after approval/lifecycle checks.
- Memory review endpoints expose pending memories to the frontend for explicit
  approve/reject decisions.

See `docs/database.md` for table-level details.
