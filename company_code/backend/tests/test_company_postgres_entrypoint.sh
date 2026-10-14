#!/usr/bin/env bash
# Execute the real entrypoint with isolated fake stores and a stub upstream.
# No database server, container, or production mount is touched.
set -euo pipefail
REPO="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
FIXTURES="$(mktemp -d "${TMPDIR:-/tmp}/company-postgres-entrypoint.XXXXXX")"
count=0

check_case() {
    local name="$1" layout="$2" version="$3" mode="$4" expected="$5" message="$6"
    local case_dir="$FIXTURES/$name" actual=0 before after
    mkdir -p "$case_dir/store"
    if [ "$layout" != missing ]; then
        mkdir -p "$case_dir/store/$layout"
        printf '%s\n' "$version" > "$case_dir/store/$layout/PG_VERSION"
        printf 'retained-data\n' > "$case_dir/store/$layout/sentinel"
    fi
    if [ "$name" = multiple ]; then
        mkdir -p "$case_dir/store/pgdata"
        printf '18\n' > "$case_dir/store/pgdata/PG_VERSION"
    fi
    if [ "$name" = mixed ]; then
        mkdir -p "$case_dir/store/17/docker"
        printf '17\n' > "$case_dir/store/17/docker/PG_VERSION"
    fi
    cat > "$case_dir/upstream.sh" <<'SH'
#!/bin/sh
printf 'UPSTREAM PGDATA=%s ARGS=%s\n' "$PGDATA" "$*"
SH
    chmod +x "$case_dir/upstream.sh"
    sed -e "s|/company-postgres-store|$case_dir/store|g" \
        -e "s|/usr/local/bin/docker-entrypoint.sh|$case_dir/upstream.sh|g" \
        "$REPO/infra/sql/postgres-entrypoint.sh" > "$case_dir/entrypoint.sh"
    before="$(find "$case_dir/store" -type f -exec sha256sum {} \; | sort)"
    if [ "$mode" = check ]; then
        PGDATA=/wrong/path sh "$case_dir/entrypoint.sh" --check-existing > "$case_dir/result" 2>&1 || actual=$?
    else
        PGDATA=/wrong/path sh "$case_dir/entrypoint.sh" postgres -p 5434 > "$case_dir/result" 2>&1 || actual=$?
    fi
    after="$(find "$case_dir/store" -type f -exec sha256sum {} \; | sort)"
    [ "$before" = "$after" ] || { echo "FAIL: $name mutated the store"; exit 1; }
    [ "$actual" = "$expected" ] || { cat "$case_dir/result"; echo "FAIL: $name exit $actual"; exit 1; }
    grep -Fq "$message" "$case_dir/result"
    if [ "$mode" = check ] || [ "$expected" != 0 ]; then
        if grep -Fq UPSTREAM "$case_dir/result"; then echo "FAIL: $name reached upstream"; exit 1; fi
    else
        grep -Fq "PGDATA=$case_dir/store/$layout ARGS=postgres -p 5434" "$case_dir/result"
    fi
    count=$((count + 1))
    printf 'PASS: %s\n' "$name"
}

check_case versioned_check 18/docker 18 check 0 'PASS: existing PostgreSQL 18'
check_case versioned_start 18/docker 18 start 0 UPSTREAM
check_case legacy_pgdata pgdata 18 start 0 UPSTREAM
check_case legacy_data data 18 start 0 UPSTREAM
check_case legacy_root . 18 check 0 'PASS: existing PostgreSQL 18'
check_case missing_check missing '' check 1 'No existing PostgreSQL cluster'
check_case missing_start missing '' start 1 'No existing PostgreSQL cluster'
check_case wrong_legacy pgdata 16 start 1 'major version is not 18'
check_case wrong_versioned 17/docker 17 check 1 'major version is not 18'
check_case empty_version 18/docker '' start 1 'major version is not 18'
check_case multiple 18/docker 18 check 1 'Multiple PostgreSQL clusters'
check_case mixed 18/docker 18 start 1 'Multiple PostgreSQL clusters'
printf '%s entrypoint cases passed; isolated fixtures: %s\n' "$count" "$FIXTURES"
