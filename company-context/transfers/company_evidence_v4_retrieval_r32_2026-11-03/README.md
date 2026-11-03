# Company V4 retrieval ranking - evidence R32

Prepared November 3, 2026. Narrow, additive, non-cumulative overlay in the
evidence-first routing/document-profile RAG family. ZIP is transport only;
deploy individual paths from FILES_TO_COPY.txt after staged comparison.

## Baseline and exact scope

Requires evidence R5-R19, R22 (which incorporates R20/R21), R23/R24, R29/R30/R31,
AI-agent R1-R6 and Docling R9/R10, or verified equivalent merged source. R5
incorporates the older R1-R4 routing foundation. Keep R25-R28 evaluator changes
separately installed for comparisons; they are not replaced or bundled.
All available historical original/implicit R1 and R2-R31 references were reviewed;
HISTORY_REVIEW.txt records provenance and overlapping-file hashes.

Four production files only:

- backend/app/core/config.py
- backend/app/services/evidence/retrieval.py
- backend/app/services/evidence/retrieval_intent.py
- backend/app/services/evidence/reranking.py

Config extends the R23 company provider-neutral configuration with V4 settings.
It retains AI_* provider routes, gateway/timeouts/output settings, Qwen embedding
dimensions, company Docling Python/HTTP options and OpenSearch settings. Do not
copy the Windows-local config, which has different provider settings. Retrieval
extends R29's R23-based OpenSearch/parent/content-quality implementation; the
older company_code snapshot retrieval is not the deployable baseline.
The two new helpers are tightly coupled to the changed retrieval service.

No prior production revision is bundled wholesale. Replacing the two modified
files necessarily retains their earlier R23/R29 behavior; the rest of those
revisions remain prerequisites. No tests, providers, Compose, dependencies,
migrations, frontend, private cases/reports, credentials, CA files or data are
included. README, RANKING_GUIDE.md, preflight.py, FILES_TO_COPY.txt,
BASELINE_SHA256.txt, HISTORY_REVIEW.txt, VERIFICATION.txt and SHA256SUMS.txt are
transfer-only. No JSON filenames are shipped and no renaming is required.

## Behavior and settings

Deterministic intent records resolved systems, explicit source/metadata filters
and exact technical hints. Optional whole-identifier boosts run after existing
authorization/relevance/content gates. OpenSearch continues using RRF. Optional
Postgres RRF replaces only its old score blend. Optional HTTP model reranking
scores at most 20-40 validated candidates; failures retain deterministic order.
See RANKING_GUIDE.md for the endpoint request/response contract and diagnostics.

Defaults preserve previous ranking. Installing code alone does not enable
experiments. Manually add the chosen settings to the existing private
backend/.env; preserve all current settings and do not replace that file:

```text
EVIDENCE_RANKING_METHOD=legacy
EVIDENCE_EXACT_MATCH_BOOST_ENABLED=false
EVIDENCE_RERANKER_ENABLED=false
```

For an exact-boost comparison, change only EVIDENCE_EXACT_MATCH_BOOST_ENABLED
to true. For a Postgres-only RRF comparison, change EVIDENCE_RANKING_METHOD to
rrf. OpenSearch always uses RRF. Enable EVIDENCE_RERANKER_ENABLED only after
providing EVIDENCE_RERANKER_URL with the documented scoring contract; optional
EVIDENCE_RERANKER_MODEL and private EVIDENCE_RERANKER_API_KEY are supported.
Defaults are 40 candidates, 4000 characters/passage and a 3-second timeout.
Reranker credentials require HTTPS. Company TLS verification stays enabled.

## Stage, compare and copy files

Transfer the ZIP to a staging directory outside the checkout, then extract it
there. The ZIP contains one folder named company_evidence_v4_retrieval_r32_2026-11-03.
Use actual paths on the company machine:

```sh
TRANSFER_DIR=/home/coder/transfer-staging/company_evidence_v4_retrieval_r32_2026-11-03
TARGET_REPO=/home/coder/projects/cs-innovation
python3 "$TRANSFER_DIR/preflight.py" --package-only
python3 "$TRANSFER_DIR/preflight.py" --target "$TARGET_REPO"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Baseline hashes normalize LF/CRLF for source comparison. If preflight reports
a mismatch, inspect and manually merge that file; preserve newer live edits.
Do not run the following copy loop unchanged for a conflicting file. After
reviewing the differences and confirming whole-file copying is appropriate:

```sh
BACKUP_DIR=/home/coder/transfer-backups/evidence-r32-$(date +%Y%m%d-%H%M%S)
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    install -D -m 0644 "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
  fi
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python3 "$TRANSFER_DIR/preflight.py" --target "$TARGET_REPO" --installed
```

For intentionally manually merged files, use --allow-merged only after reviewing
them. It permits reviewed hash differences while retaining prerequisite,
provider, syntax and installed V4 marker checks; it does not prove correctness.
Preflight never copies files or changes data.

## Rebuild and verify

From the actual target checkout, first inspect its Compose services. Rebuild
the shared backend image and recreate both consumers; recreate evidence-worker
as well when present (it exists in the documented R22 baseline):

```sh
cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
docker compose ps
curl --fail http://127.0.0.1:8000/health
```

No frontend rebuild is required. Preserve named volumes, private env/runtime
files, Nexus configuration, model assignments and certificate trust.
Preflight scans active backend source/dependencies for forbidden provider-specific
code before rebuilding. No live source access or deployment was performed here.

Use your existing reviewed evaluation cases and unchanged corpus/K. The R28
runner uses the existing EVIDENCE_RAG_EVALUATION_CASES and report settings:

```sh
docker compose exec -T -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 backend python -m app.evaluation_test.evidence_rag.runner
```

Keep private output outside Git/transfers. Run baseline first, then each ranking
option separately with the same cases/backend/embedding model. Compare answer
MRR, Hit@K, coverage, reviewed precision, negative cases and p50/p95 search
latency; confirm backend/fallback counts. Verbose passage JSON includes ranking
diagnostics. Smoke-test direct evidence search and shared search/chat as well.
No benchmark gains or live provider acceptance are asserted by packaging.

## No refresh required; rollback

R32 changes query-time ranking only. Do not run app.rag_refresh, re-upload,
re-embed or rebuild OpenSearch solely for this transfer. Separately pending V3
ingestion/review changes may still require their own selected-source refresh.

To restore prior ranking, set method=legacy, exact boost=false and reranker=false
using the full variable names above, then recreate backend/worker consumers to
reload settings. For code rollback, restore the two backed-up modified files;
the two new helper files may remain unused. Rebuild the shared backend image
and recreate the same consumers. No database or index rollback is needed.
