#!/usr/bin/env sh
set -eu

target=${1:?Usage: PRE_DEPLOY_CHECK.sh /path/to/live/company/checkout}

for path in \
  backend/app/evaluation_test/evidence_rag/cases.py \
  backend/tests/test_evidence_rag_evaluation.py; do
  if [ ! -f "$target/$path" ]; then
    echo "Missing required R5 evaluator path: $target/$path" >&2
    exit 1
  fi
done

if ! grep -q "def evaluate_case" "$target/backend/app/evaluation_test/evidence_rag/cases.py"; then
  echo "The live evaluator does not expose evaluate_case; reconcile R5 before applying R6." >&2
  exit 1
fi

if [ -f "$target/backend/app/evaluation_test/evidence_rag/evaluation_cases.json" ]; then
  echo "Existing company-local evaluation_cases.json detected; R6 will not replace it."
else
  echo "No filled evaluation_cases.json found; copy the supplied sample after applying R6."
fi

echo "R6 preflight passed. Compare and merge the included files before rebuilding."
