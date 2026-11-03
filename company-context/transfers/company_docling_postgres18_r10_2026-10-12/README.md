# PostgreSQL 18 retained-store correction — Docling R10

The live company volume was confirmed on October 12 to contain
`18/docker/PG_VERSION` with value `18`. The R7–R9 replacement incorrectly assumed
PostgreSQL 16 and requested a Nexus image tag that returned `manifest unknown`.
R10 uses the Nexus-listed `pgvector/pgvector:0.8.6-pg18-bookworm`, checks for
PostgreSQL 18 binaries, and selects the existing versioned cluster. This is a
correction to match existing data, not a PostgreSQL major-version migration.

This is an additive TWO-FILE package, not cumulative. It requires Docling R9
already merged into the existing company application. R9 incorporates the
applicable Docling R1, R2, R3, R4, R5, R6, R7 and R8 changes; those requirements
and company private configuration remain. All R1–R9 artifacts are preserved.

Exact production paths, also listed in FILES_TO_COPY.txt:

- `infra/sql/Dockerfile`
- `infra/sql/postgres-entrypoint.sh`

Transfer-only files: README.md, FILES_TO_COPY.txt, PRE_DEPLOY_CHECK.sh,
BASELINE_SHA256SUMS.txt and SHA256SUMS.txt. No tests, env files, secrets, data,
models, dependencies, migrations or unchanged application files are included.

## Compare and copy the individual files

Transfer/extract this folder outside the checkout, for example under
`/home/coder/company-transfers`. The ZIP only carries these files.

```bash
TRANSFER_DIR=/home/coder/company-transfers/company_docling_postgres18_r10_2026-10-12
TARGET_REPO=/home/coder/projects/cs-innovation
bash "$TRANSFER_DIR/PRE_DEPLOY_CHECK.sh" "$TARGET_REPO"

while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

If a live file contains newer/conflicting edits, merge it manually instead of
running the copy loop unchanged. Otherwise copy only these two reviewed files:

```bash
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
bash "$TRANSFER_DIR/PRE_DEPLOY_CHECK.sh" "$TARGET_REPO" --installed
```

The installed check expects exact R10 files; an intentional manual merge must be
reviewed separately. Keep Compose, private passwords, TLS/Nexus settings, the four
named volumes and `.runtime-records`. No data directory is renamed or deleted.

## Build and check Postgres separately

Run each command from the target repository, stopping if one fails:

```bash
cd "$TARGET_REPO"
docker compose -f compose.yaml build postgres
podman image inspect localhost/system-dependency-postgres:local --format '{{.Id}}'
podman run --rm --pull=never --network none \
  --volume cs-innovation_htx-postgres-data:/company-postgres-store:ro \
  localhost/system-dependency-postgres:local --check-existing
```

Expected: `PASS: existing PostgreSQL 18 cluster at /company-postgres-store/18/docker`.
The probe reads the existing volume without starting a database server. Missing,
multiple or non-18 clusters stop both the probe and ordinary startup before the
upstream entrypoint can initialize an empty database. Legacy `pgdata`, `data`
and root layouts remain accepted only if they contain exactly one version-18
cluster; other versioned `*/docker` clusters are checked for ambiguity too.

After the probe passes, start only Postgres (the other application containers
should remain stopped during the unfinished setup):

```bash
docker compose -f compose.yaml up -d --no-deps postgres
podman logs --tail 60 postgres
podman exec postgres pg_isready -p 5434 -U postgres -d postgres
podman exec postgres psql -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 \
  -c 'SHOW server_version; SHOW data_directory;' \
  -c "SELECT name, default_version, installed_version FROM pg_available_extensions WHERE name = 'vector';"
```

Wait for readiness before SQL. Confirm data_directory is the retained `18/docker`
path and the expected vector extension is available. The existing extension
version has not been reported: if it is newer than the supplied 0.8.6 binaries,
stop and obtain a matching/newer approved image rather than downgrading or clearing
the extension. No ALTER EXTENSION, schema reset or data clearing is part of R10.
The image's exact PostgreSQL minor version and live Nexus pull remain to be checked.

Docling setup stays independent: `bash scripts/company/docling-runtime.sh start`
and `status` reuse its installed runtime. R10 does not reinstall Docling or
rebuild backend/frontend. The remaining Neo4j/app startup and schema steps are
still required before the full application is ready.

Keep the interrupted setup's `.runtime-records/setup-progress.json`. Do not invoke
fresh-setup merely to install Docling: it resumes its saved operation, including
previously requested clearing even when a retry omits --clear-databases. Resume
that workflow only when continuing the original records-clearing operation.

## Verification

The source test `company_code/backend/tests/test_company_postgres_entrypoint.sh`
exercises real shell selection/rejection and upstream handoff with synthetic
stores. Tests stay in the reference checkout, outside the transfer. Local shell
tests and archive/preflight checks do not establish a real Postgres/Nexus build,
pgvector extension compatibility, successful company startup or application health.

The PostgreSQL 18 base uses versioned PGDATA and a parent-directory volume:
https://github.com/docker-library/postgres/blob/master/18/bookworm/Dockerfile
