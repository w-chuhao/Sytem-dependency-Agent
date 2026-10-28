# Initial setup

Use this for the first installation on a company Coder workspace. Follow the
[ordered setup guide](../../setup-instructions/README.md) for source authority,
CA/Nexus setup, private settings, retained-volume inspection, PostgreSQL 18,
and functional acceptance. The local Windows stack has a separate
[development setup](../../setup-instructions/08-local-development.md).

## 1. Identify the checkout and stores

From the actual company checkout root:

```sh
pwd
git status --short
podman ps -a
podman volume ls
```

Inspect the four named Postgres, Neo4j and evidence-upload volumes in
[company database setup](../../setup-instructions/03-company-containers-and-databases.md).
If a retained store is missing, find it or restore a verified backup. Do not
create a new same-name empty volume as a substitute, use `down -v`, or prune
volumes.

## 2. Prepare Docling and the OpenSearch CA

The company converter runs on the host with disposable software under `/tmp`.
Start it before Compose reads its generated `runtime.env`:

```sh
bash scripts/company/docling-runtime.sh start
bash scripts/company/docling-runtime.sh status
bash scripts/company/docling-runtime.sh smoke
```

For PDF/OCR, install approved model assets with
`bash scripts/company/docling-runtime.sh models /path/to/approved/models`
and verify `pdfReady=true`. See [Docling setup](../../setup-instructions/04-temporary-docling.md).
Prepare the OpenSearch regular-file CA and TLS configuration using
[OpenSearch setup](../../setup-instructions/05-opensearch.md) before app
consumers start. After Docling has generated `runtime.env`, validate Compose:

```sh
docker compose config >/dev/null
```

## 3. Apply only the necessary schema

All current SQL and migration helpers are grouped under `backend/migrations/`
in each source tree. For an approved **genuinely empty test database**, apply
the matched company files in order after PostgreSQL is ready. The retained
PostgreSQL 18 branch needs its read-only cluster check first; use the
[database setup procedure](../../setup-instructions/03-company-containers-and-databases.md)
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
existing evidence schema needs the pre-v6 preparation columns/statuses. Apply
`backend/migrations/20261014_evidence_chunk_parents.sql` only if parent
passages are missing, then preview/apply its data backfill:

```sh
docker compose exec -T backend python -m app.services.evidence.parent_backfill
docker compose exec -T backend python -m app.services.evidence.parent_backfill --apply
```

The local fresh evidence schema already includes Docling preparation and
parent support. The company snapshot lacks the parent SQL file; obtain the
reviewed matching overlay. See [Postgres migration boundaries](../../data/postgres.md).

## 4. Build, start, and populate search

The backend and both workers share one image; frontend has a separate build.
Start OpenSearch, obtain its regular-file CA using the linked OpenSearch guide,
then start app consumers in order. Check database/search readiness between
steps:

```sh
docker compose build backend frontend
docker compose up -d --no-deps opensearch
docker compose up -d --no-deps backend
curl --fail http://127.0.0.1:8000/health
docker compose up -d --no-deps memory-worker
docker compose up -d --no-deps evidence-worker
docker compose up -d --no-deps frontend
```

If this checkout has no OpenSearch service yet, install its reviewed overlay
first. After backend and OpenSearch are healthy, preview then apply projection
backfills only if existing authoritative records need indexing:

```sh
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill --apply
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill --apply
```

Evidence backfill needs R22; memory backfill needs R23 and the R24 import-cycle
fix or equivalent merged code. These commands do not restore missing Postgres
rows or reprocess originals. Check active counts, configured index names,
direct scoped search and backend diagnostics using the
[OpenSearch guide](../../setup-instructions/05-opensearch.md).
