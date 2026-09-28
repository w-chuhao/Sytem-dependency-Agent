#!/usr/bin/env bash
set -euo pipefail

project_root="${1:-/home/coder/projects/cs-innovation}"
required_files=(
  "backend/app/evaluation_test/evidence_rag/cases.py"
  "backend/app/evaluation_test/evidence_rag/README.md"
)

for relative_path in "${required_files[@]}"; do
  test -f "${project_root}/${relative_path}" || {
    echo "Missing required R6/R7/R8 prerequisite file: ${relative_path}" >&2
    exit 1
  }
done

rg -n -i 'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' \
  "${project_root}/backend/app/evaluation_test/evidence_rag" && {
  echo "Company evaluator source still contains Gemini-specific code. Resolve it before applying R9." >&2
  exit 1
} || true

grep -q 'def evaluate_case' "${project_root}/backend/app/evaluation_test/evidence_rag/cases.py"
grep -q 'EVIDENCE_RAG_EVALUATION_REPORT' "${project_root}/backend/tests/test_evidence_rag_evaluation.py"

python -m py_compile "${project_root}/backend/app/evaluation_test/evidence_rag/cases.py"

echo "R9 preflight passed. Merge the R9 evaluator files with the live checkout, then rebuild backend and memory-worker."
