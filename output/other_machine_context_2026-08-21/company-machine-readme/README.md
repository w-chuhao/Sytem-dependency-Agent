# System Dependency Platform

Company Coder deployment README for the project workspace at
`/home/coder/projects/cs-innovation`.

This is the company-machine version of the project README. It describes the
same dependency graph, evidence, memory, and read-only AI investigation
application, but uses the company Coder runtime, Podman-compatible Compose,
provider-neutral AI clients, and 1024-dimensional embeddings.

## What it does

- Visualizes `System` nodes and directed `AFFECTS` relationships.
- Finds downstream impact and possible upstream root causes.
- Imports dependency CSV data through a preview-first, explicit-apply flow.
- Provides read-only LangGraph AI chat using approved backend tools.
- Stores durable, reviewed long-term memory and recalls prior incidents.
- Supports evidence upload, asynchronous extraction/indexing, cited search,
  and reviewable memory drafts.
- Runs the same backend services for the web UI and chat-ops integrations.

## Architecture

```text
Vite UI -> FastAPI -> Neo4j       (dependency graph truth)
                    -> Postgres  (sessions, memory, evidence, audit)
                    -> AI tools  (bounded LangGraph workflow)
```

Neo4j and current graph-tool results are the source of current dependency
truth. Recalled memory can support an explicitly historical incident statement
only when the retrieved memory directly supports that fact; it is not proof of
a current outage, current cause, current impact, or current topology.

## Repository layout

```text
backend/   FastAPI app, services, repositories, migrations, and tests
frontend/  Vite/React graph workspace and chat/import UI
compose.yaml
           Company Compose definition, run through Podman compatibility
```

## Prerequisites

- A provisioned Coder workspace with the repository at
  `/home/coder/projects/cs-innovation`.
- Rootless Podman and the company `docker compose` compatibility command.
- Access to the company Nexus package/image proxy and configured internal CA.
- A configured company `backend/.env`; keep it private and do not copy it from
  another machine.
- Company Postgres, Neo4j, and model gateway access.

## Coder terminal setup

Run this from the Coder terminal setup/startup script before any Podman or
Compose command. It belongs to Coder workspace setup, not a Dockerfile or
`compose.yaml`, because it prepares the Coder user's rootless-Podman runtime.

```bash
if [ -z "${XDG_RUNTIME_DIR:-}" ]; then
  echo "XDG_RUNTIME_DIR is not set; rootless Podman cannot initialize safely." >&2
  exit 1
fi

install -d -m 700 \
  "$XDG_RUNTIME_DIR" \
  "$XDG_RUNTIME_DIR/libpod" \
  "$XDG_RUNTIME_DIR/libpod/tmp" \
  "$XDG_RUNTIME_DIR/containers"
```

Each Coder user/session needs its own runtime directory. Do not point multiple
users at a shared directory.

## Configure the company environment

Keep the existing provider-neutral AI client and the company Docker/TLS setup.
The company `backend/.env` must retain values compatible with the live model
gateway:

```env
AI_MODEL_API_KEY=...
AI_MODEL_BASE_URL=...
AI_MODEL_NAME=...             # existing Qwen route
AI_VERIFIER_MODEL=...         # existing GPT-OSS route
AI_REQUEST_TIMEOUT_SECONDS=90
AI_EMBEDDING_MODEL=mxbai-embed
AI_EMBEDDING_DIMENSIONS=1024
```

Do not copy the local environment file, local model client, or local
768-dimensional migration. Keep TLS verification and the existing internal CA
configuration enabled.

## First start: build or obtain images, then start services

From the company workspace:

```bash
cd /home/coder/projects/cs-innovation
docker compose config --services
docker compose up -d --build --force-recreate
docker compose ps
docker compose logs --tail=100 backend memory-worker frontend
```

`docker compose up -d --build --force-recreate` builds the repository's local
application images and starts the services. The company Compose wrapper uses
Podman; this is the normal equivalent of obtaining/building the images and
starting the stack.

If a Podman cleanup removed the locally-built infrastructure images and Compose
tries to pull `localhost/system-dependency-postgres:local` or the local Neo4j
image, rebuild those images before starting again:

```bash
docker compose build --no-cache postgres neo4j
docker compose up -d --force-recreate
```

Do not use `-v`, `docker compose down -v`, volume pruning, or a Podman reset as
part of normal setup. Those operations can remove the durable Postgres, Neo4j,
and evidence-upload data.

## Normal deployment commands

Check service state and recent logs:

```bash
docker compose ps
docker compose logs --tail=100 backend memory-worker frontend
```

For a backend, memory-worker, or verifier source change, rebuild the shared
backend image and replace both consumers:

```bash
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
docker compose ps
docker compose logs --tail=100 backend memory-worker
```

For a frontend-only change:

```bash
docker compose build --no-cache frontend
docker compose up -d --force-recreate --no-deps frontend
docker compose logs --tail=100 frontend
```

The shared `evidence_uploads` volume must be mounted at
`/app/data/evidence_uploads` in both `backend` and `memory-worker`.

## Database schema

Before applying SQL, inspect the live schema. Do not rerun migrations blindly
on a populated company database.

```bash
docker exec postgres psql -U postgres -d postgres -c "\dt"
docker exec postgres psql -U postgres -d postgres -c "SELECT extname FROM pg_extension WHERE extname = 'vector';"
```

For a new company database, use the two 1024-vector schema scripts from the
base company evidence/memory bundle, in this order:

```bash
docker exec -i postgres psql -U postgres -d postgres < \
  /path/to/evidence_memory_upgrade/backend/migrations/company_backend_memory_schema_1024.sql
docker exec -i postgres psql -U postgres -d postgres < \
  /path/to/evidence_memory_upgrade/backend/migrations/company_frontend_evidence_schema_1024.sql
```

Confirm the live Compose user/database names before running these commands. Do
not use the local `006_align_evidence_embeddings_768.sql` file in this
environment.

## Optional legacy Neo4j normalization

You do not need the Neo4j graph-schema script for a fresh graph populated only
through the current CSV importer. CSV import already writes the current
`systemId`, `name`, `normalizedName`, `systemType`, `protocol`, and `propagate`
fields.

Use the script only when migrating older graph records with missing canonical
names/types or deprecated properties. It removes legacy node and edge fields,
so always audit before applying:

```bash
python backend/scripts/migrate_simplified_graph_schema.py
python backend/scripts/migrate_simplified_graph_schema.py --apply
```

Use `--apply` only when the audit reports it is safe and the legacy-property
cleanup is intended.

## Company overlays

Apply the base evidence/memory transfer before additive overlays:

```text
company_final_ai_mxbai_evidence_memory_upgrade_2026-08-26/
```

The historical-memory verifier overlay is:

```text
output/transfers/company_historical_memory_verifier_code_overlay_2026-08-31.zip
```

Compare supplied files with the company checkout before copying. Preserve the
company AI client, `.env`, Dockerfiles, Compose configuration, certificates,
and company-specific schema files.

## Verification

```bash
curl -fsS http://127.0.0.1:8000/health
docker compose exec -T backend python -c "from app.services.graph import GraphChatAnswerVerifier; print('backend imports: OK')"
python -m pytest backend/tests/test_long_term_memory.py -q
python -m pytest backend/tests/test_graph_chat_service.py -k historical_memory_evidence -q
```

Run the pytest commands from the checkout when its test dependencies are
available. For the web UI, use the Coder-forwarded frontend port and
hard-refresh after a frontend rebuild. The backend health endpoint is available
on port 8000 and the frontend normally runs on port 8080 in this deployment.

## Safety rules

- Never expose API keys, passwords, connection strings, or CA certificate
  content in logs, commits, or transfer files.
- Keep the company AI client provider-neutral and retain the existing model
  routing configuration.
- Use the company Nexus proxy and existing TLS setup for Docker builds.
- Preserve named volumes during routine rebuilds.
