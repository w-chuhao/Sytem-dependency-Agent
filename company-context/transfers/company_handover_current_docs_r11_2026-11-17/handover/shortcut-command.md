# Shortcut commands

Run in the company Coder project root containing `compose.yaml`. Choose only the
operation you need. `-T` disables the interactive terminal; `-e` supplies a
setting for that command without editing `.env`.

## Rebuild the application

Use after application code changes. This rebuilds images and recreates the API,
workers and frontend while retaining database/search volumes. `&&` stops on a
failed step. Copying documentation alone needs no rebuild.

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

For limited disk space, follow [the rebuild runbook](code-changes.md).

## Refresh stored RAG documents

Run after active jobs finish. `--dry-run` previews work; `--apply` writes refreshed
passages/embeddings. Add `--scope-id YOUR_SCOPE` to target another team.

```sh
docker compose exec -T backend python -m app.rag_refresh --dry-run
```

```sh
docker compose exec -T backend python -m app.rag_refresh --apply
```

## Print the full retrieval test

Prints every retrieved passage and context step. No AI judge or answer generation.

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT= \
  backend python -m app.evaluation_test.evidence_rag.runner
```

## Print the summarised retrieval test

Same search settings; shorter results and summary metrics.

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT= \
  backend python -m app.evaluation_test.evidence_rag.runner
```

| Setting | Meaning |
| --- | --- |
| `VERBOSE=1` / `0` | Full / summarised report. |
| `REPORT=` | Print to terminal. Set a path instead to save JSON silently. |
| `LIMIT=10` | Up to ten initial passages per question. |
| `CONTEXT_ANCHORS=3` | Expand three distinct passages; use 0 for search only. |
| `CONTEXT_WINDOW=1` | Up to one eligible child neighbor on each side. |
| `AI_JUDGE=0` | Disable passage judging. Query embeddings/configured reranking still run. |

Names in the table use the `EVIDENCE_RAG_EVALUATION_` prefix. Use `CASES` and
`SCOPE` with that prefix to override the private container case path/team.
See [the evaluator guide](quality/document-retrieval-evaluator.md#variables).

## Save or read a report

In either test command, replace the empty REPORT assignment with
`-e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evaluation-reports/retrieval-full.json`.
Use a different filename for summarised output or to retain earlier results.

```sh
docker compose exec -T backend python -m json.tool /app/data/evaluation-reports/retrieval-full.json
```

The directory is inside the container, outside the upload volume. [Copy reports
out](quality/document-retrieval-evaluator.md#save-a-report-instead) before
recreating the container if you need to retain them. Evaluation reads existing
searchable documents; no refresh is needed just to run it.

## Restart Docling

Stop/start the host converter and check its status and conversion readiness.

```sh
bash scripts/company/docling-runtime.sh stop && \
bash scripts/company/docling-runtime.sh start && \
bash scripts/company/docling-runtime.sh status && \
bash scripts/company/docling-runtime.sh smoke
```

Recreate backend/workers if runtime settings changed. If `/tmp` was cleared,
follow [Docling recovery](code-changes.md#3-restore-document-conversion-after-a-workspace-refresh).
