#!/usr/bin/env sh
set -eu

TARGET=${1:-/home/coder/projects/cs-innovation}
PACKAGE_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
FILES_TO_COPY="$PACKAGE_DIR/FILES_TO_COPY.txt"

if [ ! -f "$FILES_TO_COPY" ]; then
  echo "Package file list is missing: $FILES_TO_COPY" >&2
  exit 1
fi

required_target_files="
backend/app/services/evidence/retrieval.py
backend/app/evaluation_test/evidence_rag/cases.py
backend/tests/test_evidence_rag_evaluation.py
"

for relative_path in $required_target_files; do
  if [ ! -f "$TARGET/$relative_path" ]; then
    echo "Missing prerequisite target file: $TARGET/$relative_path" >&2
    exit 1
  fi
done

grep -q 'MINIMUM_SEMANTIC_SCORE' "$TARGET/backend/app/services/evidence/retrieval.py" || {
  echo "R8 precision controls were not found in the live retrieval service." >&2
  exit 1
}
grep -q 'DocumentOnlyAnswerGenerator' "$TARGET/backend/app/evaluation_test/evidence_rag/cases.py" || {
  echo "R10 document-only answer evaluation was not found." >&2
  exit 1
}
grep -q 'returnedSourceId' "$TARGET/backend/tests/test_evidence_rag_evaluation.py" || {
  echo "R14 explicit Rank-1 diagnostics were not found." >&2
  exit 1
}

while IFS= read -r relative_path; do
  [ -n "$relative_path" ] || continue
  case "$relative_path" in
    /*|../*|*/../*|README.md|MANIFEST.sha256|PRE_DEPLOY_CHECK.sh|FILES_TO_COPY.txt|backend/tests/*)
      echo "Unsafe or transfer-only path in FILES_TO_COPY.txt: $relative_path" >&2
      exit 1
      ;;
  esac
  if [ ! -f "$PACKAGE_DIR/$relative_path" ]; then
    echo "Package file is missing: $relative_path" >&2
    exit 1
  fi
done < "$FILES_TO_COPY"

if command -v python >/dev/null 2>&1; then
  python -m py_compile \
    "$PACKAGE_DIR/backend/app/api/evidence_routes.py" \
    "$PACKAGE_DIR/backend/app/evaluation_test/evidence_rag/__init__.py" \
    "$PACKAGE_DIR/backend/app/evaluation_test/evidence_rag/cases.py" \
    "$PACKAGE_DIR/backend/app/evaluation_test/evidence_rag/runner.py" \
    "$PACKAGE_DIR/backend/app/repositories/evidence_repository.py" \
    "$PACKAGE_DIR/backend/app/services/ai_agent/tools/evidence_search.py" \
    "$PACKAGE_DIR/backend/app/services/evidence/retrieval.py" \
    "$PACKAGE_DIR/backend/app/services/evidence/service.py"
fi

if command -v rg >/dev/null 2>&1; then
  if rg -n 'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' \
    "$PACKAGE_DIR/backend/app" >/dev/null; then
    echo "Forbidden Gemini-specific active source was found in the package." >&2
    exit 1
  fi
fi

echo "R15 pre-deploy checks passed. Compare and merge files before rebuilding."
