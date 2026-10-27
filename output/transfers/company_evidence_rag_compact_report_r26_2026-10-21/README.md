# Compact document retrieval report — R26

Prepared October 21, 2026. Evidence-first routing/document-profile RAG family.
This is an **additive, non-cumulative** follow-up to R25, not a complete app.

Requires R25 and its baseline: evidence R5–R19, R22 (incorporating R20/R21),
R23/R24, plus the already established AI-agent R1–R6 and Docling R9/R10
prerequisites, or verified equivalent merged state. Available earlier family
references and the R25 package were reviewed. R25's metrics module and company
retrieval adapter remain required and are deliberately not recopied here.

## Behavior

- Report v21 defaults to **compact** output. One search per case, default and
  maximum ten returned passages. No query retries or increasing-limit searches.
- Check passages in returned rank order, accumulating complete expected phrases.
  Stop reading passage text when every distinct phrase has been found. A phrase
  cannot be assembled from fragments across passage boundaries.
- A hit reports only `caseId`, `status: hit`, and `hitRank`. A miss reports
  `caseId`, `status: miss`, `checkedRanks`, and missing phrases. If fewer than
  ten passages exist, only those available are checked. Negatives report
  `inspection`, not an abstention verdict. Errors remain explicit.
- The summary contains hit/miss/error counts, Answer Hit at available cutoffs,
  backend counts and fallback count. Hit rate excludes errors and negatives.
- The backend still ranks its candidates; early stopping applies to evaluation
  checks and report construction. This reduces report size and evaluator work,
  not the initial embedding/search cost.
- When `EVIDENCE_RAG_EVALUATION_REPORT` is configured, report output goes only
  to that file. Execution errors still print to stderr. Without a report path,
  the selected format prints to the terminal.
- Set `EVIDENCE_RAG_EVALUATION_VERBOSE=1` for full passage diagnostics and
  reviewed precision/MRR, scores and latency. Omit it or use `0` for compact
  output. Detailed mode necessarily examines the full returned set.

Compact examples:

```json
{"caseId": "case-1", "status": "hit", "hitRank": 3}
```

```json
{"caseId": "case-2", "status": "miss", "checkedRanks": 10, "missingAnswerSpans": ["restart workers"]}
```

Hits retain the existing **normalized literal phrase** definition. A reference
phrase match is not semantic correctness or proof that a source is current.
Use verbose mode when reviewing source IDs, citations, and passage labels.
Existing private cases, filters, scope and provider settings remain supported.

## Exact package scope

Deploy only these three paths from `FILES_TO_COPY.txt` as a matched set:

1. `backend/app/evaluation_test/evidence_rag/cases.py`
2. `backend/app/evaluation_test/evidence_rag/diagnostics.py`
3. `backend/app/evaluation_test/evidence_rag/runner.py`

Transfer-only files: README.md, FILES_TO_COPY.txt, BASELINE_SHA256.txt,
SHA256SUMS.txt and preflight.py. No tests, cases/reports, dependencies, secrets,
environment files, certificates, migrations, data, app services, ranking changes,
deployment files or JSON members are bundled. No transport file needs renaming.
The R25 ZIP remains unchanged.

## Stage and compare outside the checkout

```sh
mkdir -p "$HOME/transfer-staging"
unzip /path/to/company_evidence_rag_compact_report_r26_2026-10-21.zip -d "$HOME/transfer-staging"
TRANSFER_DIR="$HOME/transfer-staging/company_evidence_rag_compact_report_r26_2026-10-21"
TARGET_REPO="$HOME/projects/cs-innovation"  # use the verified live checkout

python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"
while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Preflight is read-only and uses only Python's standard library. It checks
package hashes/syntax, provider neutrality, R25 evaluator contracts, and the
existing OpenSearch/lazy-import prerequisites. It reads no private data or
environment file and makes no network calls. `REVIEW` means newer/different
live edits need manual comparison/merge. Missing prerequisites fail.

## Copy reviewed individual files and rebuild

Back up existing files after resolving comparisons. Omit manually merged paths
from the copy loop; use it unchanged only if every whole-file replacement is safe.

```sh
BACKUP_DIR="$HOME/transfer-backups/evaluator-r26-$(date +%Y%m%d-%H%M%S)"
while IFS= read -r path; do
  mkdir -p "$BACKUP_DIR/$(dirname "$path")"
  cp -p "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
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

The ZIP stays outside the checkout. No database reset, migration, re-ingestion,
index rebuild, dependency change or private setting replacement is needed.

## Run and save to the selected report file

From the live repository root, this writes only the report file, showing stderr
for errors. The temporary host file prevents an interrupted copy from replacing
your existing report. It is renamed away on success.

```sh
mkdir -p backend/evaluation_reports
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=0 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/aps-baseline.json \
  backend python -m app.evaluation_test.evidence_rag.runner &&
docker compose exec -T backend \
  cat /app/data/evidence_uploads/evaluation-reports/aps-baseline.json \
  > backend/evaluation_reports/aps-baseline.json.tmp &&
mv backend/evaluation_reports/aps-baseline.json.tmp \
   backend/evaluation_reports/aps-baseline.json
```

No stdout redirection is needed for the evaluator now that a report path is set.
The existing private case path and default scope `default-team` are unchanged.
Optional `EVIDENCE_RAG_EVALUATION_CASES` and `EVIDENCE_RAG_EVALUATION_SCOPE`
still apply. For a detailed report, set `EVIDENCE_RAG_EVALUATION_VERBOSE=1`.

Verify reportVersion 21, reportDetail compact, retrievalLimit 10, and zero
execution errors. Inspect backendCounts and fallbackCases to establish whether
this run used OpenSearch; process success alone does not prove that. Scores
are quality observations: misses do not make the process fail. Input, search
and report-write errors remain nonzero, with error details saved where possible.

## Verification and rollback

Offline tests cover compact/detailed modes, immediate and multi-passage hits,
short result sets, misses capped at ten, early stopping without reading later
passages, phrase-boundary safety, silent file output, stderr errors and the
company adapter. Updated tests remain in company_code and are excluded from the
ZIP. Live company deployment and measured retrieval quality remain unverified.

Report v21 intentionally changes default per-case results from the v20 detailed
schema. Set the verbose flag for detailed diagnostics. To roll back, restore
the three backed-up evaluator files and repeat the shared image rebuild and
consumer recreation. Keep all private cases, settings, reports and named volumes.
