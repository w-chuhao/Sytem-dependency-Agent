# 08. Separate personal local development setup

[Setup index](README.md) | [Company setup instead](01-prerequisites-and-ca.md)

This path uses the **top-level local** repository on Windows with PowerShell and Docker Desktop, or a corresponding personal Linux environment. It creates isolated local databases because the checked-in local `compose.yaml` contains application services and Docling but **does not include Postgres or Neo4j servers**. It does not use company volume names, private certificates or the Linux-only temporary Docling manager.

The commands are a documented test recipe, not a stack that was started during preparation. On the company network use the approved company path, Nexus images and provider-neutral code instead of running this public-image recipe.

## 1. Install prerequisites and obtain the local checkout

Use Docker Desktop with Linux containers and Compose, Git, Python 3.13+, and Node.js 22+/npm. Start Docker Desktop, open PowerShell in the local repository root, then check:

```powershell
git status --short
docker version
docker compose version
py -3.13 --version
node --version
npm --version
```

If the Windows Python alias opens the Store or fails, use the real installed interpreter or `py` launcher. Python is needed for host-side development/tests; container-only startup does not need a host Python installation. Allow space for the substantial pinned Docling CPU image and database/build layers.

## 2. Prepare private local configuration

Exclude root `.env`, `backend/.env`, `frontend/.env.local`, and the optional `compose.local-databases.yaml` through the checkout's local Git exclude file before creating them. Do not rely on a global ignore rule without checking it. Do not copy company secrets or production data.

Create `backend/.env` from `backend/.env.example` only if it does not exist:

```powershell
if (-not (Test-Path -LiteralPath backend/.env)) {
    Copy-Item -LiteralPath backend/.env.example -Destination backend/.env
}
```

Create a private root `.env` using an editor:

```dotenv
LOCAL_POSTGRES_PASSWORD=REPLACE_WITH_RANDOM_ALPHANUMERIC_TEST_PASSWORD
LOCAL_NEO4J_PASSWORD=REPLACE_WITH_RANDOM_ALPHANUMERIC_TEST_PASSWORD
```

Choose different random alphanumeric test values; alphanumeric passwords avoid DSN interpolation/URL-encoding ambiguity in the example. These initialize only new local test volumes. Changing them later does not rotate stored database credentials.

For host-side execution later, put corresponding values in `backend/.env`:

```dotenv
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=THE_SAME_PRIVATE_LOCAL_GRAPH_PASSWORD
POSTGRES_DSN=postgresql://postgres:THE_PRIVATE_LOCAL_SQL_PASSWORD@localhost:5433/postgres
EVIDENCE_SEARCH_BACKEND=postgres
OPENSEARCH_URL=
EVIDENCE_CONVERSION_ENGINE=docling
DOCLING_URL=http://localhost:5001
DOCLING_VERSION=1.36.0
DOCLING_TIMEOUT_SECONDS=600
AI_EMBEDDING_DIMENSIONS=2560
```

## 3. Create a private local database Compose extension

Save the following as `compose.local-databases.yaml` beside `compose.yaml`. This is a suggested local-only addition; do not replace the checked-in Compose file or the company Compose file. The images/tags follow the repository's PostgreSQL 18 and Neo4j 5.26.12 references.

```yaml
x-local-database-env: &local-database-env
  POSTGRES_DSN: "postgresql://postgres:${LOCAL_POSTGRES_PASSWORD:?Set LOCAL_POSTGRES_PASSWORD}@postgres:5432/postgres"
  NEO4J_URI: "bolt://neo4j:7687"
  NEO4J_USER: "neo4j"
  NEO4J_PASSWORD: "${LOCAL_NEO4J_PASSWORD:?Set LOCAL_NEO4J_PASSWORD}"
  EVIDENCE_SEARCH_BACKEND: "postgres"
  OPENSEARCH_URL: ""
  DOCLING_URL: "http://docling:5001"

services:
  postgres:
    image: pgvector/pgvector:0.8.6-pg18-bookworm
    environment:
      POSTGRES_USER: postgres
      POSTGRES_DB: postgres
      POSTGRES_PASSWORD: "${LOCAL_POSTGRES_PASSWORD:?Set LOCAL_POSTGRES_PASSWORD}"
    ports:
      - "127.0.0.1:5433:5432"
    volumes:
      - local_postgres_data:/var/lib/postgresql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d postgres"]
      interval: 5s
      timeout: 3s
      retries: 20

  neo4j:
    image: neo4j:5.26.12-community-ubi9
    environment:
      NEO4J_AUTH: "neo4j/${LOCAL_NEO4J_PASSWORD:?Set LOCAL_NEO4J_PASSWORD}"
    ports:
      - "127.0.0.1:7474:7474"
      - "127.0.0.1:7687:7687"
    volumes:
      - local_neo4j_data:/data
      - local_neo4j_logs:/logs

  backend:
    environment: *local-database-env
  memory-worker:
    environment: *local-database-env
  evidence-worker:
    environment: *local-database-env

volumes:
  local_postgres_data:
  local_neo4j_data:
  local_neo4j_logs:
```

The upstream images initialize new local volumes normally. The company retained-store wrapper is deliberately not used here. If you already have local services on ports 5433/7474/7687, choose free host ports and adjust host `.env`; container-to-container ports stay unchanged.

## 4. Start only the local databases and initialize schema

Use both Compose files for every command targeting this stack. In one PowerShell session:

```powershell
$LocalComposeArgs = @('-f', 'compose.yaml', '-f', 'compose.local-databases.yaml')
docker compose @LocalComposeArgs config --quiet
docker compose @LocalComposeArgs up -d postgres neo4j
docker compose @LocalComposeArgs exec -T postgres pg_isready -U postgres -d postgres
docker compose @LocalComposeArgs logs --tail=50 postgres neo4j
```

Wait for ready SQL and Neo4j startup. On a fresh local application database:

```powershell
Get-Content -Raw -Encoding UTF8 backend/migrations/company_backend_memory_schema_2560.sql |
    docker compose @LocalComposeArgs exec -T postgres psql -U postgres -d postgres -v ON_ERROR_STOP=1
Get-Content -Raw -Encoding UTF8 backend/migrations/company_frontend_evidence_schema_2560.sql |
    docker compose @LocalComposeArgs exec -T postgres psql -U postgres -d postgres -v ON_ERROR_STOP=1
```

For an existing local database, review/backup and apply only required additive migrations rather than treating it as fresh. The current local fresh evidence schema includes parent passages. Check SQL extension/table state as described in chapter 03, adapting SQL port to this local service's default.

## 5. Build/start the local application and Docling container

```powershell
docker compose @LocalComposeArgs build backend frontend
docker compose @LocalComposeArgs up -d docling
docker compose @LocalComposeArgs up -d backend memory-worker evidence-worker frontend
docker compose @LocalComposeArgs ps
docker compose @LocalComposeArgs logs --tail=100 backend evidence-worker docling
Invoke-RestMethod http://localhost:8000/health
```

Allow converter image download/startup and check its health. The pinned local image is `quay.io/docling-project/docling-serve-cpu:v1.36.0`; its model assets live in image layers. The Compose service exposes no host port. API/evidence-worker reach it at `http://docling:5001`. Do not run the company `docling-runtime.sh` on Windows.

Open [local frontend](http://localhost:8080) and [API documentation](http://localhost:8000/docs). Nginx in the local frontend proxies `/api` to backend. Graph browsing and CSV preview/apply can be tested without configuring AI. Use the fictional graph from chapter 06.

## 6. AI and document-feature readiness: check the actual client

The current top-level `AITextClient` and `AIEmbeddingClient` use the Google GenAI SDK, while `AIAgentClient` is OpenAI-compatible. The local `.env.example` nevertheless lists a Qwen embedding model. That Qwen value alone does **not** make the local embedding client use the company gateway. The company client is a different provider-neutral implementation.

For full local AI/evidence features, supply a text/embedding model and credentials **supported by the actual local client**, with an embedding output/model contract matching the chosen 2560-dimensional schema. Confirm a real test embedding succeeds and has the expected dimension before ingestion. Do not assume a text API key makes Qwen available through that SDK. If your provider cannot supply the required contract, the supported alternative is a separate company-compatible checkout/test environment using its matched provider-neutral client/settings/dependencies, or a separately scoped provider adaptation. This guide does not change application providers to conceal that mismatch.

Keep `AI_AGENT`, its key/base URL, writer and verifier settings separate. AI calls and evidence preparation/classification/embedding may fail until these are compatible. Mark graph-only setup complete separately from full AI/RAG acceptance; do not claim the latter from `/health` or a successful container build.

## 7. Optional host-side development and tests

Create an isolated Python environment from the local root:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m pytest backend/tests/test_graph_service.py backend/tests/test_csv_import_service.py -q
```

Run other focused tests from the matching [verification guide](../quality/verification-and-evaluation.md). On Linux use `python3 -m venv .venv` and `.venv/bin/python`. Keep local dependencies out of company source transfers.

Before host-side API/worker startup, set a private writable absolute `EVIDENCE_UPLOAD_DIR` in `backend/.env`, shared by those host processes. The container default `/app/data/evidence_uploads` is inappropriate for a Windows host process. Create the chosen local test-data directory and keep it out of Git.

To edit backend with reload, stop its Compose API and conflicting workers, then run from `backend/`:

```powershell
docker compose @LocalComposeArgs stop backend memory-worker evidence-worker
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Host `.env` must use localhost ports, not Compose service names. A host evidence-worker needs a host-reachable converter. Either use an approved existing service or start a **separate** pinned personal converter container with `-p 127.0.0.1:5001:5001`; the stock Compose converter cannot be reached from the host through an unpublished port:

```powershell
docker run -d --name handover-local-docling -p 127.0.0.1:5001:5001 `
    -e DOCLING_SERVE_ENABLE_UI=false -e DOCLING_NUM_THREADS=2 `
    -e DOCLING_SERVE_ENG_LOC_NUM_WORKERS=1 -e DOCLING_SERVE_MAX_NUM_PAGES=200 `
    -e DOCLING_SERVE_MAX_FILE_SIZE=10000000 -e DOCLING_SERVE_MAX_DOCUMENT_TIMEOUT=600 `
    -e DOCLING_SERVE_MAX_SYNC_WAIT=600 `
    quay.io/docling-project/docling-serve-cpu:v1.36.0
```

Use this only if that named container/port is free and you need host conversion; it duplicates runtime resource use if the Compose converter still runs. Check its health and keep time/page/file limits aligned with the application. In separate terminals from `backend/`, run:

```powershell
..\.venv\Scripts\python.exe -m app.memory_worker --loop --memory-only
..\.venv\Scripts\python.exe -m app.evidence_worker --loop
```

Each command is its own long-running process/terminal and uses the shared host upload directory configured before startup.

For the React dev server, from `frontend/`:

```powershell
npm ci
$env:VITE_API_ROOT = 'http://localhost:8000/api'
$env:VITE_AI_API_BASE = 'http://localhost:8000/api/ai'
npm run dev
```

Open Vite's printed URL. These are public browser configuration values, not secret keys. Run `npm run typecheck`, `npm run test`, and `npm run build` in another terminal when needed.

## 8. Stop and resume local test services

From the local root with the same Compose arguments:

```powershell
docker compose @LocalComposeArgs stop
docker compose @LocalComposeArgs start
```

To change source, rebuild the relevant image and recreate its consumers. Local converter recovery uses `docker compose ... restart docling`, followed by health/job checks; it does not use `/tmp` host manager commands. Stop the separate `handover-local-docling` container if you created it and no longer need host conversion. Preserve local database/upload volumes unless you deliberately choose to discard isolated test data.
