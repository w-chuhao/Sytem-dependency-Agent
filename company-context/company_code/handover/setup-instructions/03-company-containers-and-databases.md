# 03. Build company images and prepare existing or empty test databases

[Setup index](README.md) | [Docling prerequisite](04-docling-installation-and-recovery.md) | [Next: OpenSearch](05-opensearch.md)

## 1. Prepare configuration and Docling before using Compose

Check the verified company source, approved Dockerfiles/CA, private env files and benchmark bind source from chapters 01-02. **Before any Compose build/start, complete chapter 04's `start` and `smoke` steps** so the generated `runtime.env` referenced by Compose exists. This installs the converter only and does not depend on the application databases.

The company application has seven services: postgres, neo4j, opensearch, backend, memory-worker, evidence-worker and frontend. It has no Compose Docling service. Use the single main `compose.yaml`; older `compose.docling.yaml` workflows are superseded.

```sh
docker compose config >/dev/null
podman ps -a
podman volume ls
```

Do not start all services yet: OpenSearch's CA must be copied before backend/worker containers mount it.

## 2. Choose existing data volumes or isolated empty test volumes

**Retained-data path is the default for company handover.** Inspect these exact names:

```sh
podman volume inspect cs-innovation_htx-postgres-data --format '{{.Name}} {{.Mountpoint}}'
podman volume inspect cs-innovation_htx-neo4j-data --format '{{.Name}} {{.Mountpoint}}'
podman volume inspect cs-innovation_htx-neo4j-logs --format '{{.Name}} {{.Mountpoint}}'
podman volume inspect cs-innovation_evidence_uploads --format '{{.Name}} {{.Mountpoint}}'
```

If a required retained store is missing, stop and locate the original storage or restore a verified backup. A new same-name empty volume does not recover it. Keep existing passwords. `cs-innovation_opensearch-data` is added in chapter 05; it is rebuildable but must not be deleted casually.

Only for a **separate, intentionally new empty company test workspace**, confirm no retained application is expected and create the four missing volumes:

```sh
podman volume create cs-innovation_htx-postgres-data
podman volume create cs-innovation_htx-neo4j-data
podman volume create cs-innovation_htx-neo4j-logs
podman volume create cs-innovation_evidence_uploads
```

These commands are not part of resuming a retained installation. Separate workspaces/Podman stores avoid collisions with the company's exact fixed container/volume names. Do not initialize test databases under those names on the existing shared host.

## 3. Build the approved database and application images

With the company CA build argument exported and approved Nexus configuration present:

```sh
docker compose build postgres neo4j backend frontend
```

Backend and both workers use `localhost/system-dependency-backend:local`; there is no separate worker Dockerfile. PostgreSQL uses the Nexus pgvector `0.8.6-pg18-bookworm` base; Neo4j uses the company's direct-Java `5.26.12` image. Resolve missing Nexus tags, TLS, quota or wheel failures at their source. Do not substitute a PostgreSQL major version to make a pull succeed.

Routine builds reuse cache. A targeted `--no-cache backend` build is available when freshness/cached layers are suspect and is required by some transfer procedures; allow extra disk space for it. Preserve the working company build files instead of replacing them with snapshot defaults.

## 4A. Inspect and start an existing PostgreSQL 18 database

Before a retained store is started, the Postgres entrypoint can check it read-only:

```sh
podman run --rm \
  --volume cs-innovation_htx-postgres-data:/company-postgres-store:ro \
  localhost/system-dependency-postgres:local --check-existing
```

Expected output reports a single existing PostgreSQL 18 cluster, commonly `/company-postgres-store/18/docker`. Missing, multiple or wrong-major clusters stop the procedure. Do not use a new volume or move directories until the actual storage history is understood.

```sh
docker compose up -d --no-deps postgres
podman exec postgres pg_isready -p 5434 -U postgres -d postgres
podman exec postgres psql -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 -c 'SHOW server_version;'
```

Retry readiness after checking logs if startup is still in progress. The database in these examples is `postgres`; match any deliberate live alternative consistently.

## 4B. Initialize an empty PostgreSQL test volume once

The company Postgres wrapper deliberately refuses empty stores. Do not expect ordinary `compose up` or the retained-store setup helper to initialize a new database. The following manual **fresh-test-only** recipe bypasses that wrapper once by selecting the upstream entrypoint already used by the company image. Use this branch only for a genuinely empty test store.

First require no normal/previous bootstrap container and a truly empty volume:

```sh
if podman container exists postgres || podman container exists company-postgres-bootstrap; then
  printf '%s\n' 'STOP: inspect the existing database container before fresh initialization.'
  exit 1
fi
podman run --rm --entrypoint /bin/sh \
  --volume cs-innovation_htx-postgres-data:/company-postgres-store:ro \
  localhost/system-dependency-postgres:local \
  -c 'test -z "$(ls -A /company-postgres-store)"' || exit 1
```

If it is not empty, use retained-data inspection/restore; do not erase it. In the confirmed empty test environment:

```sh
podman run --detach --name company-postgres-bootstrap --network host \
  --env-file infra/sql/postgres.env \
  --env PGDATA=/var/lib/postgresql/18/docker \
  --volume cs-innovation_htx-postgres-data:/var/lib/postgresql \
  --entrypoint /usr/local/bin/docker-entrypoint.sh \
  localhost/system-dependency-postgres:local postgres -p 5434
podman logs --tail=80 company-postgres-bootstrap
podman exec company-postgres-bootstrap pg_isready -p 5434 -U postgres -d postgres
```

Wait for initialization/readiness; inspect errors rather than proceeding on failure. Then stop/remove **only this temporary bootstrap container**, leaving its named volume intact:

```sh
podman stop company-postgres-bootstrap
podman rm company-postgres-bootstrap
docker compose up -d --no-deps postgres
podman exec postgres pg_isready -p 5434 -U postgres -d postgres
```

The ordinary company service now sees the retained initialized PostgreSQL 18 cluster and uses its guarded entrypoint. Future starts use path 4A. A backup restore into the original store is the appropriate alternative when prior data is expected.

## 5. Start existing Neo4j data or initialize an empty test graph

For an existing initialized volume:

```sh
docker compose up -d --no-deps neo4j
podman exec neo4j bash -c 'echo >/dev/tcp/127.0.0.1/7687'
```

For a genuinely fresh test graph, before starting the normal service, use the reviewed bootstrap script:

```sh
bash infra/neo4j/bootstrap-fresh-volume.sh
docker compose up -d --no-deps neo4j
```

It starts a temporary direct-Java server, asks for a new password interactively through Cypher Shell, and stops that temporary server. Enter the same private password configured for the test stack. The direct-Java approach avoids the rootless-Podman `neo4j-admin` launcher issue.

Once running, authenticate interactively and check a harmless query:

```sh
podman exec -it neo4j cypher-shell -a bolt://127.0.0.1:7687 -u neo4j
```

Enter the password at the prompt, run `RETURN 1;`, then `:exit`. A working Bolt port alone does not prove credentials or graph data are correct. Changing root `.env` does not change a stored Neo4j password.

## 6. Initialize fresh tables or apply reviewed SQL migrations

For a fresh test application database, apply the two consolidated schemas in order, using the **matched company checkout** files:

```sh
podman exec -i postgres psql -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 \
  < backend/migrations/company_backend_memory_schema_2560.sql
podman exec -i postgres psql -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 \
  < backend/migrations/company_frontend_evidence_schema_2560.sql
```

The first schema owns sessions/memory and the second owns evidence. The historical
word `frontend` in the second filename does not imply a frontend SQL step.

For an existing installation, take an approved backup, inspect applied schema and review the required additive changes. The relevant upgrade files include:

```sh
podman exec -i postgres psql -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 \
  < backend/migrations/20261008_docling_preparation.sql
podman exec -i postgres psql -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 \
  < backend/migrations/20261014_evidence_chunk_parents.sql
```

Run only the reviewed migrations needed by the selected schema. The company fresh evidence schema and local fresh schema include
parent support; an older retained live database may still need the additive file. Do not rerun historical 1024-vector conversions or clear records to solve a missing-table error.

Check extension/table state:

```sh
podman exec postgres psql -p 5434 -U postgres -d postgres -c "SELECT extname, extversion FROM pg_extension WHERE extname='vector';"
podman exec postgres psql -p 5434 -U postgres -d postgres -c "SELECT to_regclass('public.agent_sessions'), to_regclass('public.evidence_chunks'), to_regclass('public.evidence_chunk_parents');"
```

Embeddings/schema target Qwen3 2560 and `halfvec(2560)`. Confirm actual column definitions before deploying embedding changes.

### Check whether a feature change actually needs SQL

Document review and optional ranking use the existing schema. Follow the
[review and ranking update rules](../company/operations.md#apply-document-review-changes-or-adjust-search-ranking)
instead of initializing retained stores to enable these features.

## 7. Configure OpenSearch before starting app consumers

Continue to chapter 05 to start OpenSearch and create a **regular** CA file. Chapter 06 then starts backend, both workers and frontend. The historical `fresh-setup.sh` is a retained-store rebuild helper with optional destructive clearing; its name does not make it a universal empty-machine installer. Do not run `--clear-databases` or old `--reset-project` as part of this guide.
