#!/usr/bin/env bash
set -euo pipefail

project_root="${1:-/home/coder/projects/cs-innovation}"
required_files=(
  "backend/app/evaluation_test/evidence_rag/__init__.py"
  "backend/app/evaluation_test/evidence_rag/cases.py"
  "backend/app/evaluation_test/evidence_rag/README.md"
  "backend/tests/test_evidence_rag_evaluation.py"
)

for relative_path in "${required_files[@]}"; do
  test -f "${project_root}/${relative_path}" || {
    echo "Missing required R6-R9 prerequisite file: ${relative_path}" >&2
    exit 1
  }
done

rg -n -i 'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' \
  "${project_root}/backend/app/evaluation_test/evidence_rag" && {
  echo "Company evaluator source still contains Gemini-specific code. Resolve it before applying R10." >&2
  exit 1
} || true

grep -q 'class DocumentOnlyAnswerGenerator' "${project_root}/backend/app/evaluation_test/evidence_rag/cases.py"
grep -q 'limit: int = 1' "${project_root}/backend/app/evaluation_test/evidence_rag/cases.py"

python -m py_compile \
  "${project_root}/backend/app/evaluation_test/evidence_rag/__init__.py" \
  "${project_root}/backend/app/evaluation_test/evidence_rag/cases.py"

echo "R10 preflight passed. Merge the R10 evaluator files with the live checkout, then rebuild backend and memory-worker."
