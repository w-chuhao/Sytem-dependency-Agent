#!/usr/bin/env bash
set -euo pipefail

project_root="${1:-/home/coder/projects/cs-innovation}"
required_files=(
  "backend/app/services/evidence/document_processor.py"
  "backend/app/services/evidence/retrieval.py"
  "backend/app/services/ai_agent/langgraph_workflow/nodes.py"
  "backend/app/evaluation_test/evidence_rag/cases.py"
)

for relative_path in "${required_files[@]}"; do
  test -f "${project_root}/${relative_path}" || {
    echo "Missing required R5/R6/R7 prerequisite file: ${relative_path}" >&2
    exit 1
  }
done

rg -n -i 'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' \
  "${project_root}/backend/app/services/evidence" \
  "${project_root}/backend/app/services/ai_agent/langgraph_workflow" && {
  echo "Company active source still contains Gemini-specific code. Resolve it before applying R8." >&2
  exit 1
} || true

grep -q 'def _conservative_chunks' "${project_root}/backend/app/services/evidence/document_processor.py"
grep -q 'class EvidenceRetrievalService' "${project_root}/backend/app/services/evidence/retrieval.py"
grep -q 'def _required_evidence_search_action' "${project_root}/backend/app/services/ai_agent/langgraph_workflow/nodes.py"
grep -q 'def evaluate_case' "${project_root}/backend/app/evaluation_test/evidence_rag/cases.py"

python -m py_compile \
  "${project_root}/backend/app/services/evidence/document_processor.py" \
  "${project_root}/backend/app/services/evidence/retrieval.py" \
  "${project_root}/backend/app/services/ai_agent/langgraph_workflow/nodes.py" \
  "${project_root}/backend/app/evaluation_test/evidence_rag/cases.py"

echo "R8 preflight passed. Merge the R8 files with the live checkout, then rebuild backend and memory-worker."
