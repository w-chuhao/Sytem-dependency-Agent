#!/bin/sh
# Reuse the confirmed PostgreSQL 18 store; never initialize a replacement.
set -eu
found=""
# Include versioned paths so an incompatible or second store is not overlooked.
for candidate in /company-postgres-store/[0-9]*/docker /company-postgres-store/pgdata /company-postgres-store/data /company-postgres-store; do
    if [ -f "$candidate/PG_VERSION" ]; then
        [ -z "$found" ] || { echo 'Multiple PostgreSQL clusters found; inspect the volume before starting.' >&2; exit 1; }
        found="$candidate"
    fi
done
[ -n "$found" ] || { echo 'No existing PostgreSQL cluster found in the retained named volume; stopped without initializing or clearing a database.' >&2; exit 1; }
[ "$(cat "$found/PG_VERSION")" = '18' ] || { echo 'Existing PostgreSQL major version is not 18; use its matching image.' >&2; exit 1; }
if [ "${1:-}" = '--check-existing' ]; then
    echo "PASS: existing PostgreSQL 18 cluster at $found"
    exit 0
fi
export PGDATA="$found"
exec /usr/local/bin/docker-entrypoint.sh "$@"
