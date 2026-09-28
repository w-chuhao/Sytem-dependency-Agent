#!/usr/bin/env sh
set -eu

root=${1:?Usage: ./PRE_DEPLOY_CHECK.sh /path/to/cs-innovation}

require() {
  file=$1
  pattern=$2
  if ! rg -q -- "$pattern" "$root/$file"; then
    echo "Missing expected contract: $file :: $pattern" >&2
    exit 1
  fi
}

require backend/app/api/evidence_routes.py 'systemIds: list\[str\]'
require backend/app/repositories/evidence_repository.py 'def child_sources'
require backend/app/services/evidence/service.py 'def _reused_source_preview'
require backend/app/services/evidence/service.py 'Select at least one subject system'
require frontend/src/api/evidenceApi.ts 'systemIds: string\[\]'
require frontend/src/components/import/EvidenceImportPanel.tsx 'Subject systems for this memory'
require frontend/src/components/import/EvidenceImportPanel.tsx 'promotionSystemIds'
require frontend/src/hooks/useEvidenceImport.ts 'systemIds, selectedReferences'

if rg -n -i --glob '*.py' --glob 'requirements*.txt' \
  'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' \
  "$root/backend/app" "$root/backend/requirements.txt"; then
  echo 'Active company source still contains Gemini-specific references.' >&2
  exit 1
fi

echo 'Pre-deploy checks passed.'
