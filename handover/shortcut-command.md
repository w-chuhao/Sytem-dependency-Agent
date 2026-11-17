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

## Write the full retrieval report to the workspace

Writes an overall summary, per-case @1/3/5/10 metrics, then passage text and
source/chunk IDs into the Coder workspace. Additional expanded children are separate.
No report is stored inside the container. No AI judge or answer generation.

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

## Write the summarised retrieval report to the workspace

Same search settings; writes shorter results and summary metrics into the workspace.

```sh
mkdir -p backend/app/data/evaluation-reports && \
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=- \
  backend python -m app.evaluation_test.evidence_rag.runner > backend/app/data/evaluation-reports/retrieval-summary.json
```

| Setting | Meaning |
| --- | --- |
| `VERBOSE=1` / `0` | Full / summarised report. |
| `REPORT=-` | Stream JSON; the trailing `>` writes it to your Coder workspace. |
| `LIMIT=10` | Up to ten initial passages per question, not case count. Lower limits omit larger cutoffs. |
| `CONTEXT_ANCHORS=3` | Expand three distinct passages; use 0 for search only. |
| `CONTEXT_WINDOW=1` | Up to one eligible child neighbor on each side. |
| `AI_JUDGE=0` | Disable passage judging. Query embeddings/configured reranking still run. |

Names in the table use the `EVIDENCE_RAG_EVALUATION_` prefix. Use `CASES` and
`SCOPE` with that prefix to override the private container case path/team.
See [the evaluator guide](quality/document-retrieval-evaluator.md#variables).

## File location

Open `backend/app/data/evaluation-reports/retrieval-full.json` or
`retrieval-summary.json` in the Coder explorer. The commands create them directly
in that workspace folder; no report is stored in Docker and no copy step is
needed. Change the filename after `>` to keep another run. Logs/errors stay in
the terminal; check the exit status if the output is empty.

For readable terminal output instead, use REPORT empty and remove `> ...`.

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
