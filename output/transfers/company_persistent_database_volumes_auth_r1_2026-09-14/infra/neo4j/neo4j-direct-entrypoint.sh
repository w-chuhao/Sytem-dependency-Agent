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

# The company image starts Neo4j directly for its Podman environment, so the
# official Docker entrypoint cannot process NEO4J_AUTH. Initialize credentials
# only when this mounted data volume has never held an authentication store.
if [ ! -d "$SYSTEM_DATABASE_DIR" ] && [ ! -f "$LEGACY_AUTH_FILE" ]; then
    AUTH_VALUE="${NEO4J_AUTH:-}"
    case "$AUTH_VALUE" in
        neo4j/*)
            INITIAL_PASSWORD="${AUTH_VALUE#neo4j/}"
            if [ "${#INITIAL_PASSWORD}" -lt 8 ]; then
                echo "NEO4J_AUTH must provide a password of at least 8 characters." >&2
                exit 1
            fi
            "$NEO4J_HOME/bin/neo4j-admin" dbms set-initial-password \
                --require-password-change=false \
                "$INITIAL_PASSWORD"
            unset INITIAL_PASSWORD
            ;;
        *)
            echo "A fresh Neo4j data volume requires NEO4J_AUTH=neo4j/<password>." >&2
            exit 1
            ;;
    esac
    unset AUTH_VALUE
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
