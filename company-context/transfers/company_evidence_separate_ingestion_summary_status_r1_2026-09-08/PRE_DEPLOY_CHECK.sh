#!/usr/bin/env sh
# Confirm the two independent frontend status streams before rebuilding.
set -eu

project_root=${1:-/home/coder/projects/cs-innovation}
hook="$project_root/frontend/src/hooks/useEvidenceImport.ts"
panel="$project_root/frontend/src/components/import/EvidenceImportPanel.tsx"

for file in "$hook" "$panel"; do
  if [ ! -f "$file" ]; then
    echo "Missing required evidence-import source: $file" >&2
    exit 1
  fi
done

if ! grep -q 'ingestionStatus' "$hook" \
  || ! grep -q 'summaryStatus' "$hook" \
  || ! grep -q 'setIngestionStatus' "$hook" \
  || ! grep -q 'setSummaryStatus' "$hook"; then
  echo "Evidence hook does not expose independent ingestion and summary status streams." >&2
  exit 1
fi

if ! grep -q 'ingestionStatus' "$panel" \
  || ! grep -q 'summaryStatus' "$panel" \
  || ! grep -q 'Summary' "$panel"; then
  echo "Evidence panel does not render independent ingestion and summary status streams." >&2
  exit 1
fi

echo "Evidence ingestion and AI-summary status source checks passed."
