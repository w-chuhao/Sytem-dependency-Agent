# Company persistent storage and fresh Neo4j bootstrap R2

This cumulative R2 package supersedes
`company_persistent_database_volumes_auth_r1_2026-09-14.zip`.

R1 correctly pinned the four external Podman volumes, but its fresh-Neo4j
path called `neo4j-admin dbms set-initial-password`. Neo4j 5.26.12 discovers
Java for that launcher through `ProcessHandle.current().info().command()`.
The company rootless Podman environment returns no command there, so the
launcher reports `Wasn't able to figure out java binary` even though
`/usr/bin/java`, Java 17, and direct Neo4j startup all work.

R2 keeps the exact external volumes and direct-Java runtime. It removes the
broken automatic admin call and provides an explicit one-time bootstrap for a
new Neo4j volume. The bootstrap starts Neo4j directly, waits for Bolt, and
opens Cypher Shell's supported password-change flow. Normal Compose starts do
not repeat the bootstrap.

No secrets, `.env` files, certificates, database contents, or backups are in
this package.

## Files replaced or added

- `compose.yaml`
- `infra/neo4j/Dockerfile`
- `infra/neo4j/cypher-shell-direct.sh`
- `infra/neo4j/neo4j-direct-entrypoint.sh`
- `infra/neo4j/bootstrap-fresh-volume.sh`
- `PREPARE_FRESH_MACHINE.sh`
- `PRE_DEPLOY_CHECK.sh`

## 1. Choose durable Podman storage

Podman volumes live inside Podman's graphroot. A graphroot under `/tmp` is
ephemeral and must not be used for this deployment. On a new machine, choose a
persistent filesystem with sufficient capacity. The example below uses the
Coder home disk; use a larger persistent mount if one is available.

Optional cleanup, only when all current containers and images for this
rootless Podman user may be discarded, must be run **before** changing the
storage configuration so it operates on the current graphroot:

```bash
podman rm --all --force
podman rmi --all --force
```

Those commands do not request volume deletion. Do not run `podman volume
prune`, `podman system reset`, or Compose `down -v` when data must survive.

Stop all rootless Podman workloads owned by this user before changing the
graphroot. Back up an existing storage configuration if present:

```bash
mkdir -p "$HOME/.config/containers"
mkdir -p "$HOME/.local/share/containers/cs-innovation-storage"
mkdir -p "/tmp/run-user-$(id -u)/containers"

if [ -f "$HOME/.config/containers/storage.conf" ]; then
  cp -p "$HOME/.config/containers/storage.conf" \
    "$HOME/.config/containers/storage.conf.before-cs-innovation"
fi

cat > "$HOME/.config/containers/storage.conf" <<EOF
[storage]
driver = "overlay"
runroot = "/tmp/run-user-$(id -u)/containers"
graphroot = "$HOME/.local/share/containers/cs-innovation-storage"
EOF

podman info --format 'graphRoot={{.Store.GraphRoot}} volumePath={{.Store.VolumePath}}'
findmnt -T "$HOME/.local/share/containers/cs-innovation-storage"
df -h "$HOME/.local/share/containers/cs-innovation-storage"
```

The runroot may be temporary; the graphroot must not be. Do not begin a large
ingestion with only a small amount of free space. Five GiB is only a warning
floor in the supplied preparation script, not a sizing guarantee.

## 2. Install R2 into the project

From `/home/coder/projects/cs-innovation`, preserve the current deployment
files and copy the R2 files from the extracted package:

```bash
cd /home/coder/projects/cs-innovation

backup_root="/home/coder/company-persistence-source-backup-2026-09-28"
mkdir -p "$backup_root/infra/neo4j"
cp -p compose.yaml "$backup_root/compose.yaml"
for file in Dockerfile cypher-shell-direct.sh neo4j-direct-entrypoint.sh; do
  if [ -f "infra/neo4j/$file" ]; then
    cp -p "infra/neo4j/$file" "$backup_root/infra/neo4j/$file"
  fi
done

cp /tmp/company-persistence-r2/compose.yaml ./compose.yaml
cp /tmp/company-persistence-r2/infra/neo4j/Dockerfile ./infra/neo4j/Dockerfile
cp /tmp/company-persistence-r2/infra/neo4j/cypher-shell-direct.sh ./infra/neo4j/cypher-shell-direct.sh
cp /tmp/company-persistence-r2/infra/neo4j/neo4j-direct-entrypoint.sh ./infra/neo4j/neo4j-direct-entrypoint.sh
cp /tmp/company-persistence-r2/infra/neo4j/bootstrap-fresh-volume.sh ./infra/neo4j/bootstrap-fresh-volume.sh
cp /tmp/company-persistence-r2/PREPARE_FRESH_MACHINE.sh ./PREPARE_FRESH_MACHINE.sh
cp /tmp/company-persistence-r2/PRE_DEPLOY_CHECK.sh ./PRE_DEPLOY_CHECK.sh

chmod 0755 \
  infra/neo4j/cypher-shell-direct.sh \
  infra/neo4j/neo4j-direct-entrypoint.sh \
  infra/neo4j/bootstrap-fresh-volume.sh \
  PREPARE_FRESH_MACHINE.sh \
  PRE_DEPLOY_CHECK.sh
```

## 3. Prepare private configuration

Create or edit the project-root `.env` locally. Never copy a secret into this
package or a terminal transcript:

```text
COMPOSE_PROJECT_NAME=cs-innovation
NEO4J_PASSWORD=<a private password of at least 8 characters>
```

Remove `NEO4J_URI`, `NEO4J_USER`, and `NEO4J_PASSWORD` from `backend/.env`;
Compose supplies the matched values to backend and memory-worker. Retain
`POSTGRES_DSN` there. Retain `POSTGRES_PASSWORD` in
`infra/sql/postgres.env`, and protect all three private files:

```bash
chmod 600 .env backend/.env infra/sql/postgres.env
```

If a password was exposed in shared output, choose a new value before the
fresh-volume bootstrap.

## 4. Create the exact external volumes

For a new machine or a deliberately empty deployment:

```bash
cd /home/coder/projects/cs-innovation
./PREPARE_FRESH_MACHINE.sh --create-empty-volumes
```

The script creates only missing volumes and preserves any existing volume.
Compose does not build database volumes: it attaches these Podman-managed
volumes to containers. The image is built from the Dockerfile; Neo4j writes
its database into the attached data volume.

## 5. Build and bootstrap a fresh Neo4j volume once

```bash
docker compose down --remove-orphans
docker compose build --no-cache neo4j
./infra/neo4j/bootstrap-fresh-volume.sh
```

At the Cypher Shell prompt, enter the same private password configured as
`NEO4J_PASSWORD` in the root `.env`. The password is entered interactively so
it is not placed in a shell argument or transfer file.

If the Neo4j volume already contains a system database, the bootstrap exits
without changing its authentication. Its stored password must instead match
the root `.env` value.

## 6. Validate and start

```bash
./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
docker compose up -d
docker compose ps
```

The backend depends on healthy Postgres and Neo4j. When a fresh Neo4j volume
is uninitialized, Neo4j cannot become healthy and backend may remain stopped;
that is a dependency consequence, not a separate backend code failure.

Verify mounts and connectivity:

```bash
for container in postgres neo4j; do
  echo "$container:"
  podman inspect "$container" \
    --format '{{range .Mounts}}{{println .Name "->" .Destination}}{{end}}'
done

docker compose exec -T backend python -c "from app.core.neo4j import get_driver; d=get_driver(); d.verify_connectivity(); print('Neo4j authentication passed'); d.close()"

docker compose exec -T postgres psql -U postgres -d postgres -c "SELECT current_database(), current_schema(), to_regclass('public.long_term_memory_ingestion_jobs') AS memory_jobs, to_regclass('public.evidence_chunks') AS evidence_chunks;"
```

Expected persistent mounts:

```text
cs-innovation_htx-postgres-data -> /var/lib/postgresql
cs-innovation_htx-neo4j-data -> /data
cs-innovation_htx-neo4j-logs -> /logs
cs-innovation_evidence_uploads -> /app/data/evidence_uploads
```

After these checks pass, the empty databases are ready for schema setup and
data re-ingestion.
