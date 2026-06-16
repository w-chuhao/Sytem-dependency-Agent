# FastAPI Backend

Python backend for the system dependency viewer. It exposes graph, CSV import,
Postgres-backed chat memory, and Gemini/LangGraph-backed AI chat routes.

## Setup

Create `.env` from `.env.example`, then install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Start the API on port `8000`:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

If durable chat memory is enabled, set `POSTGRES_DSN` and apply:

```powershell
psql "$env:POSTGRES_DSN" -f migrations\001_agent_memory.sql
```

## Routes

- `GET /health`
- `GET /api/graph/systems`
- `POST /api/graph/systems`
- `GET /api/graph/affected/{system_id}`
- `GET /api/graph/root-causes/{system_id}`
- `GET /api/graph/downstream/{system_id}`
- `GET /api/graph/edges/protocol/{protocol}`
- `GET /api/graph/systems/type/{system_type}`
- `GET /api/graph/full`
- `POST /api/import/csv`
- `POST /api/ai/explain`
- `POST /api/ai/query-graph`
- `GET /api/ai/chat-sessions?userId=...&limit=30`
- `GET /api/ai/chat-sessions/{session_id}/history?userId=...`

## Current Service Layout

- `app/api`: FastAPI routes and request validation.
- `app/services/graph`: graph orchestration, system reference resolution, answer
  verification helpers, and graph prompt support.
- `app/services/graph_chat`: graph-chat routing, response building, memory
  coordination, explanation wiring, and verification policy.
- `app/services/ai_agent`: LangGraph workflow, LangChain tool providers, tool
  execution guard, and agent state schemas.
- `app/services/memory`: Postgres session and user preference service layer.
- `app/services/csv_import`: CSV preview/apply import pipeline.
- `app/services/ai_model`: Gemini text and graph explanation client wrapper.
- `app/repositories`: Neo4j, Postgres, and query ownership.

## AI Chat

The chat route uses a LangGraph read-only investigation workflow with approved
LangChain tools. The model can choose registered tools, but backend services own
query construction and execution. The public response shape stays stable for the
frontend, and higher-risk graph answers are checked by `AI_VERIFIER_MODEL`.

Postgres memory is optional but supported through:

- `agent_sessions`
- `session_events`
- `session_state`
- `user_preferences`

See `../docs/database.md` and `../docs/ai-agent-architecture.md` for the memory
schema and safety rules.
