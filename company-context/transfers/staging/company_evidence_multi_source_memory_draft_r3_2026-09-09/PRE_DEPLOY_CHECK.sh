#!/usr/bin/env sh
set -eu

root=${1:?Usage: ./PRE_DEPLOY_CHECK.sh /path/to/live/checkout}

require() {
  file=$1
  pattern=$2
  if ! rg -q -- "$pattern" "$root/$file"; then
    echo "Missing expected R3 contract: $file ($pattern)" >&2
    exit 1
  fi
}

require backend/app/api/evidence_routes.py 'sourceIds: list\[str\]'
require backend/app/services/evidence/service.py 'def _draft_source_batches'
require backend/app/services/evidence/service.py 'promotionSourceIds'
require frontend/src/api/evidenceApi.ts 'generateEvidenceMemoryDraft'
require frontend/src/hooks/useEvidenceImport.ts 'sourceIds'
require frontend/src/components/import/EvidenceImportPanel.tsx 'Evidence sources included in memory draft'
require frontend/src/components/import/EvidenceImportPanel.tsx 'promotionSourceIds'

if rg -n -i --glob '*.py' --glob 'requirements*.txt' \
  'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' \
  "$root/backend/app" "$root/backend/requirements.txt"; then
  echo 'Gemini-specific active company source found; resolve it before deployment.' >&2
  exit 1
fi

echo 'R3 preflight passed.'
