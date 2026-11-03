#!/usr/bin/env bash
set -euo pipefail

project_root="${1:-/home/coder/projects/cs-innovation}"
test_file="${project_root}/backend/tests/test_evidence_rag_evaluation.py"
readme_file="${project_root}/backend/app/evaluation_test/evidence_rag/README.md"

test -f "${test_file}" || {
  echo "Missing R11 evaluator test: backend/tests/test_evidence_rag_evaluation.py" >&2
  exit 1
}
test -f "${readme_file}" || {
  echo "Missing evidence-RAG evaluator README." >&2
  exit 1
}

grep -q 'DocumentOnlyAnswerGenerator' "${test_file}"
grep -q 'def _compact_result' "${test_file}"
grep -q 'retrievedRank1' "${test_file}"
python -m py_compile "${test_file}"

echo "R12 preflight passed. Rebuild backend, recreate backend and memory-worker, then run the live evaluator."
