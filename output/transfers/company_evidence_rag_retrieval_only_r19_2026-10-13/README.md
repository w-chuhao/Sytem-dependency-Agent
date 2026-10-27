# Retrieval-only evidence evaluator — R19

Date: October 13, 2026. Family: evidence-first routing/document-profile RAG.
This is a narrow additive overlay, NOT cumulative or a complete app.
Requires the existing R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15,
R16, R17 and R18 baseline, or verified equivalent merged state. R5 includes
R4's routing foundation. Prior available family revisions were reviewed.
R19 replaces only the evaluator modules; it carries no earlier app changes.

## What changes

Report v19 is retrieval-only: one search per case, every returned passage
shown once, no answer-generation client constructed. Embeddings still run.
Supported cutoffs are 1/3/5 plus the configured limit (default 5, bounded 1–20).
Measures Source Hit, reviewed passage Precision/MRR, and literal phrase coverage.
Unlabelled passage metrics remain unscored. Insufficient-evidence cases appear
in a separate inspection group, outside answerable metric averages.
Generated answers, generation metrics, combined pass/fail, source MRR and
repeated Rank-1 objects/scores are removed. Existing case files and environment
variables remain supported. Retrieval, ingestion, live chat, models, schema,
volumes, credentials and TLS settings are unchanged.

Exact production files (also listed in FILES_TO_COPY.txt):

- backend/app/evaluation_test/evidence_rag/__init__.py
- backend/app/evaluation_test/evidence_rag/cases.py
- backend/app/evaluation_test/evidence_rag/diagnostics.py
- backend/app/evaluation_test/evidence_rag/metrics.py
- backend/app/evaluation_test/evidence_rag/runner.py

These five modules form the changed evaluator contract and must be merged
as a set. Transfer-only files: README.md, FILES_TO_COPY.txt, preflight.py,
and MANIFEST.sha256. No tests, filled cases, reports, uploads, secrets, .env,
certificates, dependencies, migration, or deployment files are included.

## Stage and compare

Move the ZIP to a staging directory OUTSIDE your actual app checkout and
extract there. The ZIP only transports this folder. Do not extract it over
the live repository. Verify the real checkout location; recent screenshots
used ~/projects/systems, while cs-innovation is an older recorded path.

```sh
TRANSFER_DIR="$HOME/transfers/company_evidence_rag_retrieval_only_r19_2026-10-13"
TARGET_REPO="$HOME/projects/systems"  # change to your verified actual checkout

python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"
while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Preflight checks transfer hashes/syntax, synthetic retrieval metrics, known
retrieval/config contracts and the active company provider boundary. It is
read-only and uses the standard library; no pytest/model/database calls.
It does not prove every prior revision was deployed. Review the prerequisite
history and live edits. If files have newer/conflicting edits, merge the five
modules instead of running the copy loop unchanged.

After the comparison is accepted, deploy only FILES_TO_COPY.txt paths:

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
```

These commands follow the current single-compose, shared-backend image setup.
They retain databases and named volumes. No database clearing is needed.

## Run and inspect

Use the standalone evaluator, rather than an old generation-based pytest file.
Tests are intentionally excluded from this package; updated offline/live tests
remain in the company_code snapshot. Earlier tests expecting generated answers
or pass/fail must not be used to validate v19 without updating them separately.

```sh
cd "$TARGET_REPO"
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=5 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/tmp/evidence-retrieval-v19.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

The default private case file is alongside runner.py in the backend image.
Keep your real evaluation_cases.json in place before rebuilding. To override,
add `-e EVIDENCE_RAG_EVALUATION_CASES=/app/evaluation_test/evidence_rag/evaluation_cases.json`
(or your verified container path), and optionally
`-e EVIDENCE_RAG_EVALUATION_SCOPE=default-team`.

Copy the JSON out before recreating the backend container, for example:

```sh
docker compose exec -T backend cat /tmp/evidence-retrieval-v19.json \
  > "$HOME/evidence-retrieval-v19.json"
```

Use a new output filename; historical R18 reports remain historical. Exit 0
means measurement completed, even with zero scores. Invalid input, provider/DB
or report-writing errors return nonzero and do not write a new report.

The JSON has reportVersion 19, evaluationMode retrieval-only, run identity,
summary, answerable results and insufficientEvidenceResults. Each case retains
expectedAnswerSpans and referenceLabels. Every passage has full text, citation,
IDs, optional location/system metadata, manual relevant label, duplicate
identity flag and zero-based matchedPhraseIndices into expectedAnswerSpans.
The same normalized reference phrase counts once using its first index.
Semantic/lexical/hybrid scores occur once under scores.

Case metrics.byK contains sourceHit, precision, passageReciprocalRank,
literalPhraseCoverage and relevanceStatus. Summary qualityMetrics.byK averages
answerable cases; passageReciprocalRank becomes passageMRR. Each summary metric
has score, scoredCaseCount and unscoredCaseCount. Null means unmeasured.
Expected source hits do not establish passage relevance. Precision uses K as
denominator even with fewer results and counts each source/chunk identity once.
Precision and passage RR need complete manual labels within their cutoff.
Literal phrase coverage is normalized substring matching, not semantic quality;
fragments cannot be joined across passage boundaries. Recall/nDCG/MAP are deferred.

## Verification and limits

58 focused offline tests passed; 2 private/live checks skipped. The synthetic
ABC sample has a source hit at rank 1, zero phrase coverage at rank 1, full
coverage at ranks 3 and 5, and all five passages shown once. Tests also cover
cutoffs, incomplete labels, duplicates, empty searches, failures, legacy query
fallback, no text-client construction, schema repetition and CLI behavior.
Package preflight and ZIP membership/hash checks are performed locally.
The live company checkout, copy/build and retrieval quality remain unverified.
