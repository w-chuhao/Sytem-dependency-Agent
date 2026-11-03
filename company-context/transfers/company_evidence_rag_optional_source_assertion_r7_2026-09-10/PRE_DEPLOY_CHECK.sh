#!/usr/bin/env sh
set -eu

target=${1:?Usage: PRE_DEPLOY_CHECK.sh /path/to/live/company/checkout}

for path in \
  backend/app/evaluation_test/evidence_rag/cases.py \
  backend/tests/test_evidence_rag_evaluation.py; do
  if [ ! -f "$target/$path" ]; then
    echo "Missing required R6 evaluator path: $target/$path" >&2
    exit 1
  fi
done

if ! grep -q "returnedSystemIds" "$target/backend/app/evaluation_test/evidence_rag/cases.py"; then
  echo "The live evaluator lacks R6 returned-system reporting; apply R6 before R7." >&2
  exit 1
fi

echo "R7 preflight passed. Compare and merge included files before rebuilding."
