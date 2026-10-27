# Company shared knowledge search hotfix R24

Prepared 2026-10-19. This two-file additive hotfix requires evidence R5–R19 and R22 (including R20/R21), AI-agent R1–R6, Docling R9/R10, and shared search R23, or equivalent verified merged code. It is **not cumulative**. `FILES_TO_COPY.txt` lists the exact production paths; no tests, secrets, data, migrations, or volumes are packaged.

The live memory backfill traceback shows an import cycle: importing `memory.long_term.opensearch_backfill` reaches `evidence/__init__.py`, which eagerly imports `EvidenceService` and loops back to the partially initialized memory ingestion pipeline. The replacement `evidence/__init__.py` preserves the public `EvidenceService` export but loads it only when requested. The R22 Compose baseline also omits the OpenSearch connection settings and CA mount from `memory-worker`; R24 adds the same runtime settings already used by backend and evidence-worker so newly activated memories can be projected. The packaged Compose file is based on R22, **not on the unobserved live checkout**, so merge newer live edits rather than overwriting them.

## Stage and compare

Stage the folder or ZIP outside the live repository, then from the live company checkout set the two paths and run the read-only preflight:

```sh
TRANSFER_DIR=/path/to/extracted/company_shared_knowledge_search_hotfix_r24_2026-10-19
TARGET_REPO=/home/coder/projects/cs-innovation
test -d "$TARGET_REPO/backend/app" || exit 1
python3 "$TRANSFER_DIR/preflight.py" --target "$TARGET_REPO"
while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

The only intended `compose.yaml` change is four OpenSearch environment entries and the CA-file mount under `memory-worker`. If its live diff contains other changes, merge those five lines manually. Check that the CA source is a regular file, not a directory, and keep private root `.env` and `backend/.env` unchanged.

After comparing, back up the two live files. Copy a path only if its full-file replacement is safe; omit any manually merged path from the copy loop:

```sh
BACKUP_DIR="$HOME/transfer-backups/shared-knowledge-r24-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"
while IFS= read -r path; do
  install -D -m 0644 "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

The ZIP is a transport artifact: do not copy it into or extract it over the live checkout. `FILES_TO_COPY.txt` excludes README, preflight, and hashes.

## Rebuild and verify

From the live checkout, rebuild the shared backend image and recreate its consumers. Preserve all data volumes:

```sh
cd "$TARGET_REPO"
docker compose config >/dev/null
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
docker compose exec -T backend test -f /app/opensearch-root-ca.pem
docker compose exec -T memory-worker test -f /app/opensearch-root-ca.pem
docker compose exec -T backend python -c 'import app.services.memory.long_term.opensearch_backfill; print("memory backfill imports")'
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill --apply
```

The dry run and apply use active Postgres memory records; they do not ingest source documents again. Run the evidence backfill separately if `evidence-chunks-v1` is missing or underpopulated. Verify direct search reports OpenSearch rather than fallback and inspect both index counts. The observed OpenSearch logs show `evidence-chunks-v1` being created, but do not prove its document count or that the memory index exists. This package was checked offline; live deployment and pytest are unverified. The local regression test is `backend/tests/test_shared_knowledge_search.py`, intentionally excluded from the transport ZIP.
