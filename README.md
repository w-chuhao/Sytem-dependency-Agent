# System Dependency Viewer

Small full-stack app for exploring system dependency propagation in Neo4j. The frontend is a Vite + React app and the backend is a FastAPI service backed by Neo4j.

## Features
- Searchable system selector fed from Neo4j
- Affected-system lookup for a failed system
- Possible root-cause lookup for a failed system
- Protocol and system-type filters over the full graph
- Interactive dependency graph with node and edge inspection

## Tech stack
- Frontend: Vite, React, Cytoscape
- Backend: FastAPI, Neo4j Python Driver
- Database: Neo4j (Aura or self-hosted)

## Project structure
```
backend/   FastAPI API + Neo4j queries
frontend/  Vite + React UI
```

## Prerequisites
- Node.js 18+ (recommended)
- Python 3.13+
- A Neo4j database with `System` nodes and `AFFECTS` relationships

Expected graph model:
- Nodes: `(:System { systemId: "SVC-123" })`
- Relationships: `(source:System)-[:AFFECTS { propagate: true, protocol: "HTTP" }]->(target:System)`

## Setup

### 1) Backend
Create `backend/.env` with your Neo4j connection details:
```
NEO4J_URI=neo4j+s://your-instance.databases.neo4j.io
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
PORT=8000
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.1-flash-lite
GEMINI_VERIFIER_MODEL=gemini-2.5-flash-lite
SYSTEM_CANDIDATE_POOL_LIMIT=40
```

Install and start:
```
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

If you are already inside the `backend` folder, run:
```
python -m uvicorn app.main:app --reload
```

From the project root, you can also start the backend with:
```
python -m uvicorn backend.app.main:app --reload
```

### 2) Frontend
Install and start:
```
cd frontend
npm install
npm run dev
```

Open the app at the Vite dev URL (typically `http://localhost:5173`).

## API
Base URL: `http://localhost:8000`

- `GET /health`
  Health check.

- `GET /api/graph/systems`
  Returns all system IDs for the selector.

- `GET /api/graph/affected/:systemId`
  Returns systems impacted by the selected failed system. Multi-hop propagation only continues across relationships where `propagate` is `true`.

- `GET /api/graph/root-causes/:systemId`
  Returns possible upstream root systems that can reach the selected failed system, together with the shortest hop count.

- `GET /api/graph/downstream/:systemId`
  Returns a node and edge list for direct downstream dependencies from the selected system.

- `GET /api/graph/edges/protocol/:protocol`
  Returns direct `AFFECTS` relationships matching the given protocol.

- `GET /api/graph/systems/type/:systemType`
  Returns systems whose `systemType` matches the requested value.

- `GET /api/graph/full`
  Returns the full graph with node and edge properties for the visualization.

- `POST /api/ai/explain`
  Sends the current UI graph context to Gemini and returns a short explanation.

- `POST /api/ai/query-graph`
  Runs the Gemini read-only graph tool agent, executes only approved Python
  graph tools, verifies the answer with `GEMINI_VERIFIER_MODEL`, and returns
  structured data plus a concise answer.

- `POST /api/import/csv`
  Imports dependency rows from CSV text. Send JSON like:
  `{ "csvText": "...", "filename": "systems.csv", "apply": false }`
  to preview mappings first, then resend with `apply: true` to persist the rows.

## Notes
- Frontend requests default to `http://localhost:8000/api`.
- Override the frontend backend with `VITE_API_ROOT`, `VITE_GRAPH_API_BASE`, or `VITE_AI_API_BASE`.
- Add `GEMINI_API_KEY` to `backend/.env` to enable graph chat, candidate reranking, answer verification, and graph explanations.
- Optional: `SYSTEM_CANDIDATE_POOL_LIMIT` controls how many Neo4j node IDs are
  shortlisted before Gemini reranks ambiguous system references.
- The Python Graph Chat implementation uses a bounded read-only tool loop and
  predefined graph tools rather than arbitrary model-generated Cypher.
- The long-term architecture direction is documented in
  `docs/future-architecture.md`. Future changes should keep the dependency graph
  as the center of the product while preparing for Kubernetes discovery,
  observability integrations, incident detection, and typed AI tooling.
- The visualization renders the full graph and highlights the current query matches in the UI.

## Development tips
- If you update the Neo4j schema or sample data, restart the backend to pick up changes.
- For CORS issues, make sure the backend is running and accessible at the URL used in the frontend.
