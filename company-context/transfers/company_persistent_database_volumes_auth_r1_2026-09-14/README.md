# Company persistent database volumes and Neo4j auth R1

This independent R1 package hardens the company Podman Compose deployment
against silently-created replacement volumes and restores deterministic
Neo4j credential initialization while preserving the custom direct-Java
startup required by the live company image.

It is a complete replacement for the live `compose.yaml` and
`infra/neo4j/neo4j-direct-entrypoint.sh` only. It does not include or replace
environment files, credentials, certificates, database backups, migrations,
Dockerfiles, backend/frontend code, or volumes. It does not depend on the
evidence-RAG or Qwen migration revision families.

## What changes

- Postgres, Neo4j data/logs, and evidence uploads use exact external volume
  names. Compose now fails when one is missing instead of creating an empty
  replacement under another project name.
- Backend and memory-worker receive one Compose-substituted Neo4j password.
- Neo4j receives matching `NEO4J_AUTH`.
- The custom direct Neo4j entrypoint initializes that password only for a
  genuinely fresh data volume. Existing/restored authentication is untouched.
- PostgreSQL keeps its pg18 mount at `/var/lib/postgresql` and continues to
  use `infra/sql/postgres.env`.

## Private environment preparation

Do not copy an environment file from this package; none is included.

Add these values to the existing project-root `.env`:

```text
COMPOSE_PROJECT_NAME=cs-innovation
NEO4J_PASSWORD=<the password stored by the restored Neo4j volume>
```

Remove `NEO4J_URI`, `NEO4J_USER`, and `NEO4J_PASSWORD` from
`backend/.env`; the replacement Compose file supplies all three to both
consumers. Keep `POSTGRES_DSN` in `backend/.env`.

Keep `POSTGRES_PASSWORD` in `infra/sql/postgres.env`. Its plaintext value
must correspond to the URL-encoded password inside `POSTGRES_DSN`.
PostgreSQL initialization variables do not change an existing database role's
password.

Protect all private files:

```bash
chmod 600 .env backend/.env infra/sql/postgres.env
```

## Verify existing volumes

```bash
for VOLUME in \
  cs-innovation_htx-postgres-data \
  cs-innovation_htx-neo4j-data \
  cs-innovation_htx-neo4j-logs \
  cs-innovation_evidence_uploads
do
  podman volume exists "$VOLUME" &&
    echo "FOUND: $VOLUME" ||
    echo "MISSING: $VOLUME"
done
```

Stop if any required volume is missing. Locate the correct historical volume
or restore its verified archive before starting Compose. Do not create an
empty replacement merely to satisfy the check.

## Apply

Extract this ZIP into a temporary directory. From the company project root,
back up the two target source files, then copy the replacements:

```bash
cd /home/coder/projects/cs-innovation
mkdir -p /home/coder/company-persistence-source-backup-2026-09-14/infra/neo4j
cp -p compose.yaml /home/coder/company-persistence-source-backup-2026-09-14/compose.yaml
cp -p infra/neo4j/neo4j-direct-entrypoint.sh /home/coder/company-persistence-source-backup-2026-09-14/infra/neo4j/

cp /tmp/company-persistence-r1/compose.yaml ./compose.yaml
cp /tmp/company-persistence-r1/infra/neo4j/neo4j-direct-entrypoint.sh ./infra/neo4j/neo4j-direct-entrypoint.sh
chmod 0755 infra/neo4j/neo4j-direct-entrypoint.sh

bash /tmp/company-persistence-r1/PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
```

If restoring a Neo4j archive, complete that restore while the stack is down,
after preserving the current volume as a safety backup.

The Neo4j entrypoint changed, so rebuild only Neo4j. Backend, memory-worker,
Postgres, and frontend images do not need rebuilding:

```bash
docker-compose down --remove-orphans
docker-compose build --no-cache neo4j
docker-compose up -d
```

Never add `-v`.

## Verify

```bash
for CONTAINER in postgres neo4j; do
  echo "$CONTAINER:"
  podman inspect "$CONTAINER" \
    --format '{{range .Mounts}}{{println .Name "->" .Destination}}{{end}}'
done

docker-compose exec -T backend python -c "from app.core.neo4j import get_driver; d=get_driver(); d.verify_connectivity(); print('Neo4j authentication passed'); d.close()"

docker-compose exec -T postgres psql -U postgres -d postgres -c "SELECT current_database(), current_schema(), to_regclass('public.long_term_memory_ingestion_jobs') AS memory_jobs, to_regclass('public.evidence_chunks') AS evidence_chunks;"
```

Expected mounts:

```text
cs-innovation_htx-postgres-data -> /var/lib/postgresql
cs-innovation_htx-neo4j-data -> /data
cs-innovation_htx-neo4j-logs -> /logs
```

The frontend Dockerfile is stateless and requires no persistence change.

## Included files

- `compose.yaml`
- `infra/neo4j/neo4j-direct-entrypoint.sh`
- `README.md`
- `PRE_DEPLOY_CHECK.sh`
