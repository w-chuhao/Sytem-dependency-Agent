# 08. Run an isolated local development stack outside Coder

[Setup index](README.md) | [Company setup instead](01-prerequisites-and-ca.md)

This path uses the **top-level local** repository on Windows with PowerShell and Docker Desktop, or a corresponding personal Linux environment. It creates isolated local databases because the checked-in local `compose.yaml` contains application services and Docling but **does not include Postgres or Neo4j servers**. It does not use company volume names, private certificates or the Linux-only temporary Docling manager.

The commands are a documented test recipe, not a stack that was started during preparation. On the company network use the approved company path, Nexus images and provider-neutral code instead of running this public-image recipe.

## 1. Install prerequisites and obtain the local checkout

For container startup, use Docker Desktop with Linux containers and Compose,
plus Git to obtain the checkout. Start Docker Desktop, open PowerShell in the
local repository root, then check:

```powershell
git status --short
docker version
docker compose version
```

Allow space for the pinned Docling CPU image, database volumes, and image builds.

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

Configure model credentials and other private application settings in
`backend/.env`. The Compose extension below supplies database service addresses,
credentials, and the internal Docling URL to the application containers.

## 3. Add isolated local databases with a private Compose file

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

The upstream images initialize new local volumes normally. The company retained-store wrapper is deliberately not used here. If you already have local services on ports 5433/7474/7687, choose free published ports; container-to-container addresses and ports stay unchanged.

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

## 6. Match local AI clients, models, and embedding dimensions

The current top-level `AITextClient` and `AIEmbeddingClient` use the Google GenAI SDK, while `AIAgentClient` is OpenAI-compatible. The local `.env.example` nevertheless lists a Qwen embedding model. That Qwen value alone does **not** make the local embedding client use the company gateway. The company client is a different provider-neutral implementation.

For full local AI/evidence features, supply a text/embedding model and credentials **supported by the actual local client**, with an embedding output/model contract matching the chosen 2560-dimensional schema. Confirm a real test embedding succeeds and has the expected dimension before ingestion. Do not assume a text API key makes Qwen available through that SDK. If your provider cannot supply the required contract, the supported alternative is a separate company-compatible checkout/test environment using its matched provider-neutral client/settings/dependencies, or a separately scoped provider adaptation. This guide does not change application providers to conceal that mismatch.

Keep `AI_AGENT`, its key/base URL, writer and verifier settings separate. AI calls and evidence preparation/classification/embedding may fail until these are compatible. Mark graph-only setup complete separately from full AI/RAG acceptance; do not claim the latter from `/health` or a successful container build.

## Check which features differ between local and company source

Local source includes document review, optional retrieval ranking and the docked
workspace/HTML saved-chat chooser. Company-specific `app.rag_refresh`, bounded
reachability, model-selected session-context retrieval and host Docling scripts
belong to `company-context/company_code/`, not automatically to this top-level
backend. An existing-document review save in local UI updates metadata; do not
run a company-only refresh command against a local tree that lacks it.

Use the [repository README](../../README.md) for the overall map and the
[company source chapter](../company/source-code-and-update-process.md) before choosing a
gateway-compatible checkout. Copying one client or settings file is not a
complete provider adaptation.

## 7. Stop and resume local test services

From the local root with the same Compose arguments:

```powershell
docker compose @LocalComposeArgs stop
docker compose @LocalComposeArgs start
```

To change source, rebuild the relevant image and recreate its consumers. Local converter recovery uses `docker compose ... restart docling`, followed by health/job checks; it does not use `/tmp` host manager commands. Preserve local database/upload volumes unless you deliberately choose to discard isolated test data.
