# Memory Flow


Memory service files:

```text
backend/app/services/graph_chat/memory_coordinator.py
backend/app/services/graph_chat/short_term_memory.py
backend/app/services/graph_chat/memory_write_guard.py
backend/app/services/memory/service.py
backend/app/repositories/postgres_session_repository.py
backend/app/repositories/user_preference_repository.py
```

Postgres tables:

```text
agent_sessions
session_events
session_state
user_preferences
```

Current memory behavior:

- `prepare()` creates or resumes a chat session, loads state, recent history,
  and user preferences.
- The agent sees current session state and recalled profile preferences.
- `finalize()` appends user/assistant/tool/state events and updates the latest
  session state.
- Session memory is advisory and must not override current graph/tool evidence.

See `docs/database.md` for table-level details.
