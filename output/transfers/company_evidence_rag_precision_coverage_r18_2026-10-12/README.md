# Evidence RAG precision and combined coverage — R18

Date: 2026-10-12. Family: evidence-first routing and document-profile RAG.
This is a narrow additive transfer, not cumulative or standalone. It requires
R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16 and R17, or their verified
equivalent merged state. R5 incorporates R4's routing foundation. Earlier
available R2-R17 references were reviewed; none of their unrelated production
files is carried forward. R15 provides the search/filter contract, R16 the
standalone evaluator, and R17 the unchanged diagnostics.py coverage helper.

## What changes

The existing report command now saves numeric precision, combined retrieved
phrase coverage, Rank-1 context phrase coverage, and generated-answer phrase
coverage. Every returned passage retains its full text, source/citation,
semantic/lexical/hybrid scores, reviewed relevance, duplicate flag, and whether
it was used for generation. The console prints the same useful diagnostics.

No retrieval ranking, ingestion, model prompts/settings, database schemas or
Rank-1 pass/fail rules change. No re-ingestion or new dependency is required.
Old case files work; unreviewed precision reports null / n/a, never an invented
accuracy score. Coverage remains literal phrase matching, not semantic
correctness or faithfulness. Hybrid scores remain ranking signals, not
probabilities. No LLM judge or Ragas dependency is introduced.

## Exact included files

Only these three production files go into the target checkout:

- backend/app/evaluation_test/evidence_rag/cases.py
- backend/app/evaluation_test/evidence_rag/metrics.py
- backend/app/evaluation_test/evidence_rag/runner.py

Transfer-only: README.md, FILES_TO_COPY.txt, preflight.py, MANIFEST.sha256.
No tests, filled cases, sample reports, uploads, credentials, environment files,
certificates, provider clients, dependencies or deployment files are packaged.
The two updated test files and evaluator documentation remain in the local
repository and company_code snapshot. Old R16 unit tests that assert the entire
report dictionary may need the snapshot's current assertions; the standalone
live command below does not require pytest or those tests.

## Stage, compare, copy

Carry the ZIP or loose folder to a staging directory outside the company
checkout. Extract the ZIP there, never over the repository. Example:

```sh
mkdir -p /home/coder/transfers
unzip /home/coder/company_evidence_rag_precision_coverage_r18_2026-10-12.zip -d /home/coder/transfers
TRANSFER_DIR=/home/coder/transfers/company_evidence_rag_precision_coverage_r18_2026-10-12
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

Set TARGET_REPO to the actual live checkout. The latest handover identifies
~/projects/cs-innovation, while earlier sessions used ~/projects/systems.
If comparison shows newer/conflicting edits, manually merge that file instead
of using the unchanged copy loop. Otherwise:

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"
cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
```

The preflight verifies package hashes, syntax, scoring smoke checks, required
R15-R17 contracts and active company provider boundaries. Preserve company TLS,
Nexus, model assignments, private case files, reports and all named volumes.

## Label precision

Run existing private cases first and inspect the returned passage text. In each
answer case in backend/app/evaluation_test/evidence_rag/evaluation_cases.json,
add reviewed judgments for every returned source/chunk pair. For example:

```json
"relevanceJudgments": [
  {"sourceId": "actual-source-id", "chunkId": "actual-useful-chunk-id", "relevant": true},
  {"sourceId": "actual-source-id", "chunkId": "actual-wrong-passage-id", "relevant": false}
]
```

These are illustrative IDs, not a ready-to-run case. A matching source or high
hybrid score does not prove passage relevance. Unknown passages stay unjudged;
review new candidates when comparing strategies or after re-indexing. Keep a
held-out reviewed dataset for credible comparisons. expectedChunkIds remains
an optional strict Rank-1 assertion; it is not a substitute for these labels.

## Run and save a new report

Run from the company checkout after applying the files:

```sh
docker compose exec \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=5 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/aps-baseline-r18.json \
  backend python -m app.evaluation_test.evidence_rag.runner

mkdir -p backend/evaluation_reports
docker compose exec backend cat /app/data/evidence_uploads/evaluation-reports/aps-baseline-r18.json > backend/evaluation_reports/aps-baseline-r18.json
```

Use a new filename for each comparison. A case failure returns exit status 1
after saving the report; a traceback identifies a runtime problem. Reports
remain private in the upload volume; checkout copies belong in the ignored
backend/evaluation_reports directory. Do not commit or transfer filled cases
or reports.

## Read the scores

Per case under results[].metrics:

- precisionAtK.score: unique reviewed-relevant passages in the first K slots
  divided by K (5 by default), even if fewer results are returned.
- precisionAtK.precisionAmongReturned: the same numerator divided by actual
  returned count; null when no chunks are returned.
- precisionAtK.status: scored, unlabelled, incomplete_labels or not_applicable.
  Every returned passage must have a reviewed label before precision is scored.
  An answer case with supplied judgments and no results scores zero. Missing
  judgment fields produce null; an explicitly empty list with nonempty results
  is incomplete. Negative cases do not enter precision averages.
- retrievedPhraseCoverageAtK.score: distinct required phrases present across
  the returned passages / total distinct required phrases. Repeated phrases
  count once; a phrase must occur inside one passage, not across concatenated
  passage fragments.
- generationContextPhraseCoverage.score: the same coverage for Rank 1 only.
- generatedAnswerPhraseCoverage.score: phrase coverage in the generated
  answer; null on generation failure, with a separate generation error count.
- passageReciprocalRankAtK: 1 / first relevant rank; zero for a fully judged
  miss and null when labels are incomplete.

Summaries under summary.qualityMetrics.byK["5"] are macro averages per case,
with scoredCaseCount and unscoredCaseCount for every metric. Other configured
K values are named/grouped correctly. Insufficient-evidence cases have no
required phrases and coverage remains null, not a vacuous 100%.

The previous summary.answerSpanCoverage remains the micro-average generated
phrase metric. Legacy answerSourceRecallAt1/3/5 keys are any-expected-source hit
rates; their console names now state this explicitly. They are not multi-source
recall. No hybrid-score average is presented as quality. A 100% phrase score
does not establish absence of contradictions or additional unsupported claims.

## Verification and limits

Local focused tests cover the R17 report behavior and R18 precision, split
facts, missing/partial labels, source/chunk identity, duplicates, empty results,
changed K, provider failures, invalid labels, aggregation denominators, JSON
export, console diagnostics and saving failed reports before nonzero exit.
All 28 focused tests pass in both the local repository and company snapshot.
Tests use synthetic evidence and no database/model calls. Company deployment
and live benchmark accuracy remain unverified.
