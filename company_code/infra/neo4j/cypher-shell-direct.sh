#!/bin/sh
set -eu

NEO4J_HOME="${NEO4J_HOME:-/var/lib/neo4j}"
JAVA_BIN="$(command -v java || true)"

if [ -z "$JAVA_BIN" ]; then
    echo "Java executable could not be found." >&2
    exit 1
fi

exec "$JAVA_BIN" \
    -Dfile.encoding=UTF-8 \
    -cp "$NEO4J_HOME/lib/*" \
    org.neo4j.shell.Main \
    "$@"
