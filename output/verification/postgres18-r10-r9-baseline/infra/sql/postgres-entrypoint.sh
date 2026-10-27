#!/bin/sh
# Reuse the existing cluster under the company's parent-volume mount.
set -eu
found=""
for candidate in /company-postgres-store/pgdata /company-postgres-store/data /company-postgres-store; do
    if [ -f "$candidate/PG_VERSION" ]; then
        [ -z "$found" ] || { echo 'Multiple PostgreSQL clusters found; inspect the volume before starting.' >&2; exit 1; }
        [ "$(cat "$candidate/PG_VERSION")" = '16' ] || { echo 'Existing PostgreSQL major version is not 16; use its matching image.' >&2; exit 1; }
        found="$candidate"
    fi
done
if [ "${1:-}" = '--check-existing' ]; then
    [ -n "$found" ] || { echo 'No existing PostgreSQL cluster found in the retained named volume; stopped without initializing or clearing a database.' >&2; exit 1; }
    echo "PASS: existing PostgreSQL 16 cluster at $found"
    exit 0
fi
if [ -n "$found" ]; then
    export PGDATA="$found"
fi
exec /usr/local/bin/docker-entrypoint.sh "$@"
