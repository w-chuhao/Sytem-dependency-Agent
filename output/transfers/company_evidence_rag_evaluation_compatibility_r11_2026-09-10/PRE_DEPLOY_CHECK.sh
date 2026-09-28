#!/usr/bin/env bash
set -euo pipefail

project_root="${1:-/home/coder/projects/cs-innovation}"
required_files=(
  "backend/app/evaluation_test/evidence_rag/cases.py"
  "backend/tests/test_evidence_rag_evaluation.py"
)

for relative_path in "${required_files[@]}"; do
  test -f "${project_root}/${relative_path}" || {
    echo "Missing required R10 prerequisite file: ${relative_path}" >&2
    exit 1
  }
done

rg -n -i 'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' \
  "${project_root}/backend/app/evaluation_test/evidence_rag" && {
  echo "Company evaluator source still contains Gemini-specific code. Resolve it before applying R11." >&2
  exit 1
} || true

grep -q 'answer_generator: Any | None = None' "${project_root}/backend/app/evaluation_test/evidence_rag/cases.py"
grep -q 'EVALUATION_DIR.is_dir' "${project_root}/backend/tests/test_evidence_rag_evaluation.py"

python -m py_compile \
  "${project_root}/backend/app/evaluation_test/evidence_rag/cases.py" \
  "${project_root}/backend/tests/test_evidence_rag_evaluation.py"

echo "R11 preflight passed. Merge the R11 files with the live checkout, then rebuild backend and memory-worker."
