#!/usr/bin/env bash
set -eu

PROJECT_ROOT="${1:-$(pwd)}"
EXPECTED_VOLUME="cs-innovation_htx-postgres-data"
BACKEND_SCHEMA="$PROJECT_ROOT/backend/migrations/company_backend_memory_schema_2560.sql"
EVIDENCE_SCHEMA="$PROJECT_ROOT/backend/migrations/company_frontend_evidence_schema_2560.sql"

for schema_file in "$BACKEND_SCHEMA" "$EVIDENCE_SCHEMA"; do
  if [ ! -f "$schema_file" ]; then
    echo "Missing required schema: $schema_file" >&2
    exit 1
  fi
  if ! grep -q 'halfvec(2560)' "$schema_file"; then
    echo "Expected halfvec(2560) was not found in $schema_file" >&2
    exit 1
  fi
  if grep -Eq 'halfvec\(768\)|vector\(768\)|USING NULL' "$schema_file"; then
    echo "Obsolete or destructive embedding conversion found in $schema_file" >&2
    exit 1
  fi
done

grep -q 'CREATE TABLE IF NOT EXISTS long_term_memory_ingestion_jobs' "$BACKEND_SCHEMA"
grep -q 'CREATE TABLE IF NOT EXISTS evidence_chunks' "$EVIDENCE_SCHEMA"

cd "$PROJECT_ROOT"
if command -v docker-compose >/dev/null 2>&1; then
  COMPOSE=(docker-compose)
elif docker compose version >/dev/null 2>&1; then
  COMPOSE=(docker compose)
else
  echo "Neither docker-compose nor docker compose is available." >&2
  exit 1
fi

if command -v podman >/dev/null 2>&1; then
  CONTAINER_ENGINE=(podman)
else
  CONTAINER_ENGINE=(docker)
fi

POSTGRES_ID="$("${COMPOSE[@]}" ps -q postgres 2>/dev/null || true)"
if [ -z "$POSTGRES_ID" ]; then
  echo "Static schema checks passed. Postgres is not running, so volume identity was not checked."
  exit 0
fi

MOUNTS="$("${CONTAINER_ENGINE[@]}" inspect "$POSTGRES_ID" --format '{{range .Mounts}}{{println .Type .Name .Source "->" .Destination}}{{end}}')"
echo "$MOUNTS"
if ! printf '%s\n' "$MOUNTS" | grep -Fq "$EXPECTED_VOLUME"; then
  echo "Postgres is not mounted to expected volume $EXPECTED_VOLUME." >&2
  echo "Stop and reconcile the Compose project/volume before bootstrapping." >&2
  exit 1
fi

"${COMPOSE[@]}" exec -T postgres psql -U postgres -d postgres -c "SELECT current_database(), current_schema(), to_regclass('public.long_term_memory_ingestion_jobs') AS memory_jobs, to_regclass('public.evidence_chunks') AS evidence_chunks;"
echo "Static checks and expected-volume check passed. Review the table result before applying the schemas."
