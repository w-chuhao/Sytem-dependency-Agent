# System Dependency Viewer

Small full-stack app for exploring system dependency propagation in Neo4j. The frontend is a Vite + React app and the backend is an Express API backed by Neo4j.

## Features
- Searchable system selector fed from Neo4j
- Affected-system lookup for a failed system
- Possible root-cause lookup for a failed system
- Protocol and system-type filters over the full graph
- Interactive dependency graph with node and edge inspection

## Tech stack
- Frontend: Vite, React, Cytoscape
- Backend: Express, Neo4j Driver
- Database: Neo4j (Aura or self-hosted)

## Project structure
```
backend/   Express API + Neo4j queries
frontend/  Vite + React UI
```

## Prerequisites
- Node.js 18+ (recommended)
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
PORT=3001
GEMINI_API_KEY=
SYSTEM_CANDIDATE_POOL_LIMIT=40
```

Install and start:
```
cd backend
npm install
npm run start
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
Base URL: `http://localhost:3001`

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
  Maps a natural-language chat question to one supported graph intent, executes
  the matching fixed Neo4j query, and returns the structured data plus a concise
  answer. Gemini classifies and summarizes, but it does not generate executable
  Cypher. See `docs/chatbot.md` for the detailed flow.

- `POST /api/import/csv`
  Imports dependency rows from CSV text. Send JSON like:
  `{ "csvText": "...", "filename": "systems.csv", "apply": false, "useAi": true }`
  to preview mappings first, then resend with `apply: true` to persist the rows.

## Notes
- Frontend requests are hardcoded to `http://localhost:3001`.
- Add `GEMINI_API_KEY` to `backend/.env` to enable the AI explanation endpoint.
- Add `GEMINI_API_KEY` to `backend/.env` to enable AI-assisted CSV row mapping during import.
- Optional: `SYSTEM_CANDIDATE_POOL_LIMIT` controls how many Neo4j node IDs are
  shortlisted before Gemini reranks ambiguous system references.
- The Graph Chat implementation is documented in `docs/chatbot.md`. The
  important design point is that user intents map to predefined read-only
  Cypher constants rather than arbitrary model-generated Cypher.
- The visualization renders the full graph and highlights the current query matches in the UI.

## Development tips
- If you update the Neo4j schema or sample data, restart the backend to pick up changes.
- For CORS issues, make sure the backend is running and accessible at the URL used in the frontend.
