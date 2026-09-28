#!/usr/bin/env bash
set -euo pipefail

project_root="${1:-/home/coder/projects/cs-innovation}"
test_file="${project_root}/backend/tests/test_evidence_rag_evaluation.py"

test -f "${test_file}" || {
  echo "Missing R12 evaluator test: backend/tests/test_evidence_rag_evaluation.py" >&2
  exit 1
}

grep -q 'DEFAULT_CASES_PATH = EVALUATION_DIR / "evaluation_cases.json"' "${test_file}"
grep -q 'def test_evidence_rag_cases_have_a_valid_contract' "${test_file}"
if grep -q 'load_cases(SAMPLE_CASES_PATH)' "${test_file}"; then
  echo "The evaluator still loads the sample case file." >&2
  exit 1
fi
python -m py_compile "${test_file}"

echo "R13 preflight passed. Rebuild backend, recreate backend and memory-worker, then run the live evaluator."
