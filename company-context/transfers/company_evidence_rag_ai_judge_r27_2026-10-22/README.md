# Optional AI retrieval precision — R27

Prepared October 22, 2026. Evidence-first routing/document-profile RAG family.
This is an **additive, non-cumulative** overlay requiring R26, R25 and their
baseline: evidence R5–R19, R22 (incorporating R20/R21), R23/R24, AI-agent R1–R6
and Docling R9/R10, or verified equivalent merged state. Earlier family source
records were reviewed. Earlier packages are retained unchanged.

Report v22 keeps one search, default/maximum ten, compact hit ranks, and silent
report-file output. Its summary adds coverage, answer MRR, human-reviewed
precision and optional AI-estimated precision. No test-case changes are needed.
Hit rate/coverage/answer MRR remain deterministic phrase metrics. The optional
judge labels passage relevance only; it does not generate an answer or assess
faithfulness, corpus recall or end-to-end graph chat.

## Package scope

Deploy these ten files from `FILES_TO_COPY.txt` together:

1. `backend/app/evaluation_test/evidence_rag/cases.py`
2. `backend/app/evaluation_test/evidence_rag/metrics.py`
3. `backend/app/evaluation_test/evidence_rag/runner.py`
4. `backend/app/evaluation_test/evidence_rag/scoring.py`
5. `backend/app/evaluation_test/evidence_rag/relevance/__init__.py`
6. `backend/app/evaluation_test/evidence_rag/relevance/cache.py`
7. `backend/app/evaluation_test/evidence_rag/relevance/contract.py`
8. `backend/app/evaluation_test/evidence_rag/relevance/runtime.py`
9. `backend/app/evaluation_test/evidence_rag/relevance/service.py`
10. `backend/app/services/ai_model/ai_clients.py`

The company provider-neutral text client adds a structured evaluation purpose
and per-instance quiet logging; other consumers retain default behavior. Its
existing model routing, credentials, TLS, token settings and retry behavior
are preserved. Compare this shared file particularly carefully with live edits.
No dependencies, settings, private cases, reports, credentials, migrations,
deployment files, tests or JSON members are bundled. Nothing needs renaming.
Transfer-only files are this README, preflight.py, FILES_TO_COPY.txt,
BASELINE_SHA256.txt and SHA256SUMS.txt. Tests remain in company_code.

## Stage, inspect and copy individual files

The ZIP is transport only. Extract **outside** the live checkout:

```sh
mkdir -p "$HOME/transfer-staging"
unzip /path/to/company_evidence_rag_ai_judge_r27_2026-10-22.zip -d "$HOME/transfer-staging"
TRANSFER_DIR="$HOME/transfer-staging/company_evidence_rag_ai_judge_r27_2026-10-22"
TARGET_REPO="$HOME/projects/cs-innovation"  # verify the actual live checkout

python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Preflight is read-only, standard-library-only, and checks hashes, syntax,
provider neutrality and the R25/R26 retrieval/client prerequisites. It does not
read private settings or call databases/models. `REVIEW` means compare and merge
newer live edits. Missing prerequisite contracts fail. Review all ten paths,
including any existing same-name files. Back up and copy only after comparison;
omit manually merged files from this loop:

```sh
BACKUP_DIR="$HOME/transfer-backups/evaluator-r27-$(date +%Y%m%d-%H%M%S)"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    mkdir -p "$BACKUP_DIR/$(dirname "$path")"
    cp -p "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
```

No migration, re-ingestion, index rebuild, dependency installation, private
setting replacement or volume operation is needed.

## Enable and save to the selected report

AI judging defaults **off**. Enable it per run; it uses the existing runtime
`AI_VERIFIER_MODEL` and company OpenAI-compatible endpoint. Optionally add
`-e EVIDENCE_RAG_EVALUATION_JUDGE_MODEL=your-existing-alias` for an evaluator-only
override. Do not change global model assignments. Verify the actual verifier
alias in your private deployment rather than assuming an old documented name.

This runs and copies the report to your selected host file without printing
the report on the terminal; errors remain on stderr:

```sh
cd "$TARGET_REPO"
mkdir -p backend/evaluation_reports
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=0 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/aps-baseline.json \
  backend python -m app.evaluation_test.evidence_rag.runner
evaluation_status=$?

# A judge failure still saves deterministic results. Copy only a report written
# by this run: verify generatedAt if the process reported an input/write error.
# Do the following after a successful run, or after confirming a partial report.
if [ "$evaluation_status" -eq 0 ]; then
  docker compose exec -T backend \
    cat /app/data/evidence_uploads/evaluation-reports/aps-baseline.json \
    > backend/evaluation_reports/aps-baseline.json.tmp &&
  mv backend/evaluation_reports/aps-baseline.json.tmp backend/evaluation_reports/aps-baseline.json
fi
```

Keep your existing case path and scope. Optional `EVIDENCE_RAG_EVALUATION_CASES`
and `EVIDENCE_RAG_EVALUATION_SCOPE` still apply. To disable AI later explicitly
pass `-e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0`. Set verbose=1 for full diagnostics.

## Reading scores

All quality scores are 0–1; higher is better. The macro averages are:

- `hitRate`: cases with every distinct expected phrase found / completed answer cases.
- `coverage`: average fraction of distinct expected phrases found.
- `answerMrr`: average reciprocal first complete-answer prefix rank; misses are zero.
- `reviewedPrecisionAtK`: distinct relevant IDs / K from complete human labels;
  null without labels. Existing human labels are never changed or blended with AI.
- `aiPrecisionAtK`: the same fixed-K calculation from AI relevance decisions,
  with separate scored/unscored/uncertain/error counts. Present only when enabled.

For example: a rank-3 complete hit contributes coverage=1 and answer MRR=0.3333.
If three distinct passages among the ten are relevant, AI precision is 0.3.
Missing slots stay in the denominator. Errors and negative inspection cases
are excluded from answer quality; check `scoredAnswerCases` and error counts.
Use answer MRR for the primary ranking comparison alongside the other scores;
no blended, opaque overall score is introduced.

Precision requires inspecting every returned passage up to ten, including
those after an early literal hit. The model judges unique passages sequentially
in batches of five, normally at most two uncached batches per case. The existing
text client allows one application-level transient retry for these calls;
provider SDK policy can add transport attempts. Normal provider token/quota
costs apply; no new account or evaluation service is required. `batchRequests`
counts judge batches rather than internal retries. Search and judge latencies
are separate. A case with no retrieved passages scores zero without a call.

The judge receives question, expected facts and passage text/section/citation,
without retrieval scores or manual labels. Relevant decisions need a quote
validated against that passage. Uncertain or invalid/failed judgments make the
case AI precision null, not zero. Errors are sanitized and failed batches are
not cached. Schema/quote checks do not guarantee that model relevance is correct.
Spot-check a small human-reviewed sample. Compare runs with the same cases,
corpus, K, model and rubric and inspect scored/unscored counts.

## Private details and cache

Beside the report inside the persistent evidence-upload volume:

- `aps-baseline.judge-details.json`: full per-case decisions, text, IDs, reasons,
  quotes and model/rubric diagnostics. Compact main results retain only hit rank
  or miss details. Copy this sidecar separately if you want to inspect it locally.
- `.relevance-judge-cache.json`: validated judgments keyed by exact model, route
  fingerprint, rubric, scope, question/facts and passage content. Repeated runs
  reuse decisions; changes invalidate affected entries. Uncertain decisions are
  also cached. Deliberately remove the cache to request fresh judgments.

These contain private evidence and must stay out of Git and transfer archives.
Atomic writes remove temporary files after replacement. Judge/cache/detail
write failures print errors and return nonzero; deterministic results are still
saved where possible. Invalid input/search/report-write failures are also
nonzero. A low metric or a valid uncertain decision alone does not fail execution.

## Verification and rollback

Local: 101 tests passed; company: 107 tests passed. Two private/live tests skip
in each environment. Tests cover batching, cache reuse/invalidation/corruption,
schema/identity/quote validation, failures, model routing, quiet text calls,
human/AI separation, deterministic scores and the company retrieval adapter.
Preflight passed before and after a rehearsal over the actual R23/R24/R25/R26
source contracts; transferred code scored a synthetic case and reused its
persisted judgments without database or provider access. Baseline hashes are
from the pre-edit reference snapshot; an R26 checkout can still need REVIEW.
Live provider judging, measured quality and company deployment remain unverified.

Verify reportVersion=22, reportDetail=compact, retrievalLimit=10, backendCounts,
zero retrieval/judge/cache errors, and expected model/rubric metadata. Backend
counts establish whether this particular run used OpenSearch or fallback.
For rollback, disable the AI flag immediately. To restore the old schema,
restore the four backed-up existing files and remove only the six newly added
files if they did not exist before this transfer, then rebuild/recreate the
shared image consumers. Retain cases, private artifacts, settings and volumes.
