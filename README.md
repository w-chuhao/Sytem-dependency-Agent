# System Dependency Platform

A dependency intelligence application for exploring system relationships,
investigating impact, asking evidence-grounded AI questions, and retaining
reviewed operational knowledge. The project is evolving toward a broader
observability platform.

This is the overall README for the repository. Start here for the current app,
source layout, and local development. Use the [documentation index](docs/index.md)
for technical chapters and the [handover handbook](handover/README.md) for
company deployment and operations.

## Note to team
Hi everyone, I’ve tried to make the documentation clear and easy to follow. Please bear with me if anything is unclear, and feel free to ask questions.

I’ve added AGENTS.md files throughout the repository to help coding agents navigate the codebase and understand the context of each folder.

OpenCode is the coding agent available in HTX NGINe Coder. I’ve also included a skill for it, which you’re welcome to use(can look at
the readme to understand what it does or can just ask the agent to explain it).

I’ll share the personal version of the repository from my laptop as well, so you can work with it locally using agents such as Codex or Claude Code.

Please try to use an AI agent to explore and understand what this code base is doing as there is a lot of files might take a while to
manually look through

## Important pointers

It took me a while to get my NGINe Coder and GitLab accounts, so you may want
to apply early. If access is holding things up, you can ask DD Sam to help
expedite the requests.

The repository should have what you need to get started. I haven't set up
CI/CD or production yet, as those require separate applications and approvals.
I'm not familiar with the full process, so please check with the relevant
team on the next steps.

When applying for API access, please list all the models you need in the same
request. An API key only gives you access to the approved models, rather than
every model available. The token budgets I've configured are working estimates,
not confirmed platform limits, so you can request a higher allocation if needed.

The OpenCode API key requires a separate application. Getting that access took
some time, which is why I initially used my personal coding agent with
placeholder APIs and no HTX data.

One thing to keep in mind: `/home/coder` is the persistent folder in our
workspace. Unless a path is backed by an explicitly configured persistent
volume, please treat anything outside it as temporary, as it may be cleared
after a workspace refresh.

We're currently very short on persistent storage, so I had to install Docling
under `/tmp`. You may need to restore it after refreshing the workspace;
the steps are in the [Docling recovery guide](handover/setup-instructions/04-docling-installation-and-recovery.md).
Uploaded documents and database records are stored separately in persistent volumes.

There also isn't enough room to keep both old and new container images during
a rebuild, so we currently need to remove the old application images first.
Please follow the [rebuild and storage guide](handover/code-changes.md#1-rebuild-after-code-changes-including-when-disk-space-is-limited)
and keep the database and upload volumes when doing this.

Please request more persistent storage for `/home/coder` from the NGINe team.
That would give us room for Docling, our data, and future image rebuilds without
having to keep working around the space limit. Extra `/tmp` space alone won't
solve the persistent storage shortage.

## Current capabilities

- **Dependency workspace:** visualize and inspect systems with Cytoscape,
  create systems, highlight downstream impact, and investigate possible
  upstream causes.
- **CSV import:** preview systems and dependencies, resolve names, surface
  row-level validation issues, then explicitly apply validated changes.
- **AI investigation:** read-only graph chat orchestrated by LangGraph with
  approved LangChain tools, saved conversations, evidence references, and
  graph actions such as selection and highlighting.
- **Operational memory:** review proposed memories, retain durable records in
  Postgres, and retrieve relevant history with backend-owned embeddings and
  pgvector. Historical memory does not establish current graph state or cause.
- **Uploaded evidence:** preview uploads, convert documents with Docling,
  process them asynchronously, and search cited passages. Lightweight native
  extraction provides a fallback for supported formats.
- **Document review:** review document types and optional source-backed
  incident fields or passage summaries before saving accepted proposals.
  Original passages and citation provenance remain available.
- **Search:** OpenSearch provides hybrid keyword/vector retrieval when
  configured, including parent/child passage context and a rebuildable active
  memory projection. Postgres owns durable records and supplies fallback search.
- **Integrations and evaluation:** a Telegram adapter uses the same backend
  services; the document-retrieval evaluator measures retrieval quality and
  supports reviewed or optional AI precision scoring.

## Architecture and data ownership

```text
React / TypeScript / Cytoscape
              |
          FastAPI API <--- Telegram adapter
              |
      Services and repositories
              |-- Neo4j: dependency graph
              |-- Postgres + pgvector: sessions, memory, evidence, jobs, audit
              |-- OpenSearch: rebuildable evidence and memory search indexes
              |-- LangGraph / LangChain: approved AI tools and verification

Memory worker   -> asynchronous memory jobs
Evidence worker -> document conversion, chunking, embeddings, indexing
Docling service -> document conversion and OCR
```

Neo4j stores `System` nodes identified by stable `systemId` values and directed
`AFFECTS` relationships. An edge from A to B means B may be affected when A
fails or changes. `propagate` controls traversal beyond a direct dependency;
see the [graph schema](docs/graph-schema.md).

The browser calls backend APIs. Models select approved typed tools; backend
code constructs and executes database queries. Graph chat is read-only; system
creation and CSV apply are separate explicit application actions.

Postgres is authoritative for memory lifecycle, review status, uploaded-source
metadata, sessions, and audit. OpenSearch indexes can be rebuilt from those
records. Uploaded files and prepared conversion artifacts also require the
shared evidence storage volume.

## Repository map

| Path | Purpose |
| --- | --- |
| `backend/app/api/` | FastAPI HTTP routes |
| `backend/app/services/` | Graph, chat, AI, memory, evidence, import, and channel services |
| `backend/app/repositories/` | Neo4j and Postgres persistence and query construction |
| `backend/app/core/` | Settings and connection helpers |
| `backend/app/memory_worker.py`, `backend/app/evidence_worker.py` | Background worker entry points |
| `backend/app/evaluation_test/` | Retrieval evaluation tooling |
| `backend/migrations/`, `backend/tests/` | Database schemas, upgrade scripts, and pytest coverage |
| `frontend/src/api/` | Backend API clients |
| `frontend/src/components/`, `frontend/src/hooks/` | React UI and data/state coordination |
| `frontend/src/graph/` | Cytoscape data, styling, inspection, and graph actions |
| `docs/` | Current behavior, architecture, data contracts, and roadmap |
| `handover/` | Setup, operations, recovery, and colleague-facing guides |
| `company-context/` | Company context, source provenance, transfer ledger, and archives |
| `company-context/company_code/` | Separate company source reference snapshot |
| `compose.yaml` | Local API, frontend, workers, and Docling services |
| `AGENTS.md`, `.codex/skills/` | Repository guidance and Codex workflows |

The editable local application lives in top-level `backend/` and `frontend/`.
For company work, start at the [company context hub](company-context/README.md)
and verify source provenance and the live checkout before selecting transfers.
Generated output, temporary files, and historical packages are not the main
application source. See [structure.md](structure.md) for request-flow chapters.

## Local setup

Use the [ordered local development guide](handover/setup-instructions/08-local-development.md)
for a fresh installation, including isolated databases and host/container
networking. The commands below summarize startup with databases already
available.

### Container prerequisites and configuration

- Docker Desktop with Linux containers and Docker Compose for container startup.
- Reachable Neo4j and Postgres with pgvector, initialized for this application.
- Compatible model credentials for AI chat, embeddings, and document enrichment.
  Graph browsing and CSV import can be tested without AI configuration.

The containers still need database addresses, model credentials, and other
runtime settings. Compose reads these from `backend/.env`. Keep the existing
file if the environment is already configured; this step is only for a fresh
checkout without that file:

```powershell
if (-not (Test-Path -LiteralPath backend/.env)) {
    Copy-Item -LiteralPath backend/.env.example -Destination backend/.env
}
```

Keep private configuration out of Git. Configure these groups in `backend/.env`:

| Settings | Purpose |
| --- | --- |
| `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD` | Graph database connection |
| `POSTGRES_DSN` | Application Postgres connection |
| `AI_AGENT`, `AI_AGENT_API_KEY`, `AI_AGENT_BASE_URL` | OpenAI-compatible tool-selection agent |
| `AI_MODEL_NAME`, `AI_MODEL_API_KEY`, `AI_VERIFIER_MODEL` | Answer writer and verifier |
| `AI_EMBEDDING_MODEL`, `AI_EMBEDDING_DIMENSIONS` | Embedding model and stored-vector contract |
| `EVIDENCE_SEARCH_BACKEND`, `OPENSEARCH_*` | Optional primary search backend; `postgres` selects the fallback explicitly |
| `EVIDENCE_CONVERSION_ENGINE`, `DOCLING_URL` | Conversion engine and service connection |
| `EVIDENCE_UPLOAD_DIR` | Evidence storage path inside the application containers |
| `TELEGRAM_BOT_TOKEN` | Optional Telegram integration |

The local text and embedding clients use Google GenAI; the agent client is
OpenAI-compatible. The example configuration lists a Qwen embedding model,
but that setting alone does not make the local Google client use a company
gateway. Confirm a supported model produces the required vector dimensions
before ingestion. The current fresh schemas use `halfvec(2560)`. See the
[local AI readiness guidance](handover/setup-instructions/08-local-development.md#6-match-local-ai-clients-models-and-embedding-dimensions)
for the existing compatibility limitation and supported setup choices.

### Database initialization

`compose.yaml` does not provision Neo4j, Postgres, or OpenSearch. Use existing
services or follow the local guide's isolated-database extension. For a fresh local database, follow the
[container-based initialization steps](handover/setup-instructions/08-local-development.md#4-start-only-the-local-databases-and-initialize-schema).
Those commands run the SQL client inside the Postgres container and apply the
memory schema before the evidence schema.

For an existing database, back up and inspect its schema, then apply only the
required upgrades. The [migration map](backend/migrations/README.md) covers
Docling preparation, parent passages, graph normalization, and embedding
migration. Rebuilding an application image does not apply database migrations.

### Container startup

From the repository root, after database and configuration setup:

```powershell
docker compose up -d --build
docker compose ps
docker compose logs --tail=100 backend memory-worker evidence-worker docling frontend
```

If using the local guide's Compose extension, include its `-f` arguments in
every Compose command.

- [Application](http://localhost:8080)
- [API health](http://localhost:8000/health)
- [Interactive API documentation](http://localhost:8000/docs)

The health endpoint checks that the API process responds. Verify database,
model, conversion, and search operations separately before treating all
features as ready.

The API and both workers share one backend image and the `evidence_uploads`
volume. Docling runs in its own pinned CPU image with bundled models. Its
port is available within the Compose network, without a published host port.

## Verification and routine operations

Check container status, API health, and representative graph, upload, and search
flows after startup. See the [verification guide](handover/quality/testing-and-search-evaluation.md)
for detailed checks.

For retrieval quality checks, use the
[document evaluator guide](backend/app/evaluation_test/evidence_rag/README.md).

Routine container lifecycle commands, from the repository root:

```powershell
docker compose stop
docker compose start
docker compose logs -f
```

After backend source changes, rebuild and replace all three image consumers:

```powershell
docker compose build backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
```

For frontend changes, run `docker compose up -d --build frontend`. Preserve
named volumes during routine rebuilds and shutdowns. Use the
[code changes and recovery guide](handover/code-changes.md) for backfills,
search repair, database upgrades, and deliberate data resets.

## Company deployment and roadmap

The company Linux/Coder environment has separate provider, certificate,
registry, container, and database requirements. Start at the
[company setup index](handover/setup-instructions/README.md), then use
[initial setup](handover/initial-setup.md) or
[updates and recovery](handover/code-changes.md).

Uploaded-evidence search, memory projection, and document review are implemented
locally. Kubernetes discovery, broader incident/ticket/log ingestion,
Prometheus/Loki integration, automated detection, and richer observability
remain [roadmap work](docs/future-architecture.md).

## Further reading

| Topic | Guide |
| --- | --- |
| All documentation | [Documentation index](docs/index.md) |
| Current request flow and source structure | [Structure router](structure.md) |
| AI tools, verification, and memory | [AI architecture](docs/ai-agent-architecture.md) |
| Storage ownership and schemas | [Database documentation](docs/database.md) |
| Dependency direction and CSV contract | [Graph schema](docs/graph-schema.md) |
| Document conversion | [Docling guide](docs/app/docling-trial.md) |
| Document subtype and proposal review | [Document review](docs/app/document-review.md) |
| Search setup and backfills | [OpenSearch guide](docs/app/opensearch-trial.md) |
| Parent/child evidence context | [Passage retrieval](docs/app/parent-child-chunks.md) |
| Company provenance and transfers | [Company context hub](company-context/README.md) |
| Colleague onboarding and operations | [Handover handbook](handover/README.md) |
