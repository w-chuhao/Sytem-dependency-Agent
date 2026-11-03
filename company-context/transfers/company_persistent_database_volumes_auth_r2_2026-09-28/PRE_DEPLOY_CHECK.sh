#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="${1:-$(pwd)}"
COMPOSE_FILE="$PROJECT_ROOT/compose.yaml"
NEO4J_DIR="$PROJECT_ROOT/infra/neo4j"
ROOT_ENV="$PROJECT_ROOT/.env"
BACKEND_ENV="$PROJECT_ROOT/backend/.env"
POSTGRES_ENV="$PROJECT_ROOT/infra/sql/postgres.env"
IMAGE_NAME="localhost/system-dependency-neo4j-direct:5.26.12"

fail() {
    echo "ERROR: $*" >&2
    exit 1
}

for required_file in \
    "$COMPOSE_FILE" \
    "$NEO4J_DIR/Dockerfile" \
    "$NEO4J_DIR/cypher-shell-direct.sh" \
    "$NEO4J_DIR/neo4j-direct-entrypoint.sh" \
    "$NEO4J_DIR/bootstrap-fresh-volume.sh" \
    "$ROOT_ENV" \
    "$BACKEND_ENV" \
    "$POSTGRES_ENV"
do
    [ -f "$required_file" ] || fail "Missing required file: $required_file"
done

command -v podman >/dev/null 2>&1 || fail "podman is required."

graph_root="$(podman info --format '{{.Store.GraphRoot}}')"
case "$graph_root" in
    /tmp|/tmp/*)
        fail "Podman graphroot is ephemeral: $graph_root"
        ;;
esac
echo "Persistent Podman graphroot: $graph_root"
df -h "$graph_root"

grep -Eq '^COMPOSE_PROJECT_NAME=cs-innovation[[:space:]]*$' "$ROOT_ENV" || fail \
    "Root .env must set COMPOSE_PROJECT_NAME=cs-innovation."
grep -Eq '^NEO4J_PASSWORD=.{8,}[[:space:]]*$' "$ROOT_ENV" || fail \
    "Root .env must set a non-placeholder NEO4J_PASSWORD of at least 8 characters."

if grep -Eq '^[[:space:]]*NEO4J_(URI|USER|PASSWORD)=' "$BACKEND_ENV"; then
    fail "Remove duplicate NEO4J_URI/USER/PASSWORD entries from backend/.env."
fi
grep -Eq '^[[:space:]]*POSTGRES_DSN=' "$BACKEND_ENV" || fail \
    "backend/.env must retain POSTGRES_DSN."
grep -Eq '^[[:space:]]*POSTGRES_PASSWORD=' "$POSTGRES_ENV" || fail \
    "infra/sql/postgres.env must define POSTGRES_PASSWORD."

grep -Fq 'NEO4J_PASSWORD: "${NEO4J_PASSWORD}"' "$COMPOSE_FILE" || fail \
    "Compose does not pass the root Neo4j password to its consumers."
grep -Fq 'NEO4J_AUTH: "neo4j/${NEO4J_PASSWORD}"' "$COMPOSE_FILE" || fail \
    "Compose does not carry the matched Neo4j auth value."

for volume_name in \
    cs-innovation_htx-postgres-data \
    cs-innovation_htx-neo4j-data \
    cs-innovation_htx-neo4j-logs \
    cs-innovation_evidence_uploads
do
    grep -Fq "name: $volume_name" "$COMPOSE_FILE" || fail \
        "Compose is missing external volume name $volume_name."
    podman volume exists "$volume_name" || fail \
        "External volume $volume_name is missing."
done

grep -Fq 'public-docker-grp.nexus.ngine.htd.gov.sg/neo4j:5.26.12-community-ubi9' \
    "$NEO4J_DIR/Dockerfile" || fail "Neo4j Dockerfile lost the company Nexus base image."
grep -Fq 'org.neo4j.server.CommunityEntryPoint' \
    "$NEO4J_DIR/neo4j-direct-entrypoint.sh" || fail "Direct Neo4j startup is missing."
if grep -Fq 'dbms set-initial-password' "$NEO4J_DIR/neo4j-direct-entrypoint.sh"; then
    fail "Entrypoint still invokes the incompatible neo4j-admin password path."
fi
grep -Fq -- '--change-password' "$NEO4J_DIR/bootstrap-fresh-volume.sh" || fail \
    "Fresh-volume Cypher Shell bootstrap is missing."

cd "$PROJECT_ROOT"
docker compose config >/dev/null
podman image exists "$IMAGE_NAME" || fail \
    "Neo4j image is missing. Run: docker compose build --no-cache neo4j"

if ! podman run --rm \
    --entrypoint /bin/sh \
    --volume cs-innovation_htx-neo4j-data:/data:ro \
    "$IMAGE_NAME" \
    -lc 'test -d /data/databases/system || test -f /data/dbms/auth.ini'
then
    fail "Neo4j volume is fresh. Run infra/neo4j/bootstrap-fresh-volume.sh first."
fi

if podman container exists postgres; then
    postgres_mounts="$(podman inspect postgres --format '{{range .Mounts}}{{println .Name "->" .Destination}}{{end}}')"
    printf '%s\n' "$postgres_mounts"
    printf '%s\n' "$postgres_mounts" | grep -Fq \
        'cs-innovation_htx-postgres-data -> /var/lib/postgresql' || fail \
        "Running Postgres uses the wrong data volume."
fi

if podman container exists neo4j; then
    neo4j_mounts="$(podman inspect neo4j --format '{{range .Mounts}}{{println .Name "->" .Destination}}{{end}}')"
    printf '%s\n' "$neo4j_mounts"
    printf '%s\n' "$neo4j_mounts" | grep -Fq \
        'cs-innovation_htx-neo4j-data -> /data' || fail \
        "Running Neo4j uses the wrong data volume."
fi

echo "R2 persistent-storage, external-volume, environment, image, and Neo4j bootstrap checks passed."
