# Initial setup

## Quick command guide

Run these from the verified company checkout root, in the order described below.
The [future changes guide](future-changes.md) covers updates after installation.

| When | Concrete example | Main commands |
| --- | --- | --- |
| Before setup | A new Coder workspace has the project checkout, but you do not yet know whether its old database volumes are attached. | `pwd`, `git status --short`, `podman ps -a`, `podman volume ls` |
| Prepare document conversion | The converter is stopped after the workspace was created, so document uploads would fail. | `bash scripts/company/docling-runtime.sh start`, `status`, `smoke` |
| Start databases | The retained Postgres and Neo4j volumes are verified, but their containers are not running. | Build and start `postgres` and `neo4j`, then check Postgres readiness. |
| Empty test database only | You deliberately created a separate empty test database and confirmed it has no application tables. | Apply backend/memory SQL, then evidence SQL with the `podman exec -i postgres psql` commands below. |
| Existing database needs an upgrade | The retained evidence database is missing the parent-passage table, but already contains uploaded documents. | Review the matching SQL migration, then preview and apply `parent_backfill` if needed. |
| Start the app | Databases, Docling and the OpenSearch CA are ready, but the API and UI have not been started. | Build `backend` and `frontend`, then start search, backend, workers and frontend in order. |
| Existing records need search indexes | Uploaded document rows and reviewed memories exist in Postgres, but a new OpenSearch index has no results. | Preview then apply the evidence and memory `opensearch_backfill` commands. |

Use this for the first installation on a company Coder workspace. Follow the
[ordered setup guide](setup-instructions/README.md) for source authority,
CA/Nexus setup, private settings, retained-volume inspection, PostgreSQL 18,
and functional acceptance. The local Windows stack has a separate
[development setup](setup-instructions/08-local-development.md).

## 1. Identify the checkout and stores

From the actual company checkout root:

For example, do this immediately after receiving the checkout, before deciding
whether its named volumes contain data that must be retained.

```sh
pwd
git status --short
podman ps -a
podman volume ls
```

Inspect the four named Postgres, Neo4j and evidence-upload volumes in
[company database setup](setup-instructions/03-company-containers-and-databases.md).
If a retained store is missing, find it or restore a verified backup. Do not
create a new same-name empty volume as a substitute, use `down -v`, or prune
volumes.

## 2. Prepare Docling and the OpenSearch CA

The company converter runs on the host with disposable software under `/tmp`.
Start it before Compose reads its generated `runtime.env`:

For example, a fresh workspace may have the persistent project files but no
running converter process yet.

```sh
bash scripts/company/docling-runtime.sh start
bash scripts/company/docling-runtime.sh status
bash scripts/company/docling-runtime.sh smoke
```

For example, if a scanned PDF cannot be processed and `status` reports
`pdfReady=false`, install the approved PDF/OCR model assets with
`bash scripts/company/docling-runtime.sh models /path/to/approved/models`
and verify `pdfReady=true`. See [Docling setup](setup-instructions/04-temporary-docling.md).
Prepare the OpenSearch regular-file CA and TLS configuration using
[OpenSearch setup](setup-instructions/05-opensearch.md) before app
consumers start. For example, a newly supplied OpenSearch certificate must be
installed as the expected regular file before backend search can connect.
After Docling has generated `runtime.env`, validate Compose:

```sh
docker compose config >/dev/null
```

## 3. Apply only the necessary schema

All current SQL and migration helpers are grouped under `backend/migrations/`
in each source tree. For an approved **genuinely empty test database**, apply
the matched company files in order after PostgreSQL is ready. The retained
PostgreSQL 18 branch needs its read-only cluster check first; use the
[database setup procedure](setup-instructions/03-company-containers-and-databases.md)
to distinguish that path from an empty test volume. The company PostgreSQL
wrapper refuses an empty store: complete that guide's explicit fresh-test
bootstrap before ordinary `compose up`. Once the selected retained or fresh
path is ready, build and start the database services:

```sh
docker compose build postgres neo4j
docker compose up -d --no-deps postgres neo4j
podman exec postgres pg_isready -p 5434 -U postgres -d postgres
```

For the approved empty test database only:

For example, apply these only to a separate test Postgres volume created for a
new trial. A retained production volume with existing rows is not empty.

```sh
podman exec -i postgres psql -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 \
  < backend/migrations/company_backend_memory_schema_2560.sql
podman exec -i postgres psql -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 \
  < backend/migrations/company_frontend_evidence_schema_2560.sql
```

The first file owns backend sessions/memory; the second owns evidence. The
historical word `frontend` in its filename does not mean a frontend SQL step.
Frontend has no database migration.

For a retained database, inspect the applied schema and take an approved
backup. Apply `backend/migrations/20261008_docling_preparation.sql` only if the
existing evidence schema lacks the document-preparation columns/statuses. Apply
`backend/migrations/20261014_evidence_chunk_parents.sql` only if parent
passages are missing, then preview/apply its data backfill:

For example, if old uploads are present but the parent-passage table is absent,
apply the reviewed SQL first. Once backend is running in section 4, preview
how many records need backfilling and then apply if the preview is correct.

```sh
docker compose exec -T backend python -m app.services.evidence.parent_backfill
docker compose exec -T backend python -m app.services.evidence.parent_backfill --apply
```

The fresh evidence schema already includes document preparation and parent
support, so these upgrades are for older retained databases. See
[Postgres migration boundaries](data/postgres.md).

## 4. Build, start, and populate search

The backend and both workers share one image; frontend has a separate build.
Start OpenSearch, obtain its regular-file CA using the linked OpenSearch guide,
then start app consumers in order. Check database/search readiness between
steps. For example, do this after Postgres and Neo4j respond to health checks
and the converter smoke test passes, while the API and UI are still stopped:

```sh
docker compose build backend frontend
docker compose up -d --no-deps opensearch
docker compose up -d --no-deps backend
curl --fail http://127.0.0.1:8000/health
docker compose up -d --no-deps memory-worker
docker compose up -d --no-deps evidence-worker
docker compose up -d --no-deps frontend
```

After backend and OpenSearch are healthy, preview then apply projection
backfills only if existing authoritative records need indexing. For example,
use them when Postgres already has uploaded documents or reviewed memories but
the corresponding new OpenSearch indexes are empty:

```sh
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill --apply
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill --apply
```

These commands do not restore missing Postgres rows or reprocess originals.
Check active counts, configured index names,
direct scoped search and backend diagnostics using the
[OpenSearch guide](setup-instructions/05-opensearch.md).
