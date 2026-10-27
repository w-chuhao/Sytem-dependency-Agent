# Company document-retrieval evaluator — R25

Prepared October 20, 2026. Evidence-first routing/document-profile RAG family.
This is a **narrow, additive, non-cumulative** overlay. ZIP is transport only.

## Baseline and scope

Requires evidence R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16,
R17, R18, R19, R22, R23 and R24, or verified equivalent merged state. R5
incorporates the earlier routing foundation (available R1–R4 references were
reviewed); R22 incorporates R20/R21, so those two need no separate installation.
Retain the baseline's AI-agent R1–R6 and Docling R9/R10 prerequisites. Do not
reapply old transfers blindly to an already updated checkout.

R25 replaces the R19 evaluator's four changed modules and adds one small
evaluator-owned adapter. It **does not carry forward unrelated application,
OpenSearch, provider, or deployment files** from those prerequisite revisions.
The October 13 company snapshot predates the current OpenSearch transfers; it
was not used to overwrite the live retrieval implementation. R23's document
retrieval contract and R24's lazy evidence-package import were checked instead.

The actual live checkout is not available here. Compare and merge newer company
edits before copying. Prepared source and offline verification do not establish
company deployment or measured live accuracy.

## What changes

- Report v20 evaluates **uploaded documents only**, using the existing
  `EvidenceRetrievalService`, current OpenSearch BM25/vector/RRF ranking, and
  existing Postgres validation/fallback. No ranking, ingestion, or index change.
- One search per case; default 5, maximum 10. Metrics at supported 1/3/5/10
  cutoffs, plus the configured limit if nonstandard. All returned ranks remain
  visible once with text, IDs, citations, parent IDs, and available diagnostics.
- Adds Answer Hit@K, first complete-answer prefix rank, answer reciprocal rank,
  source/chunk/citation hits, backend/fallback and latency diagnostics.
  Preserves reviewed precision/passage MRR and literal phrase coverage.
- Different expected phrases may occur in different passages. A complete phrase
  must occur inside one passage; fragments are never joined across boundaries.
  Case and whitespace are normalized; repeated expected phrases count once.
- `firstCompleteAnswerRank` means the earliest prefix containing every phrase;
  `firstFullAnswerRank` means the first single passage containing every phrase.
- Missing reviewed labels remain null, with scored/unscored denominators.
  Source hit means any reviewed expected source was returned, not passage recall.
  Insufficient-evidence cases show retrieval results and empty-result rate only.
- Search errors are saved separately and do not become quality misses. Completed
  runs exit zero regardless of score; invalid input/search/write errors exit
  nonzero. Other cases continue after an individual search error.
- Uses only query embeddings: no answer generation, AI judge, Ragas, memory
  search, LangGraph replay, or parent-context expansion. The company factory
  remains free of text-client and ingestion-client construction.

Private test cases stay unchanged; no full reference answers or memory labels
are needed. The company validator's stricter string checks are retained.
Existing document-type/lifecycle/source-date filters still apply. Keep the
existing provider-neutral model settings, embeddings, TLS, and credentials.

## Exact files

Copy only the five paths in `FILES_TO_COPY.txt`, as a matched evaluator set:

1. `backend/app/evaluation_test/evidence_rag/cases.py`
2. `backend/app/evaluation_test/evidence_rag/diagnostics.py`
3. `backend/app/evaluation_test/evidence_rag/metrics.py`
4. `backend/app/evaluation_test/evidence_rag/retrieval.py` (new adapter)
5. `backend/app/evaluation_test/evidence_rag/runner.py`

Transfer-only: this README, `FILES_TO_COPY.txt`, `BASELINE_SHA256.txt`,
`SHA256SUMS.txt`, and `preflight.py`. Keep those outside the target checkout.
No tests, private cases/reports, uploads, configuration, environment files,
certificates, credentials, dependencies, migrations, images, volumes, or JSON
members are bundled. No transport filenames need renaming.

## Stage, verify, and compare

Transfer the ZIP to a staging directory **outside** the app checkout. Extract
there; never extract it over the repository. The archive contains this named
folder. Verify the real checkout path; historical notes mention both
`~/projects/systems` and `~/projects/cs-innovation`.

```sh
mkdir -p "$HOME/transfer-staging"
unzip /path/to/company_evidence_rag_answer_hit_r25_2026-10-20.zip -d "$HOME/transfer-staging"
TRANSFER_DIR="$HOME/transfer-staging/company_evidence_rag_answer_hit_r25_2026-10-20"
TARGET_REPO="$HOME/projects/cs-innovation"  # use your verified actual checkout

python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"
while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Preflight uses only Python's standard library. It verifies package hashes,
syntax, provider neutrality, R19 exports, structured retrieval filters,
OpenSearch diagnostics, and the R24 lazy evidence import. It reads no private
case or environment file and makes no network/database/model calls.
`REVIEW` means a live evaluator file differs from the R19 reference and R25;
inspect and merge it. Missing prerequisites fail. For archive integrity alone,
use `python "$TRANSFER_DIR/preflight.py" --package-only`.

The new `retrieval.py` may not exist on the target: inspect its staged contents.
If any other diff shows newer company behavior, merge that path manually and
omit it from the copy loop. Do not replace current live files without review.

## Back up and copy individual paths

After resolving comparisons, back up the existing evaluator files:

```sh
BACKUP_DIR="$HOME/transfer-backups/evaluator-r25-$(date +%Y%m%d-%H%M%S)"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    mkdir -p "$BACKUP_DIR/$(dirname "$path")"
    cp -p "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

# Run this unchanged only if every whole-file replacement passed comparison.
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

The ZIP stays in staging; deployment uses these individual production files.

## Rebuild and run

From the verified checkout, rebuild the shared backend image. Recreate its
stateless consumers one at a time for the company Podman Compose wrapper:

```sh
cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
docker compose ps
```

Keep all named volumes and existing private settings. No migration, database
reset, index rebuild, re-ingestion, or additional package installation is needed.
Use your existing reviewed private case file. The default path remains
`/app/app/evaluation_test/evidence_rag/evaluation_cases.json` in the current
company backend image (`WORKDIR /app`, `COPY app ./app`). If your image layout
differs, pass its existing file path with `EVIDENCE_RAG_EVALUATION_CASES`.

```sh
docker compose exec \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/retrieval-v20-r25.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

Inspect `reportVersion: 20`, `evaluationMode: document-retrieval`,
`retrievalLimit: 10`, and `summary.executionErrorCount: 0`. Each completed case
has `metricsByK`, `retrievedTopK`, actual `searchBackend`, `fallbackUsed`, and
`searchLatencyMs`. Require `opensearch` if testing the OpenSearch path; an
execution-success exit code can still accompany a Postgres fallback or low
retrieval scores. Inspect fallback counts and backend diagnostics explicitly.
Write a new report rather than overwriting historical R19 results.

Other existing variables remain supported: `EVIDENCE_RAG_EVALUATION_CASES`,
`EVIDENCE_RAG_EVALUATION_SCOPE` (default `default-team`), and
`EVIDENCE_RAG_EVALUATION_REPORT`. Requested limits above ten are capped at ten.

## Verification, compatibility, and rollback

Focused updated tests are retained in `company_code/backend/tests/` and are
deliberately excluded from this ZIP. The standalone runner above is the
deployment acceptance path; do not use stale R19 tests to assert v20 report
fields. The package preflight verifies syntax and contracts without importing
the application. Live database, model gateway, and retrieval quality still
require the company run above.

Offline verification: **50 passed, 2 skipped** (private case file and opt-in
live run unavailable). The skips do not establish live retrieval readiness.

The report schema intentionally changes from R19's `metrics` to `metricsByK`
and puts all outcomes under `results`. Negatives have their own summary and
null quality scores. There is no combined pass/fail, answer generation, or
semantic correctness/abstention claim. Update any private report consumers
accordingly. Existing cases and command/environment names remain supported.

To roll back, restore the backed-up existing evaluator files and repeat the
shared image rebuild/recreation. If the adapter was new, the restored R19
runner does not import it. Retain all data, private settings, and old reports.
