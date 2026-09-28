#!/usr/bin/env sh
# Verify the provider-neutral R5 source contract before rebuilding company services.
set -eu

project_root=${1:-/home/coder/projects/cs-innovation}
app_root="$project_root/backend/app"
requirements="$project_root/backend/requirements.txt"
environment_example="$project_root/backend/.env.example"
client="$app_root/services/ai_model/ai_clients.py"
evidence_service="$app_root/services/evidence/service.py"
evidence_panel="$project_root/frontend/src/components/import/EvidenceImportPanel.tsx"
evidence_css="$project_root/frontend/src/styles/controls.css"
workflow="$app_root/services/ai_agent/langgraph_workflow/workflow.py"

for file in "$client" "$evidence_service" "$evidence_panel" "$evidence_css" "$workflow"; do
  if [ ! -f "$file" ]; then
    echo "Missing required R5 source: $file" >&2
    exit 1
  fi
done

if grep -R -n -E 'Gemini(Text|Embedding)Client|from .*gemini' "$app_root" --include='*.py' \
  || grep -n -E 'GEMINI_|google-genai|langchain-google-genai' "$requirements" "$environment_example" 2>/dev/null; then
  echo "Legacy Gemini provider references remain in active company source. Resolve them before rebuilding." >&2
  exit 1
fi

if ! grep -q 'evidence document section classification' "$client" \
  || ! grep -q 'max_output_tokens: int | None = None' "$client" \
  || ! grep -q 'response_format' "$client"; then
  echo "AITextClient is missing R5 structured-classification support." >&2
  exit 1
fi

if ! grep -q 'SECTION_CLASSIFICATION_MAX_SECTIONS_PER_BATCH = 8' "$evidence_service" \
  || ! grep -q 'SECTION_CLASSIFICATION_ATTEMPTS = 2' "$evidence_service" \
  || ! grep -q 'max_output_tokens=4096' "$evidence_service" \
  || ! grep -q 'classificationStatus' "$evidence_service"; then
  echo "EvidenceService is missing R5 batching, retry, or safe-fallback behavior." >&2
  exit 1
fi

if ! grep -q 'evidence-classification-unavailable' "$evidence_panel" \
  || ! grep -q 'evidence-section-preview' "$evidence_css"; then
  echo "Evidence review UI is missing R5 unavailable-state behavior." >&2
  exit 1
fi

if ! grep -q 'from \.\.\.ai_model import AITextClient' "$workflow"; then
  echo "Workflow does not import provider-neutral AITextClient: $workflow" >&2
  exit 1
fi

echo "R5 provider-neutral, classification, UI, and workflow source checks passed."
