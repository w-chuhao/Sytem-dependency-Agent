#!/usr/bin/env bash
# Read-only source and package checks; no secrets are loaded or printed.
set -euo pipefail
TRANSFER_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
TARGET_REPO="${1:?Usage: bash PRE_DEPLOY_CHECK.sh TARGET_REPO [--installed]}"
MODE="${2:-before}"
case "$MODE" in before|--installed) ;; *) echo 'Unknown check mode'; exit 1 ;; esac
TARGET_REPO="$(cd -- "$TARGET_REPO" && pwd)"
(cd "$TRANSFER_DIR" && sha256sum --check --status SHA256SUMS.txt)
for path in compose.yaml scripts/company/docling_runtime/setup.py infra/sql/.dockerignore; do
    test -f "$TARGET_REPO/$path" || { echo "Missing R9 prerequisite: $path"; exit 1; }
done
grep -Fq 'htx-postgres-data:/company-postgres-store' "$TARGET_REPO/compose.yaml"
grep -Fq 'name: cs-innovation_htx-postgres-data' "$TARGET_REPO/compose.yaml"
grep -Fq -- '--check-existing' "$TARGET_REPO/scripts/company/docling_runtime/setup.py"
grep -Fq '!postgres-entrypoint.sh' "$TARGET_REPO/infra/sql/.dockerignore"
while IFS= read -r path; do
    if [ "$MODE" = --installed ]; then
        cmp --silent "$TRANSFER_DIR/$path" "$TARGET_REPO/$path" || {
            echo "Installed file differs; review its merge: $path"; exit 1;
        }
    else
        expected="$(awk -v name="$path" '$2 == name {print $1}' "$TRANSFER_DIR/BASELINE_SHA256SUMS.txt")"
        actual="$(sha256sum "$TARGET_REPO/$path")"
        if [ "${actual%% *}" != "$expected" ] && ! cmp --silent "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"; then
            echo "Live file differs from R9 and R10; compare and merge manually: $path"
            exit 1
        fi
    fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
echo 'PASS: package integrity, SQL prerequisites and source comparison. Runtime/data checks remain separate.'
