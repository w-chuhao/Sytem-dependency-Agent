# Future changes and recovery

Run these from the verified company checkout root. Confirm the live source,
private settings, mounted volumes and running image identities first. The
[initial setup guide](../initial-setup/README.md) covers new workspaces.
Company `docker compose` delegates to Podman Compose 1.0.6; recreate app
consumers individually when loading a new image.

## 1. Code changes with limited disk

For frontend-only changes:

```sh
docker compose build frontend
docker compose up -d --force-recreate --no-deps frontend
```

For backend or worker Python, build the shared image once and recreate all
three consumers:

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
curl --fail http://127.0.0.1:8000/health
```

`--no-cache` follows transfers that require a fresh build; it **does not**
remove old images or save space. When disk cannot hold old and new images,
use this **project-scoped full container/image reset** after verifying the
Compose project identity, mounts and image ownership. It removes this project's
containers and its four locally built image tags. Named database/upload
volumes remain. The Nexus OpenSearch image may be shared and is not included.

```sh
docker compose config >/dev/null
podman ps -a
podman images
podman volume ls
docker compose down
podman rmi localhost/system-dependency-backend:local \
  localhost/system-dependency-frontend:local \
  localhost/system-dependency-postgres:local \
  localhost/system-dependency-neo4j-direct:5.26.12
docker compose build postgres neo4j backend frontend
```

`podman rmi` without force refuses images used by other containers. Inspect an
OpenSearch image's exact identity and other consumers before removing it
separately. Do not substitute `podman rmi -a`, `podman image prune -a`,
`down -v`, volume prune or `podman system reset`; those can affect other
workloads or erase retained data. After rebuilding, follow the
[ordered restart](../../setup-instructions/07-recovery-and-maintenance.md#ordinary-workspace-restart),
then verify mounts, image identities, health and one feature request.

An env-only change needs recreation of affected stateless consumers, not an
image build. An SQL change needs a reviewed backup and migration; rebuilding
cannot create missing tables. The historical
`bash scripts/company/docling-deploy.sh --reclaim-app-images` helper has
identity/mount guards but also applies the v6 migration; it is **not** a
general-purpose code update command.

## 2. RAG pipeline, Docling or OpenSearch changes

| Change | What to run |
| --- | --- |
| Backend extraction/chunking/embedding code | Deploy shared backend image, recreate its three consumers, then preview R30 refresh for stored sources |
| Docling runtime Python source | `stop`, then `start` and `smoke`; recreate app consumers if generated token/settings changed |
| Docling dependency or approved models | Review lock and free space; use `rebuild` or `models APPROVED_PATH`, then verify readiness |
| Document OpenSearch projection missing/stale | R30 `--reindex` if installed; otherwise evidence backfill |
| Memory OpenSearch projection missing/stale | Memory backfill; R30 does not touch it |
| Embedding model/dimension changed | Reviewed Postgres schema and re-embedding plan first; R30 does not migrate dimensions |

After installing [R30](../../../output/transfers/company_evidence_rag_refresh_r30_2026-10-27/README.md)
over its R29/company baseline, wait for imports and memory promotions to finish.
Preview all sources, trial one active child UUID, then apply broadly after
checking citations and direct search:

```sh
docker compose exec -T backend python -m app.rag_refresh --dry-run
docker compose exec -T backend python -m app.rag_refresh --source-id SOURCE_UUID --dry-run
docker compose exec -T backend python -m app.rag_refresh --source-id SOURCE_UUID --apply
docker compose exec -T backend python -m app.rag_refresh --apply
```

Add `--scope-id YOUR_SCOPE` outside `default-team`. A first apply establishes
version tracking and may call Docling on retained originals. Later unchanged
completed sources skip. Changed chunks with durable citations or ambiguous
mixed-section boundaries block that source. If projection fails after the
Postgres commit, rerun the same command; prior preparation is cached. Routine
refresh runs need no container restart or re-upload.

For document index repair without conversion or embedding:

```sh
docker compose exec -T backend python -m app.rag_refresh --reindex --dry-run
docker compose exec -T backend python -m app.rag_refresh --reindex --apply
```

Without R30, preview/apply the existing evidence projection backfill:

```sh
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill --apply
```

For the separate memory index:

```sh
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill --apply
```

Backfills project existing Postgres text/vectors; they do not re-extract or
re-embed. Verify scoped retrieval, citations and `searchBackend` diagnostics.
See the [R30 runbook](../../company/operations.md#stored-document-refresh-r30)
and [OpenSearch backfill guide](../../../docs/app/opensearch-trial.md#backfill-reingestion-and-postgres-repair).

## 3. Workspace refresh: restore Docling

If `/tmp` was cleared but the persistent checkout, Podman store and named
volumes remain, restore the company host converter **before** app consumers:

```sh
bash scripts/company/docling-runtime.sh start
bash scripts/company/docling-runtime.sh status
bash scripts/company/docling-runtime.sh smoke
```

`start` reinstalls pinned dependencies under `/tmp` when needed and reuses
private persistent runtime records. It does not clear uploads or databases.
If PDF/OCR weights were also lost, restore approved model files:

```sh
bash scripts/company/docling-runtime.sh models /path/to/approved/models
bash scripts/company/docling-runtime.sh status
```

Check `pdfReady=true`, then start retained database/search services, backend,
workers and frontend in the [workspace restart order](../../setup-instructions/07-recovery-and-maintenance.md#ordinary-workspace-restart).
If the Docling token/settings file was regenerated, recreate app consumers to
load it. Missing Podman volumes need an approved restore, not this converter
procedure. `rebuild` retains an old temporary tree and needs additional disk;
it is not routine recovery.

## Deliberate data clearing and graph migration

These are separate from code updates and RAG repair. Stop writes and verify
the target and backup first:

- Local Postgres rows only:
  `psql -v ON_ERROR_STOP=1 "$POSTGRES_DSN" -f backend/migrations/clear_postgres_tables.sql`
  (PowerShell: `$env:POSTGRES_DSN`). The SQL uses `CASCADE`, retains schema and
  does not remove upload files.
- Historical company retained-store rebuild **and** Postgres/Neo4j clearing:
  run `bash scripts/company/fresh-setup.sh --check` separately before
  `bash scripts/company/fresh-setup.sh --clear-databases`. Interrupted clearing
  retains its original intent on retry. This is not routine startup.
- Neo4j only: open interactive Cypher Shell with
  `podman exec -it neo4j cypher-shell -a bolt://127.0.0.1:7687 -u neo4j -d neo4j`.
  Count with `MATCH (n) RETURN count(n) AS nodes;`, then repeat
  `MATCH (n) WITH n LIMIT 5000 DETACH DELETE n RETURN count(*) AS deleted;`
  until zero. Recount and `:exit`. This keeps the volume/schema but leaves
  Postgres references untouched; coordinate reimport or restore.
- Neo4j schema normalization: run
  `python backend/migrations/migrate_simplified_graph_schema.py` for an audit,
  then `--apply` only after confirming the live company branch does not need
  legacy protocol fields. See [graph rules](../../data/neo4j.md).

The Qwen3 re-embedding helper is
`python backend/migrations/reembed_qwen3_embedding_4b.py --table TABLE`.
It is a deliberate data migration after model/schema compatibility review,
not a response to an OpenSearch outage.
