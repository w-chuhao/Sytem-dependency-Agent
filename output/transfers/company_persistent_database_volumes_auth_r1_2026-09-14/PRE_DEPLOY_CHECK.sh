#!/usr/bin/env bash
set -eu

PROJECT_ROOT="${1:-$(pwd)}"
COMPOSE_FILE="$PROJECT_ROOT/compose.yaml"
NEO4J_ENTRYPOINT="$PROJECT_ROOT/infra/neo4j/neo4j-direct-entrypoint.sh"
ROOT_ENV="$PROJECT_ROOT/.env"
BACKEND_ENV="$PROJECT_ROOT/backend/.env"
POSTGRES_ENV="$PROJECT_ROOT/infra/sql/postgres.env"

for required_file in \
  "$COMPOSE_FILE" \
  "$NEO4J_ENTRYPOINT" \
  "$ROOT_ENV" \
  "$BACKEND_ENV" \
  "$POSTGRES_ENV"
do
  if [ ! -f "$required_file" ]; then
    echo "Missing required file: $required_file" >&2
    exit 1
  fi
done

grep -Eq '^COMPOSE_PROJECT_NAME=cs-innovation[[:space:]]*$' "$ROOT_ENV" || {
  echo "Root .env must set COMPOSE_PROJECT_NAME=cs-innovation." >&2
  exit 1
}
grep -Eq '^NEO4J_PASSWORD=.{8,}[[:space:]]*$' "$ROOT_ENV" || {
  echo "Root .env must set a non-placeholder NEO4J_PASSWORD of at least 8 characters." >&2
  exit 1
}

if grep -Eq '^[[:space:]]*NEO4J_(URI|USER|PASSWORD)=' "$BACKEND_ENV"; then
  echo "Remove duplicate NEO4J_URI/USER/PASSWORD entries from backend/.env." >&2
  exit 1
fi
grep -Eq '^[[:space:]]*POSTGRES_DSN=' "$BACKEND_ENV" || {
  echo "backend/.env must retain POSTGRES_DSN." >&2
  exit 1
}
grep -Eq '^[[:space:]]*POSTGRES_PASSWORD=' "$POSTGRES_ENV" || {
  echo "infra/sql/postgres.env must define POSTGRES_PASSWORD." >&2
  exit 1
}

grep -Fq 'NEO4J_PASSWORD: "${NEO4J_PASSWORD}"' "$COMPOSE_FILE"
grep -Fq 'NEO4J_AUTH: "neo4j/${NEO4J_PASSWORD}"' "$COMPOSE_FILE"
grep -Fq 'name: cs-innovation_htx-postgres-data' "$COMPOSE_FILE"
grep -Fq 'name: cs-innovation_htx-neo4j-data' "$COMPOSE_FILE"
grep -Fq 'name: cs-innovation_htx-neo4j-logs' "$COMPOSE_FILE"
grep -Fq 'name: cs-innovation_evidence_uploads' "$COMPOSE_FILE"
grep -Fq 'dbms set-initial-password' "$NEO4J_ENTRYPOINT"
grep -Fq 'org.neo4j.server.CommunityEntryPoint' "$NEO4J_ENTRYPOINT"

for volume_name in \
  cs-innovation_htx-postgres-data \
  cs-innovation_htx-neo4j-data \
  cs-innovation_htx-neo4j-logs \
  cs-innovation_evidence_uploads
do
  if ! podman volume exists "$volume_name"; then
    echo "Required external volume is missing: $volume_name" >&2
    exit 1
  fi
done

cd "$PROJECT_ROOT"
docker-compose config >/dev/null

if podman container exists postgres; then
  POSTGRES_MOUNTS="$(podman inspect postgres --format '{{range .Mounts}}{{println .Name "->" .Destination}}{{end}}')"
  printf '%s\n' "$POSTGRES_MOUNTS"
  printf '%s\n' "$POSTGRES_MOUNTS" | grep -Fq 'cs-innovation_htx-postgres-data -> /var/lib/postgresql' || {
    echo "Running Postgres is not mounted to the expected external volume." >&2
    exit 1
  }
fi

if podman container exists neo4j; then
  NEO4J_MOUNTS="$(podman inspect neo4j --format '{{range .Mounts}}{{println .Name "->" .Destination}}{{end}}')"
  printf '%s\n' "$NEO4J_MOUNTS"
  printf '%s\n' "$NEO4J_MOUNTS" | grep -Fq 'cs-innovation_htx-neo4j-data -> /data' || {
    echo "Running Neo4j is not mounted to the expected external data volume." >&2
    exit 1
  }
fi

echo "Persistent-volume, private-environment, Compose, and Neo4j entrypoint checks passed."
