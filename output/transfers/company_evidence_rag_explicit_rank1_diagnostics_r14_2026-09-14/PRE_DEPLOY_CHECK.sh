#!/usr/bin/env bash
set -euo pipefail

project_root="${1:-/home/coder/projects/cs-innovation}"
test_file="${project_root}/backend/tests/test_evidence_rag_evaluation.py"
readme_file="${project_root}/backend/app/evaluation_test/evidence_rag/README.md"

for required_file in "${test_file}" "${readme_file}"; do
  test -f "${required_file}" || {
    echo "Missing required R14 file: ${required_file}" >&2
    exit 1
  }
done

grep -q '"returnedSourceId": rank_one.get("sourceId") or None' "${test_file}"
grep -q '"semanticScore": rank_one.get("semanticScore")' "${test_file}"
grep -q '"lexicalScore": rank_one.get("lexicalScore")' "${test_file}"
grep -q '"hybridScore": rank_one.get("hybridScore")' "${test_file}"
grep -q 'Returned source ID: none' "${test_file}"
grep -q 'semantic=unavailable, lexical=unavailable, hybrid=unavailable' "${test_file}"
grep -q 'DEFAULT_CASES_PATH = EVALUATION_DIR / "evaluation_cases.json"' "${test_file}"

python -m py_compile "${test_file}"

echo "R14 preflight passed. Run the focused evaluator tests, rebuild backend, and recreate backend and memory-worker."
