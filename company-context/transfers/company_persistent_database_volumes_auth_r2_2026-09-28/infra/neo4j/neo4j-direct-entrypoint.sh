#!/bin/sh
set -eu

NEO4J_HOME="${NEO4J_HOME:-/var/lib/neo4j}"
NEO4J_DATA_DIR="${NEO4J_DATA_DIR:-/data}"
INITIAL_HEAP="${NEO4J_HEAP_INITIAL_SIZE:-512m}"
MAX_HEAP="${NEO4J_HEAP_MAX_SIZE:-512m}"
SYSTEM_DATABASE_DIR="$NEO4J_DATA_DIR/databases/system"
LEGACY_AUTH_FILE="$NEO4J_DATA_DIR/dbms/auth.ini"

if [ "$(id -u)" -eq 0 ]; then
    mkdir -p "$NEO4J_DATA_DIR" /logs
    chown -R neo4j:neo4j "$NEO4J_DATA_DIR" /logs
    exec su-exec neo4j:neo4j "$0" "$@"
fi

JAVA_BIN="$(command -v java || true)"

if [ -z "$JAVA_BIN" ]; then
    echo "Java executable could not be found." >&2
    exit 1
fi

# Neo4j's admin launcher discovers Java through ProcessHandle. Rootless Podman
# on the company Coder host hides that process command, so neo4j-admin fails
# even though /usr/bin/java works. A fresh volume must therefore be initialized
# once with bootstrap-fresh-volume.sh before the normal service can start.
if [ ! -d "$SYSTEM_DATABASE_DIR" ] && [ ! -f "$LEGACY_AUTH_FILE" ]; then
    echo "Fresh Neo4j data volume detected at $NEO4J_DATA_DIR." >&2
    echo "Run infra/neo4j/bootstrap-fresh-volume.sh from the project root," >&2
    echo "then start the Compose stack again." >&2
    exit 78
fi

echo "Starting Neo4j directly"
echo "Java: $JAVA_BIN"
echo "Neo4j home: $NEO4J_HOME"
echo "Heap: $INITIAL_HEAP to $MAX_HEAP"

exec "$JAVA_BIN" \
    "-Xms${INITIAL_HEAP}" \
    "-Xmx${MAX_HEAP}" \
    -Dfile.encoding=UTF-8 \
    --add-opens=java.base/java.nio=ALL-UNNAMED \
    --add-opens=java.base/java.io=ALL-UNNAMED \
    --add-opens=java.base/sun.nio.ch=ALL-UNNAMED \
    -cp "$NEO4J_HOME/plugins/*:$NEO4J_HOME/conf/*:$NEO4J_HOME/lib/*" \
    org.neo4j.server.CommunityEntryPoint \
    "--home-dir=$NEO4J_HOME" \
    "--config-dir=$NEO4J_HOME/conf" \
    --console-mode
