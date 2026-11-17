# Write evaluator JSON directly into the Coder workspace

Narrow additive code/docs update. The evaluator still executes in the backend,
but REPORT=- streams clean JSON to stdout; the Coder shell writes that JSON to
the project file after >. No report is created inside the container. Diagnostic
prints go to stderr. The directory and report file are created in one command.

## Administrative baseline

Evidence R40 requires the existing R39 evaluator (and its documented R25-R28/R32
baseline) or verified equivalent source. It is additive, not cumulative. It
supersedes R39's runner only; R39's other helpers stay installed and are not
recopied. The included handover pages update the corresponding R11/equivalent
handbook pages; this is not the full R11 documentation bundle. No model/provider,
Compose, database, index, volume or frontend change is introduced.

## Apply individual files

Unzip locally outside all checkouts. Keep this root README and ZIP local.
Compare the seven destination files with remote Coder, merge newer/conflicting
edits, then copy/paste only these paths. Do not upload/extract the ZIP in Coder.
For .gitignore, preserve live custom patterns and ensure the new private-report
ignore entry is merged, rather than discarding unrelated rules.

- `.gitignore`
- `backend/app/evaluation_test/evidence_rag/runner.py`
- `backend/app/evaluation_test/evidence_rag/README.md`
- `backend/app/evaluation_test/evidence_rag/context-evaluation.md`
- `handover/shortcut-command.md`
- `handover/quality/document-retrieval-evaluator.md`
- `handover/quality/testing-and-search-evaluation.md`

The runner is backend source: from the verified live Coder checkout root, rebuild
the shared backend image and recreate its consumers. Keep the approved live
Dockerfile/Compose/TLS/Nexus/private settings and all named volumes intact.

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
```

If a consumer is absent in the verified live Compose file, omit that service
only. No frontend rebuild, dependency installation, migration, refresh or
reindex is required. Use the existing storage runbook if build space is tight.

## Run once to create the workspace file

Run from the Coder project root. This is one command; mkdir creates the folder,
and > creates the file. No pre-created report and no copy-from-container step.

```sh
mkdir -p backend/app/data/evaluation-reports && \
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=- \
  backend python -m app.evaluation_test.evidence_rag.runner > backend/app/data/evaluation-reports/retrieval-full.json
```

Open backend/app/data/evaluation-reports/retrieval-full.json in Coder. For a
summary, use VERBOSE=0 and change the output filename to retrieval-summary.json.
Existing cases/scope and default search/context settings remain supported.
The final path is a Coder workspace path, not the container's /app/data path.
The screenshot's project folder was backend/app/data/evaluation-reports.

REPORT empty still prints readable terminal output. An explicit REPORT path
retains the optional container-file behavior. REPORT=- rejects AI_JUDGE=1 before
retrieval/client construction, so this workspace mode never creates judge/cache
sidecars in Docker. Embeddings and configured retrieval reranking remain allowed.
Check nonzero exits before trusting an empty/partial workspace output file.

## Verification and status

Local focused evaluator/V4 suites: 155 passed, 2 skipped. Company equivalents
including adapter tests: 161 passed, 2 skipped. Added tests cover clean JSON
amid diagnostic prints, full/summary settings, error exits, no report-writer
calls in streaming mode and early rejection of judge artifacts. Private/live
checks skip. Tests remain in the company snapshot, outside this ZIP.
40 file/heading links and 24 shell blocks validated. ZIP inventory/CRC,
LF-normalized source agreement and provider-symbol exclusions checked.
No tests, private cases/reports, credentials, JSON files, helper tooling or
provider-specific code are bundled. Prepared only; not confirmed sent/deployed.
No live benchmark, source copy, rebuild, provider call or data operation was run.
Earlier pending packages remain unchanged and retained.
