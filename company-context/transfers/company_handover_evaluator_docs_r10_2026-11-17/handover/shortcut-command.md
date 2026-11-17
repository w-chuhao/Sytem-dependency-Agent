# Shortcut commands

Run in the company Coder terminal from the configured project root (containing
`compose.yaml`). These commands use the company host Docling setup.

Choose the section for the operation you need; these are not a sequence to run
every time. A rebuild installs changed code, a RAG refresh changes stored
passages/embeddings, and evaluation reads the current searchable documents.
For evaluator case setup, report fields and metrics, use the
[dedicated evaluator guide](quality/document-retrieval-evaluator.md).

## Rebuild the whole workspace

Rebuild both application images and recreate the API, both workers and frontend.
Existing database/search services and named volumes are retained. Docling must
be available; wait for database/search readiness before starting the API.

```sh
bash scripts/company/docling-runtime.sh start && \
docker compose build --no-cache backend frontend && \
docker compose up -d --no-deps postgres neo4j opensearch && \
docker compose up -d --force-recreate --no-deps backend && \
curl --fail --retry 30 --retry-connrefused --retry-delay 2 http://127.0.0.1:8000/health && \
docker compose up -d --force-recreate --no-deps memory-worker && \
docker compose up -d --force-recreate --no-deps evidence-worker && \
docker compose up -d --force-recreate --no-deps frontend && \
docker compose ps
```

`build --no-cache` rebuilds the application images; `--force-recreate` replaces
their containers so they use those images. `--no-deps` avoids automatically
recreating dependency services. The health request checks API liveness, not full
database/model readiness. `&&` stops the remaining commands if an earlier step
fails. If storage is tight, follow [the rebuild runbook](code-changes.md) before
retrying; copying Markdown documentation alone needs no rebuild.

## Refresh RAG documents

Run after services are ready and active upload/memory jobs finish. Reprocess
eligible stale active documents in `default-team`; unchanged documents are
skipped. Add `--scope-id YOUR_SCOPE` for another scope. This may reconvert files,
rebuild passages and regenerate embeddings; it is separate from a code rebuild.

Optional read-only preview, showing eligible work without conversion/embedding:

```sh
docker compose exec -T backend python -m app.rag_refresh --dry-run
```

Apply when you intend to update stale documents:

```sh
docker compose exec -T backend python -m app.rag_refresh --apply
```

`--apply` writes processing results; `--dry-run` does not prove conversion will
succeed. Review per-source completion/errors. Refresh is not required merely to
run the evaluator, and refreshing between comparison runs changes the corpus.

## Evaluate document retrieval: comprehensive report

Requires the matching v23 evaluator installed in the running backend and a
reviewed private case file. Run this for full ranked passages, citations, scores,
matched/missing facts and each context-expansion step. It searches once per case
(up to ten passages) and expands three distinct anchors, window=1.

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/retrieval-v23-detailed.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

`-T` disables an interactive terminal. `-e` supplies an environment setting to
this command; it does not edit private `.env` files. `VERBOSE=1` selects detailed
output, not an agent or AI judge. `AI_JUDGE=0` keeps judging off; query embeddings
and the existing configured retrieval reranker may still call their providers.
Parent-only text is diagnostic; initial and expanded cited-child scores stay
separate. The report path is **inside the container's persistent upload volume**.

## Evaluate document retrieval: non-comprehensive report

Use compact output for quick hit/miss/inspection/error outcomes and summary
metrics. Retrieval/expansion settings match the comprehensive command; only
report detail and destination change. Compact is not a cheaper search or a
smaller dataset.

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/retrieval-v23-compact.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

Both commands use the existing private case path and dataset/default team scope.
If needed, insert `-e EVIDENCE_RAG_EVALUATION_CASES=YOUR_CONTAINER_PATH` and
`-e EVIDENCE_RAG_EVALUATION_SCOPE=YOUR_SCOPE` before `backend` in **both** commands.
Replace those words with approved values; host-only case paths do not work
inside the container. See [case preparation and overrides](quality/document-retrieval-evaluator.md#3-prepare-reviewed-cases).

## Evaluate search only: comparison baseline

Use anchors=0 to measure initial retrieval without context expansion. Compare
with the comprehensive anchors=3 run using the same cases, corpus, scope and
ranking settings; do not refresh/reindex documents between them.

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/retrieval-v23-baseline.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

Apply the same private path/scope overrides here if used above. Context is a
separate setting from `VERBOSE`; changing report detail does not disable it.

## Read an evaluator report

With REPORT set, success writes JSON silently. Print the file explicitly:

```sh
docker compose exec -T backend python -m json.tool /app/data/evidence_uploads/evaluation-reports/retrieval-v23-detailed.json
```

Replace the filename for compact/baseline reports. Choose new report names
before rerunning if you need to retain earlier results. Verify `generatedAt`,
version, case hash and error/scored counts. Exit 0 means execution completed,
not that quality passed; context errors preserve initial scores but return
nonzero. Treat report text as private. For console output instead of a file,
replace the REPORT assignment in a run command with
`-e EVIDENCE_RAG_EVALUATION_REPORT=`. Console output is readable text, not JSON.

## Restart Docling

Restart the managed host converter and verify conversion readiness. If `/tmp`
was cleared, `start` restores dependencies; missing approved PDF/OCR models need
separate restoration. Recreate backend and both workers if runtime token/settings
changed (the rebuild block above also does this).

```sh
bash scripts/company/docling-runtime.sh stop && \
bash scripts/company/docling-runtime.sh start && \
bash scripts/company/docling-runtime.sh status && \
bash scripts/company/docling-runtime.sh smoke
```

`status` checks the manager's process/runtime state; `smoke` checks actual
conversion. Restart Docling for converter readiness/recovery, not as a routine
prerequisite for reading already indexed documents with the evaluator.
