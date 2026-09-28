#!/usr/bin/env sh
# Verify the complete R5 evidence-review and separate-status frontend contract.
set -eu

project_root=${1:-/home/coder/projects/cs-innovation}
hook="$project_root/frontend/src/hooks/useEvidenceImport.ts"
panel="$project_root/frontend/src/components/import/EvidenceImportPanel.tsx"
css="$project_root/frontend/src/styles/controls.css"

for file in "$hook" "$panel" "$css"; do
  if [ ! -f "$file" ]; then
    echo "Missing required R5 frontend source: $file" >&2
    exit 1
  fi
done

if ! grep -q 'ingestionStatus' "$hook" \
  || ! grep -q 'summaryStatus' "$hook" \
  || ! grep -q 'setIngestionStatus' "$hook" \
  || ! grep -q 'setSummaryStatus' "$hook"; then
  echo "Evidence hook is missing independent ingestion and summary status streams." >&2
  exit 1
fi

if ! grep -q 'classificationStatus' "$panel" \
  || ! grep -q 'evidence-classification-unavailable' "$panel" \
  || ! grep -q 'evidence-section-preview' "$panel" \
  || ! grep -q 'ingestionStatus' "$panel" \
  || ! grep -q 'summaryStatus' "$panel"; then
  echo "Evidence panel is missing R5 review behavior or separated status placement." >&2
  exit 1
fi

if ! grep -q 'evidence-classification-unavailable' "$css" \
  || ! grep -q 'evidence-section-preview' "$css"; then
  echo "Evidence CSS is missing the R5 review styles." >&2
  exit 1
fi

echo "R5 evidence-review frontend and separate-status source checks passed."
