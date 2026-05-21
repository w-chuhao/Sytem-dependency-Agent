# FastAPI Backend

Python backend for the system dependency viewer. It exposes graph, CSV import,
and Gemini-backed AI/chat routes.

## Setup

Create `.env` from `.env.example`, then install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Start the API on port `8000`:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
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

The chat route uses a LangChain-backed read-only graph agent with approved
Python graph tools. The public response shape stays stable for the frontend, and
final answers are checked by `GEMINI_VERIFIER_MODEL`. Future multi-step agent
workflows should move this LangChain tool layer into LangGraph workflows.
