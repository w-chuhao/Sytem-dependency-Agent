#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="${NEO4J_BOOTSTRAP_IMAGE:-localhost/system-dependency-neo4j-direct:5.26.12}"
DATA_VOLUME="cs-innovation_htx-neo4j-data"
LOG_VOLUME="cs-innovation_htx-neo4j-logs"
CONTAINER_NAME="cs-innovation-neo4j-bootstrap"
WAIT_SECONDS="${NEO4J_BOOTSTRAP_WAIT_SECONDS:-120}"

fail() {
    echo "ERROR: $*" >&2
    exit 1
}

cleanup() {
    if podman container exists "$CONTAINER_NAME"; then
        podman stop --time 20 "$CONTAINER_NAME" >/dev/null 2>&1 || true
        podman rm --force "$CONTAINER_NAME" >/dev/null 2>&1 || true
    fi
}

command -v podman >/dev/null 2>&1 || fail "podman is required."

podman image exists "$IMAGE_NAME" || fail \
    "Image $IMAGE_NAME is missing. Build it first with: docker compose build neo4j"

for volume_name in "$DATA_VOLUME" "$LOG_VOLUME"; do
    podman volume exists "$volume_name" || fail \
        "External volume $volume_name is missing. Run PREPARE_FRESH_MACHINE.sh first."
done

if podman container exists neo4j; then
    neo4j_state="$(podman inspect neo4j --format '{{.State.Status}}')"
    [ "$neo4j_state" != "running" ] || fail \
        "The normal neo4j container is running. Stop the stack before bootstrapping."
fi

if podman container exists "$CONTAINER_NAME"; then
    fail "A previous $CONTAINER_NAME container exists. Inspect it, then remove it before retrying."
fi

if podman run --rm \
    --entrypoint /bin/sh \
    --volume "$DATA_VOLUME:/data:ro" \
    "$IMAGE_NAME" \
    -lc 'test -d /data/databases/system || test -f /data/dbms/auth.ini'
then
    echo "Neo4j is already initialized; no bootstrap is required."
    exit 0
fi

echo "Preparing ownership on the fresh Neo4j volumes..."
podman run --rm \
    --user 0:0 \
    --entrypoint /bin/sh \
    --volume "$DATA_VOLUME:/data" \
    --volume "$LOG_VOLUME:/logs" \
    "$IMAGE_NAME" \
    -lc 'mkdir -p /data /logs && chown -R neo4j:neo4j /data /logs'

trap cleanup EXIT INT TERM

echo "Starting temporary Neo4j bootstrap server..."
podman run --detach \
    --name "$CONTAINER_NAME" \
    --label cs-innovation.purpose=neo4j-fresh-volume-bootstrap \
    --user neo4j:neo4j \
    --network host \
    --entrypoint /usr/bin/java \
    --volume "$DATA_VOLUME:/data" \
    --volume "$LOG_VOLUME:/logs" \
    "$IMAGE_NAME" \
    -Xms512m \
    -Xmx512m \
    -Dfile.encoding=UTF-8 \
    --add-opens=java.base/java.nio=ALL-UNNAMED \
    --add-opens=java.base/java.io=ALL-UNNAMED \
    --add-opens=java.base/sun.nio.ch=ALL-UNNAMED \
    -cp '/var/lib/neo4j/plugins/*:/var/lib/neo4j/conf/*:/var/lib/neo4j/lib/*' \
    org.neo4j.server.CommunityEntryPoint \
    --home-dir=/var/lib/neo4j \
    --config-dir=/var/lib/neo4j/conf \
    --console-mode >/dev/null

elapsed=0
until podman exec "$CONTAINER_NAME" \
    bash -lc 'echo >/dev/tcp/127.0.0.1/7687' >/dev/null 2>&1
do
    if [ "$(podman inspect "$CONTAINER_NAME" --format '{{.State.Status}}')" != "running" ]; then
        podman logs "$CONTAINER_NAME" >&2 || true
        fail "The temporary Neo4j server exited before Bolt became ready."
    fi
    if [ "$elapsed" -ge "$WAIT_SECONDS" ]; then
        podman logs "$CONTAINER_NAME" >&2 || true
        fail "Timed out waiting for Neo4j Bolt after ${WAIT_SECONDS}s."
    fi
    sleep 2
    elapsed=$((elapsed + 2))
done

cat <<'EOF'

Neo4j is ready with its fresh-volume default credentials.
Cypher Shell will now ask for a new password and confirmation.
Enter the same private value configured as NEO4J_PASSWORD in the project-root
.env file. Do not paste that value into logs or command-line arguments.

EOF

podman exec --interactive --tty "$CONTAINER_NAME" \
    /var/lib/neo4j/bin/cypher-shell \
    --address bolt://127.0.0.1:7687 \
    --username neo4j \
    --password neo4j \
    --change-password

echo "Password change completed. Stopping the temporary server cleanly..."
cleanup
trap - EXIT INT TERM

podman run --rm \
    --entrypoint /bin/sh \
    --volume "$DATA_VOLUME:/data:ro" \
    "$IMAGE_NAME" \
    -lc 'test -d /data/databases/system' || fail \
        "Neo4j did not create the expected system database."

echo "Fresh Neo4j volume initialized successfully."
echo "Next: run PRE_DEPLOY_CHECK.sh, then docker compose up -d."
