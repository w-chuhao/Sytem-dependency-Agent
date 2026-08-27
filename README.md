# System Dependency Platform

Full-stack app for exploring system dependency propagation, importing
dependency data, creating systems, reviewing long-term memory proposals, and
asking read-only AI graph questions. The frontend is a Vite + React TypeScript
app. The backend is a FastAPI service backed by Neo4j for graph data and
Postgres for AI chat sessions, memory, and memory pipeline state.

## Features
- Searchable system selector fed from Neo4j
- Backend system creation API with optional dependency edges
- Affected-system lookup for a failed system
- Possible root-cause lookup for a failed system
- Protocol and system-type filters over the full graph
- Interactive dependency graph with node and edge inspection
- CSV dependency import with preview before apply
- AI graph chat with durable chat sessions, session state, tool traces, and
  user preference memory
- Shared long-term memory proposals, review actions, pgvector recall, and
  asynchronous memory pipeline status
- Telegram webhook/polling adapter over the same graph-chat backend services

## Tech stack
- Frontend: Vite, React, TypeScript, Cytoscape
- Backend: FastAPI, Neo4j Python Driver, psycopg
- AI workflow: LangGraph, LangChain tools, Gemini
- Databases: Neo4j for dependencies, Postgres for chat/session memory
- Future retrieval/search: OpenSearch is planned for large-scale operational
  document search, hybrid keyword/vector retrieval, log-style search, and
  analytics over runbooks, incidents, tickets, logs, and investigation records.
  If OpenSearch is unavailable, the Plan B path uses Postgres full-text search
  and `pgvector` over curated operational summaries while Loki and Prometheus
  keep raw logs and metrics.

## Project structure
```
backend/   FastAPI API, services, repositories, migrations, tests
frontend/  Vite + React UI, graph workspace, chat, import flow
docs/      Architecture, chatbot, graph schema, and database notes
```

## Prerequisites
- Node.js 18+ (recommended)
- Python 3.13+
- A Neo4j database with `System` nodes and `AFFECTS` relationships
- A Postgres database if you want durable graph-chat sessions and preferences

Expected graph model:
- Nodes: `(:System { systemId: "payment-app", name: "Payment Application", normalizedName: "paymentapplication", systemType: "Internal" })`
- Relationships: `(source:System)-[:AFFECTS { propagate: true }]->(target:System)`
- `AFFECTS` direction is failure-impact direction: if `source` is down,
  degraded, or changed, `target` may be affected.
- In a common three-tier stack, failure-impact edges usually point
  `database -> app -> web`.

## Setup

### 1) Backend
Create `backend/.env` with your Neo4j connection details:
```
NEO4J_URI=neo4j+s://your-instance.databases.neo4j.io
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
POSTGRES_DSN=postgresql://htx:your_password@localhost:5432/system
PORT=8000
AI_MODEL_API_KEY=
AI_MODEL_NAME=gemini-3.1-flash-lite
AI_VERIFIER_MODEL=gemini-2.5-flash-lite
SYSTEM_CANDIDATE_POOL_LIMIT=40
```

Apply the Postgres memory schema when using durable chat memory:

```
psql "$POSTGRES_DSN" -f backend/migrations/001_short_term_memory.sql
psql "$POSTGRES_DSN" -f backend/migrations/002_long_term_memory.sql
psql "$POSTGRES_DSN" -f backend/migrations/004_evidence_rag.sql
psql "$POSTGRES_DSN" -f backend/migrations/005_system_profile_evidence.sql
psql "$POSTGRES_DSN" -f backend/migrations/006_align_evidence_embeddings_768.sql
psql "$POSTGRES_DSN" -f backend/migrations/007_prevent_duplicate_active_evidence.sql
psql "$POSTGRES_DSN" -f backend/migrations/008_memory_metadata_and_mixed_document_evidence.sql
```

To remove all stored memory data while retaining the schema, indexes, and
pgvector extension:

```
psql "$POSTGRES_DSN" -f backend/scripts/clear_postgres_tables.sql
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
python -m app.memory_worker --loop
python -m app.telegram_polling
python -m scripts.run_retrieval_evaluation_test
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

## Local Docker

The Docker stack packages the FastAPI backend, its long-term-memory worker, and
the production React frontend. The API and worker use the same backend image
but run as separate containers so queued ingestion and vectorisation work can
continue independently of web requests. The stack reuses an existing
Postgres/pgvector container exposed on the host instead of creating another
database.

Before starting the stack, update the host portion of `POSTGRES_DSN` in
`backend/.env`. A container cannot reach a host service through `localhost`:

```env
POSTGRES_DSN=postgresql://htx:your_password@host.docker.internal:5433/system
```

Keep the existing Neo4j and AI settings in the same private environment file.
Then build and start the application from the project root:

```powershell
docker compose up -d --build
```

Open `http://localhost:8080`. The Nginx frontend forwards `/api` requests to
the backend over the private Compose network. The backend remains directly
available at `http://localhost:8000`, including its `/health` endpoint and
`/docs` API documentation.

Normal lifecycle commands:

```powershell
docker compose stop
docker compose start
docker compose logs -f
docker compose down
```

Both app services use the `unless-stopped` restart policy. They start again
when Docker Desktop starts unless they were explicitly stopped. `docker compose
down` removes only the frontend, backend, and memory-worker containers and their
Compose network; it does not remove the separate pgvector container or its
data.

## API
Base URL: `http://localhost:8000`

- `GET /health`
  Health check.

- `POST /api/graph/systems`
  Creates or updates one system and optional dependency edges.

- `GET /api/graph/systems`
  Returns all system IDs for the selector.

- `GET /api/graph/affected/:systemId`
  Returns systems impacted by the selected failed system. Multi-hop propagation only continues across relationships where `propagate` is `true`.

- `GET /api/graph/root-causes/:systemId`
  Returns possible upstream root systems that can reach the selected failed system, together with the shortest hop count.

- `GET /api/graph/downstream/:systemId`
  Returns a node and edge list for direct downstream dependencies from the selected system.

- `GET /api/graph/systems/type/:systemType`
  Returns systems whose `systemType` matches the requested value.

- `GET /api/graph/full`
  Returns the full graph with node and edge properties for the visualization.

- `POST /api/ai/explain`
  Sends the current UI graph context to Gemini and returns a short explanation.

- `POST /api/ai/query-graph`
  Runs the read-only LangGraph graph-chat workflow. The backend loads optional
  Postgres session memory, lets Gemini choose only approved LangChain tools,
  verifies higher-risk answers, persists chat events/state, and returns
  structured data plus a concise answer.

- `GET /api/ai/chat-sessions?userId=...&limit=30`
  Lists active saved chat sessions for one anonymous browser user.

- `GET /api/ai/chat-sessions/{session_id}/history?userId=...`
  Returns stored visible chat history for a session owned by that user.

- `GET /api/ai/memory-jobs/{job_id}?userId=...`
  Returns status for a queued or processed long-term memory pipeline job.

- `GET /api/ai/memories/pending-review?userId=...&memoryType=...&limit=30`
  Lists long-term memories waiting for an explicit user review decision.

- `GET /api/ai/memories/{memory_id}?userId=...`
  Returns one pending memory review item with evidence and warning context.

- `POST /api/ai/memories/{memory_id}/approve`
  Approves a pending-review memory for future recall.

- `POST /api/ai/memories/{memory_id}/reject`
  Rejects a pending-review memory so it is not recalled as trusted context.

- `POST /api/import/csv`
  Imports dependency rows from CSV text. Send JSON like:
  `{ "csvText": "...", "filename": "systems.csv", "apply": false }`
  to preview mappings first, then resend with `apply: true` to persist the rows.
  The route also accepts `text/csv` or `text/plain` request bodies.
  Recommended CSV headers are:
  `source_node_name,source_node_type,target_node_name,target_node_type,propagate`.
  Source name and type are required. A blank target creates or updates only the
  source node. Existing targets are resolved by exact/normalized name or a
  unique typo within two edits; new targets require `target_node_type`. Edge
  rows require `propagate` to be `true` or `false`. Older 12-column CSV files
  are accepted temporarily and previewed back in the new five-column format.

- `python backend/scripts/migrate_simplified_graph_schema.py`
  Audits existing Neo4j nodes for invalid types and normalized-name collisions.
  Add `--apply` only after the audit reports `canApply: true`; apply backfills
  canonical names, removes deprecated properties, and creates the uniqueness
  constraint.

- `POST /api/telegram/webhook`
  Receives Telegram webhook updates and delegates supported messages to the
  graph-chat backend through the Telegram service adapter.

## Notes
- Frontend requests default to `http://localhost:8000/api`.
- Override the frontend backend with `VITE_API_ROOT`, `VITE_GRAPH_API_BASE`, or `VITE_AI_API_BASE`.
- Add `AI_MODEL_API_KEY` to `backend/.env` to enable graph chat, candidate reranking, answer verification, and graph explanations.
- Add `POSTGRES_DSN` to enable durable chat sessions, preferences, long-term
  memory, review actions, and memory pipeline state.
- Add `TELEGRAM_BOT_TOKEN` to enable Telegram webhook or polling integration.
- Optional: run `python -m app.memory_worker --loop` from `backend` to process
  accepted long-term memory jobs outside request handling.
- Optional: `SYSTEM_CANDIDATE_POOL_LIMIT` controls how many Neo4j node IDs are
  shortlisted before Gemini reranks ambiguous system references.
- Evidence DOCX and text-based PDF extraction uses `python-docx` and `pypdf`;
  it does not download or run local models. DOCX tables are extracted as rows
  and cells. Scanned PDFs and reliable PDF-table reconstruction are not
  supported.
- Graph chat uses a bounded LangGraph tool loop and predefined backend tools
  rather than arbitrary model-generated Cypher or SQL.
- `docs/index.md` routes to the smallest relevant documentation chapter.
- `docs/database.md` routes to Neo4j, Postgres, memory, and future storage chapters.
- `docs/rag-plan-b-without-opensearch.md` routes to the fallback Postgres/pgvector RAG chapters for Loki/Prometheus summary storage and retrieval.
- The long-term architecture direction is routed through `docs/future-architecture.md`. Future changes should keep the dependency graph
  as the center of the product while preparing for Kubernetes discovery,
  observability integrations, incident detection, OpenSearch-backed retrieval,
  typed AI tooling, the current Telegram adapter, and a possible Microsoft
  Teams bot later.
- The AI architecture intentionally uses approved typed tools instead of
  model-generated Cypher, SQL, OpenSearch DSL, Loki queries, or PromQL in the
  normal user workflow. Future generic tools should expose flexible validated
  parameters while backend services own query construction.
- Future storage boundaries should keep Prometheus as metrics truth, Neo4j as
  dependency truth, Postgres as memory/session/audit truth, and OpenSearch as a
  search database for logs, operational evidence, and rebuildable long-term
  memory search projections.
- LangGraph remains the primary orchestration layer. PydanticAI can be
  considered later for narrow structured-output helper nodes, but it should not
  replace the current LangGraph workflow unless it clearly improves control,
  safety, and testability.
- The visualization renders the full graph, exposes node/edge metadata for
  inspection, and highlights the current query matches in the UI.

## Development tips
- If you update the Neo4j schema or sample data, restart the backend to pick up changes.
- For CORS issues, make sure the backend is running and accessible at the URL used in the frontend.
