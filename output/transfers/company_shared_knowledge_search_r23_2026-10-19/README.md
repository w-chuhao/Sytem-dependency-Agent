# Company shared knowledge search R23

Prepared 2026-10-19. This **additive, non-cumulative** evidence-family R23 transfer requires evidence R5–R19 and R22 (R22 incorporates R20/R21), AI-agent orchestration R1–R6, and Docling R9/R10, or verified equivalent merged files. It does not replace R22's OpenSearch server, evidence index, or the company-specific multi-source memory flow. The 19 exact production paths are in `FILES_TO_COPY.txt`; no tests, private data, credentials, certificates, dependencies, migrations, or volumes are included.

R23 adds `memory-chunks-v1`, a rebuildable index of active Postgres long-term memory chunks. New shared search retrieves documents and memories, rechecks both against Postgres, retains valid source/chunk citations, and exposes `POST /api/knowledge/search`. Existing `/api/evidence/search` remains document-only. LangGraph runs `searchKnowledge` first for historical and documented-knowledge questions; graph-only questions retain graph routing. Drafting an AI summary still does not persist or index it; explicit promotion and active status are required.

This package was built from the R22 evidence and R6 agent transfer files plus the company snapshot's memory repository/service and app entrypoint. It was not compared with the live checkout, whose effective `.env`, index population, and application version are unknown. The `company_code/` snapshot predates R22. Review and merge any newer live edits, especially in `config.py`, evidence service/repository, and AI workflow files.

## Stage, compare, and copy

Transfer this folder or its ZIP to a staging directory **outside** the company checkout. Extract the ZIP there if used. Set the actual paths, then run the read-only preflight and compare every production file:

```sh
TRANSFER_DIR=/path/to/extracted/company_shared_knowledge_search_r23_2026-10-19
TARGET_REPO=/path/to/verified/live/company/checkout
test -d "$TARGET_REPO/backend/app" || exit 1
python3 "$TRANSFER_DIR/preflight.py" --target "$TARGET_REPO"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

If a diff reveals newer or conflicting live behavior, merge that file manually; do not run the unchanged copy loop for it. Back up existing paths. Then copy only the paths that passed comparison, omitting manually merged paths from the loop:

```sh
BACKUP_DIR="$HOME/transfer-backups/shared-knowledge-r23-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    install -D -m 0644 "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Do not copy the ZIP into the repository or extract over it. `FILES_TO_COPY.txt` excludes transfer-only artifacts. No `.json` filename is transported.

## Activate and verify

Keep `backend/.env`, company TLS CA, credentials, and all existing named volumes. The optional `OPENSEARCH_MEMORY_INDEX` defaults to `memory-chunks-v1`; leave the existing `OPENSEARCH_EVIDENCE_INDEX=evidence-chunks-v1` and embedding dimension/model unchanged. Keep `EVIDENCE_SEARCH_BACKEND=postgres` until the new memory backfill finishes; then use the intended OpenSearch setting in the private `backend/.env`.

From the verified checkout, rebuild the shared backend image and recreate its three consumers:

```sh
cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill --apply
```

Run the existing document evidence search and confirm it reports `searchBackend=opensearch` after switching the private backend setting and recreating backend and evidence-worker. Check nonzero counts for both `evidence-chunks-v1` and `memory-chunks-v1` when corresponding active records exist. Call `/api/knowledge/search` with a known document and active memory and verify mixed results, citations, scope filtering, and `retrievalDiagnostics`. In chat, ask a prior incident/report question and confirm the tool trace includes `searchKnowledge`; a graph-only question should stay on graph tools. A successful empty OpenSearch search stays empty, while errors report a Postgres fallback. Use the existing R19 evidence evaluation cases and representative memory questions for before/after comparison.

No live company rollout, index query, model answer, or pytest run is claimed by this package. Python syntax and source contracts were checked offline. If a projection fails, the Postgres record remains authoritative; rerun the idempotent backfill to index active chunks and remove stale indexed chunks. For rollback, restore the backed-up production paths, rebuild/recreate the shared image and consumers, and retain the OpenSearch index and all data volumes.
