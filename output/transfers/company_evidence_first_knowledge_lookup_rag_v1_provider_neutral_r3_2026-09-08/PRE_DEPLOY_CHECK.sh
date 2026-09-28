#!/usr/bin/env sh
# Reject a partial provider-neutral migration before a backend rebuild.
set -eu

project_root=${1:-/home/coder/projects/cs-innovation}
app_root="$project_root/backend/app"
workflow="$app_root/services/ai_agent/langgraph_workflow/workflow.py"
requirements="$project_root/backend/requirements.txt"
environment_example="$project_root/backend/.env.example"

if [ ! -f "$workflow" ]; then
  echo "Missing workflow source: $workflow" >&2
  exit 1
fi

if grep -R -n -E 'Gemini(Text|Embedding)Client|from .*gemini' "$app_root" --include='*.py' \
  || grep -n -E 'GEMINI_|google-genai|langchain-google-genai' "$requirements" "$environment_example" 2>/dev/null; then
  echo "Legacy Gemini provider references remain in active company source. Migrate them to provider-neutral AI clients and AI_* settings before rebuilding." >&2
  exit 1
fi

if ! grep -q 'from \.\.\.ai_model import AITextClient' "$workflow"; then
  echo "Workflow does not import AITextClient: $workflow" >&2
  exit 1
fi

echo "Provider-neutral import check passed."
