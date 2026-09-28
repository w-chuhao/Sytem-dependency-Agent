#!/usr/bin/env bash
set -euo pipefail

if [ "${1:-}" != "--create-empty-volumes" ]; then
    echo "Usage: $0 --create-empty-volumes" >&2
    echo "This creates missing empty volumes only; it never deletes existing data." >&2
    exit 2
fi

command -v podman >/dev/null 2>&1 || {
    echo "podman is required." >&2
    exit 1
}

graph_root="$(podman info --format '{{.Store.GraphRoot}}')"
case "$graph_root" in
    /tmp|/tmp/*)
        echo "Refusing to create persistent volumes under ephemeral graphroot: $graph_root" >&2
        echo "Configure a persistent graphroot under /home/coder first." >&2
        exit 1
        ;;
esac

echo "Podman graphroot: $graph_root"
df -h "$graph_root"

available_kib="$(df -Pk "$graph_root" | awk 'NR == 2 {print $4}')"
recommended_kib=$((5 * 1024 * 1024))
if [ "$available_kib" -lt "$recommended_kib" ]; then
    echo "WARNING: less than 5 GiB is free on the graphroot filesystem." >&2
    echo "Expand or clean the persistent disk before significant ingestion." >&2
fi

for volume_name in \
    cs-innovation_htx-postgres-data \
    cs-innovation_htx-neo4j-data \
    cs-innovation_htx-neo4j-logs \
    cs-innovation_evidence_uploads
do
    if podman volume exists "$volume_name"; then
        echo "PRESERVED: $volume_name"
    else
        podman volume create "$volume_name" >/dev/null
        echo "CREATED: $volume_name"
    fi
done

echo "External volumes are ready. No existing volume was removed or replaced."
