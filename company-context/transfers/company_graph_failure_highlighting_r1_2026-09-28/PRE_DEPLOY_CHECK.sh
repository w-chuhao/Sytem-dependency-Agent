#!/usr/bin/env sh
# Verify the R1 graph failure-highlighting frontend contract.
set -eu

project_root=${1:-/home/coder/projects/cs-innovation}
status_file="$project_root/frontend/src/graph/status.ts"
stylesheet_file="$project_root/frontend/src/graph/stylesheet.ts"
theme_file="$project_root/frontend/src/styles/theme.css"

for file in "$status_file" "$stylesheet_file" "$theme_file"; do
  if [ ! -f "$file" ]; then
    echo "Missing required graph frontend source: $file" >&2
    exit 1
  fi
done

if ! grep -q 'if (id === selected) return "down"' "$status_file"; then
  echo "Graph status mapping does not mark the investigated failure as down." >&2
  exit 1
fi

if ! grep -q "node\[status = 'down'\]" "$stylesheet_file" \
  || ! grep -q 'nodeSelectedBg' "$stylesheet_file"; then
  echo "Graph stylesheet is missing the down-node red style." >&2
  exit 1
fi

if ! grep -q -- '--cy-node-selected-bg: #dc2626' "$theme_file" \
  || ! grep -q -- '--cy-node-affected-bg: #fef3c7' "$theme_file" \
  || ! grep -q -- '--cy-node-affected-border: #f59e0b' "$theme_file"; then
  echo "Graph theme does not distinguish red down nodes from amber affected nodes." >&2
  exit 1
fi

echo "Graph failure-highlighting R1 source checks passed."
