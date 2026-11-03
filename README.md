# System Dependency Platform

An observability and dependency-intelligence application for exploring service
dependencies, importing graph data, retaining governed operational memory, and
asking read-only AI investigation questions.

The current application combines a React graph workspace with a FastAPI API,
Neo4j dependency graph, and Postgres-backed chat, memory, and evidence state.

## What it does

- Visualizes `System` nodes and directed `AFFECTS` relationships.
- Finds downstream impact and possible upstream root causes.
- Imports dependency CSV data through a preview-first, explicit-apply flow.
- Provides read-only LangGraph AI chat using approved backend tools.
- Stores durable, reviewed long-term memory and recalls relevant prior
  incidents through Postgres and pgvector.
- Supports evidence upload, asynchronous extraction/indexing, cited search,
  and reviewable memory drafts.
- Uses OpenSearch as the primary uploaded-evidence search engine, combining
  BM25 and vector candidates with backend reciprocal-rank fusion. Postgres
  remains authoritative and supplies the fallback search path.
- Uses Docling as the primary converter for PDFs (including scans), DOCX,
  PPTX, Markdown, uploaded HTML, and PNG/JPEG documents. See the
  [Docling trial guide](docs/app/docling-trial.md) for setup and limits.
- Offers a Telegram adapter over the same backend services.
- Includes a document-retrieval evaluator with hit rate, phrase coverage,
  answer MRR and separate reviewed/optional AI precision. See the
  [evaluator guide](backend/app/evaluation_test/evidence_rag/README.md).

## Architecture

```text
React/Vite UI -> FastAPI -> Neo4j       (dependency graph truth)
                         -> Postgres    (sessions, memory, evidence, audit)
                         -> OpenSearch  (rebuildable evidence and active-memory search indexes)
                         -> AI tools    (bounded LangGraph workflow)
```

The graph chat is read-only. Models select approved typed tools; backend code
constructs and executes graph/database queries. Recalled memory can support an
explicitly historical incident claim when its stored details and provenance
support it, but it never establishes current graph state, impact, or cause.

OpenSearch retrieval for uploaded evidence, active long-term-memory search
projection, and parent/child passage expansion are implemented locally.
Broader OpenSearch indexing for incidents, tickets, and logs, plus Prometheus,
Loki, and Kubernetes discovery, remain roadmap work. See the
[backfill runbook](docs/app/opensearch-trial.md#backfill-reingestion-and-postgres-repair)
for rebuilding search indexes from Postgres.
See [docs/index.md](docs/index.md) for focused documentation.

## Repository layout

```text
backend/   FastAPI app, services, repositories, migrations, and tests
frontend/  Vite/React graph workspace and chat/import UI
docs/      Current flows, AI architecture, database, and roadmap docs
company-context/  Company notes, transfer packages, and legacy handoff material
```

For company-targeted work, start at the [company context hub](company-context/README.md).
The source reference stays in [company_code/](company_code/README.md), and the
[handover handbook](handover/README.md) covers operator procedures.

## Prerequisites

- Docker Desktop with Docker Compose, for the local container stack.
- Python 3.13+ for local backend development and tests.
- Node.js 22+ and npm for local frontend development.
- A reachable Neo4j database and Postgres database with the `vector` extension.
- An AI API key and model settings if graph chat, memory embeddings, or
  verification are enabled.

## Local setup with Docker Compose

For an ordered setup with isolated local databases, development servers, and
testing, see [local development setup](handover/setup-instructions/08-local-development.md).
The checked-in Compose file does not provision Neo4j or Postgres. The guide also
documents the current local embedding-client/model compatibility limitation;
graph-only startup does not establish full AI/RAG readiness.

1. Create `backend/.env` from [backend/.env.example](backend/.env.example).
   Keep real secrets only in that local file; do not commit it.

2. Set the database and model values. For the local container stack, Postgres
   is expected to be reachable from containers via `host.docker.internal`, not
   `localhost`:

   ```env
   NEO4J_URI=neo4j+s://your-instance.databases.neo4j.io
   NEO4J_USER=your_user
   NEO4J_PASSWORD=your_password
   POSTGRES_DSN=postgresql://htx:your_password@host.docker.internal:5433/system
   AI_MODEL_API_KEY=your_key
   AI_MODEL_NAME=gemini-3.1-flash-lite
   AI_VERIFIER_MODEL=gemini-2.5-flash-lite
   AI_AGENT=kimi-k2.6
   AI_AGENT_API_KEY=your_agent_key
   AI_AGENT_BASE_URL=https://api.moonshot.ai/v1
   AI_EMBEDDING_MODEL=Qwen/Qwen3-Embedding-4B
   AI_EMBEDDING_DIMENSIONS=2560
   ```

   `AI_AGENT` selects approved tools and prepares an evidence-grounded draft.
   `AI_MODEL_NAME` writes the final answer, and `AI_VERIFIER_MODEL` verifies it.
   The AI agent client is OpenAI-compatible, so another deployment can replace
   the base URL and model value with an approved gateway without code renaming.

3. Apply the Postgres schema before starting features that use sessions,
   memory, or evidence. Existing installations must also apply
   `backend/migrations/20261008_docling_preparation.sql` before starting v6.
   Apply `backend/migrations/20261014_evidence_chunk_parents.sql` before using
   parent/child document retrieval; see [parent/child chunks](docs/app/parent-child-chunks.md).
   See [Database migrations](#database-migrations).

4. Build and start the stack:

   ```powershell
   docker compose up -d --build
   docker compose ps
   docker compose logs --tail=100 backend memory-worker evidence-worker docling frontend
   ```

5. Open <http://localhost:8080>. The API health endpoint is
   <http://localhost:8000/health> and FastAPI docs are at
   <http://localhost:8000/docs>.

`backend`, `memory-worker`, and `evidence-worker` share one application image.
The API and evidence worker share `evidence_uploads`, including prepared
conversion artifacts. Docling runs in its own pinned CPU image, with models
included in the image. The memory worker handles memory jobs while the evidence
worker prepares and indexes uploaded sources.

### Normal local lifecycle

```powershell
docker compose stop
docker compose start
docker compose logs -f
docker compose down
```

Do not add `-v` to routine commands. Removing volumes deletes durable data.

For a backend or worker source change, rebuild and replace all three consumers:

```powershell
docker compose build backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
```

A build updates the image; recreation replaces the containers using it.
Old images and build cache can remain, so deleting everything before a build
is not required. Keep named volumes. For the company Podman environment's
separate recreation commands and disk inspection, see
[image lifecycle guidance](company-context/environment/coder-environment.md#image-rebuilds-container-recreation-and-disk-usage).

## Local development without containers

Backend:

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Run the worker separately when testing asynchronous memory or evidence jobs:

```powershell
cd backend
python -m app.memory_worker --loop --memory-only
```

In another terminal, run `python -m app.evidence_worker --loop`. Local Docling
connection options are described in the [trial guide](docs/app/docling-trial.md).

Frontend:

```powershell
cd frontend
npm ci
npm run dev
```

## Database migrations

Use the separate [initial setup commands](handover/initial-setup.md)
and [future changes and recovery commands](handover/future-changes.md)
for company schema, builds, backfills and data clearing.

Back up and inspect a non-empty database before applying schemas. The current
fresh-database schemas use 2560-dimensional Qwen3 embeddings stored as
`halfvec(2560)`.

From the repository root:

```powershell
psql "$env:POSTGRES_DSN" -f backend/migrations/company_backend_memory_schema_2560.sql
psql "$env:POSTGRES_DSN" -f backend/migrations/company_frontend_evidence_schema_2560.sql
```

On bash shells, replace `$env:POSTGRES_DSN` with `$POSTGRES_DSN`.

Apply the two consolidated fresh-database schemas in that order. Existing
installations may also require the reviewed Docling-preparation and
parent-passage migrations noted above; do not reinitialize retained stores.
The older embedding-conversion migrations are historical.

The following script deletes application rows while retaining tables, indexes,
extensions, and seeded categories. It is destructive and is not a normal setup
step:

```powershell
psql "$env:POSTGRES_DSN" -f backend/migrations/clear_postgres_tables.sql
```

If the Neo4j graph needs its simplified schema normalized, audit first and add
`--apply` only after the audit reports that it is safe:

```powershell
python backend/migrations/migrate_simplified_graph_schema.py
python backend/migrations/migrate_simplified_graph_schema.py --apply
```

## Verification

```powershell
python -m pytest backend/tests/test_long_term_memory.py -q
cd frontend
npm run typecheck
npm run build
```

Use the Python environment available on your machine if it differs from the
example above. Run focused backend tests for the subsystem you changed before
using the full test suite.

## Company Coder deployment

The company/Linux Coder environment is not a drop-in copy of this local setup:
it uses Podman through `docker compose`, a provider-neutral AI client, separate
configured text-model roles, and Qwen3 2560-dimensional embeddings. Do not copy
the local `.env`, credentials, or TLS configuration into that machine.

Use the [step-by-step company setup](handover/setup-instructions/README.md)
for CA/Nexus trust, private settings, containers and PostgreSQL 18, temporary
Docling under `/tmp`, OpenSearch, recovery, and first-use tests. The
[historical Company Coder README](company-context/archive/legacy/company-machine-readme/README.md)
is preserved for context; its older embedding/schema assumptions are superseded
by the current company context and setup instructions.

## Further documentation

- [Project handover](handover/README.md)
- [Step-by-step setup and recovery](handover/setup-instructions/README.md)
- [Current request and source flow](docs/app/current-flow.md)
- [Graph chat flow](docs/app/graph-chat-flow.md)
- [Memory flow](docs/app/memory-flow.md)
- [AI architecture and safety](docs/ai-agent-architecture.md)
- [Database responsibilities](docs/database.md)
- [Graph schema](docs/graph-schema.md)
