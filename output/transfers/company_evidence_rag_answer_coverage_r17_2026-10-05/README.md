# Evidence-RAG answer-coverage diagnostics - R17

Date: 2026-10-05. Family: evidence-first routing and document-profile RAG.
This is an additive, non-cumulative overlay, not a standalone evaluator.
The company checkout must already contain R5, R6, R7, R8, R9, R10, R11,
R12, R13, R14, R15, and R16 (or their verified equivalent merged state).
R5 incorporates the earlier R4 routing foundation. R15 supplies filters,
top-K retrieval and the standalone runner; R16 supplies the matching evaluator
entrypoint. No earlier production files are carried forward in this package.

## What changes

- Each retrieved rank reports full/partial/none expected-phrase coverage,
  found/missing phrases, text character count, section, and full passage text.
- No-answer cases without expected phrases report unlabelled coverage.
- firstFullAnswerRank distinguishes answer-bearing passages from merely matching
  the expected source. generatedAnswerCoverage exposes model-output omissions.
- retrievalPassed and generationPassed remain separate in the saved report.
- The console shows per-rank coverage and missing generated-answer phrases.

Scoring, retrieval, prompts, Rank-1-only generation, model/provider settings,
and stored documents are unchanged. No re-ingestion is required. Coverage is
literal substring matching after case/whitespace normalization, not semantic
correctness or claim grounding. Extra surrounding text does not cause a phrase
match to fail. Equivalent wording can still fail existing phrase assertions.

## Exact archive contents

Production files listed in FILES_TO_COPY.txt:

- backend/app/evaluation_test/evidence_rag/runner.py
- backend/app/evaluation_test/evidence_rag/diagnostics.py

Transfer-only files:

- README.md
- FILES_TO_COPY.txt
- MANIFEST.sha256
- preflight.py

Tests and evaluator documentation were updated in company_code/ for local
reference but are intentionally excluded from this narrow ZIP. No private
cases, reports, uploads, credentials, environment files, model clients/settings,
certificates, migrations, frontend or deployment configuration are included.

## Stage, compare, copy

The ZIP is transport only. Extract outside the company repository:

```sh
mkdir -p /home/coder/transfers
unzip /home/coder/company_evidence_rag_answer_coverage_r17_2026-10-05.zip -d /home/coder/transfers
TRANSFER_DIR=/home/coder/transfers/company_evidence_rag_answer_coverage_r17_2026-10-05
TARGET_REPO=/home/coder/projects/cs-innovation
python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    echo "New file: $path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

If the comparison reveals newer/conflicting live edits, manually merge those
files instead of using the copy loop unchanged. Otherwise copy both listed paths:

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"
cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
```

Keep the existing company gateway, TLS/Nexus configuration, private case file,
reports and named volumes. No settings or data changes are required.

## Verify using the existing private cases

Use a new report filename to preserve the previous baseline:

```sh
cd "$TARGET_REPO"
docker compose exec -e EVIDENCE_RAG_EVALUATION_LIMIT=5 -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/aps-baseline-r17.json backend python -m app.evaluation_test.evidence_rag.runner
docker compose exec backend python -m json.tool /app/data/evidence_uploads/evaluation-reports/aps-baseline-r17.json
```

A benchmark exit status of 1 can mean failed cases with a successfully written
report. A traceback instead requires checking the provider/database/runtime error.
Inspect retrievedTopK[].answerCoverage, matchedAnswerSpans, missingAnswerSpans,
firstFullAnswerRank, generatedAnswerCoverage, retrievalPassed and generationPassed.
The old report cannot acquire these fields automatically; rerun the evaluator.

Local verification: source compilation, offline stubbed-service regression
checks, package hashes and ZIP membership. Full pytest was unavailable in the
usable local Python environment. The new tests remain in company_code/backend/
tests/test_evidence_rag_evaluation.py and are not included here. Existing R16
report-format unit assertions may require updates for added fields; live case
scoring remains unchanged. No company gateway call or deployment was performed.
