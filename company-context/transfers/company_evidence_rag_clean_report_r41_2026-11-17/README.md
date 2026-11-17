# Cleaner retrieval reports

Evidence R41 is a narrow additive overlay, not cumulative. Requires R39 and R40
(or verified merged equivalents), including their evaluator R25-R28/R32 baseline.
Preserves the R39 expansion/context helpers and the R40 workspace output behavior.
The included handbook pages replace the corresponding R11/R40 pages, not the
whole handbook. Earlier provider, retrieval and application files are not bundled.

Full output starts with the concise overall summary, then case metrics and
passages containing only sourceId, chunkId and text. Additional cited children
are separate and deduplicated. Summary mode omits passage text. Optional reviewed
Recall and binary NDCG are null until adequate labels exist. The JSON schema
identifier is 24; consumers of the former nested report fields need updating.
No answer generation, agent or judge is added to the focused benchmark.

## Copy individual files

Unzip on your local computer into a separate folder outside project checkouts.
Keep this README and the ZIP local. Compare these paths with the live remote
Coder checkout; merge newer/conflicting edits rather than overwrite them.
Copy/paste only the individual files below, preserving their relative paths.
Create presentation.py as a new file. Do not upload or extract the ZIP in Coder.

- `backend/app/evaluation_test/evidence_rag/runner.py`
- `backend/app/evaluation_test/evidence_rag/metrics.py`
- `backend/app/evaluation_test/evidence_rag/presentation.py`
- `backend/app/evaluation_test/evidence_rag/README.md`
- `backend/app/evaluation_test/evidence_rag/context-evaluation.md`
- `handover/shortcut-command.md`
- `handover/quality/document-retrieval-evaluator.md`

## Rebuild in Coder

Run from the live project root containing compose.yaml after copying the files.
Preserve approved Dockerfile, TLS/Nexus settings and named data volumes.

```sh
docker compose build --no-cache backend && \
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
```

If a worker does not exist in the verified live Compose configuration, omit that
service only. No frontend rebuild, dependencies, migration, ingestion or index
rebuild is needed. Existing corpus freshness remains unverified.

## Run the report in Coder

From the same project root, using the existing private cases:

```sh
mkdir -p backend/app/data/evaluation-reports && \
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=- \
  backend python -m app.evaluation_test.evidence_rag.runner > backend/app/data/evaluation-reports/retrieval-full.json
```

For summary output, use VERBOSE=0 and retrieval-summary.json. LIMIT controls
passages per question, not case count. For baseline comparison use anchors=0
and a different filename, keeping cases, corpus and settings unchanged.
The host shell creates the workspace file; no report is stored inside Docker.
Check exit status. Read the included evaluator guide for variables and labels.

Offline verification: local 173 passed, company 179 passed, two private/live
skips each. Updated tests remain in the source snapshot but are excluded here.
18 documentation links and 20 shell blocks checked. No private cases, report
files, secrets, tests, JSON members or helper installers are included.
Prepared only; sending, installation and live quality are unverified.
