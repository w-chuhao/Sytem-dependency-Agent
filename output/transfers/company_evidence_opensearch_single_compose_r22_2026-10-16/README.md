# Company evidence RAG R22: complete OpenSearch implementation transfer

Prepared 2026-10-16 for the company/Linux Coder checkout. This **single cumulative transfer** incorporates evidence R20 (parent/child passage migration, indexing, hybrid retrieval and context expansion) and R21 (OpenSearch in the main `compose.yaml`). It replaces applying those two ZIPs separately. R22 adjusts R21's Compose file so `EVIDENCE_SEARCH_BACKEND` is read from private `backend/.env` instead of being overridden from the project-root `.env`. The user confirmed AI-agent orchestration R6 is already on the company branch; this package does not include it. The live checkout must also retain evidence R5–R19 and Docling R9/R10, or equivalent merged behavior. The October 13 `company_code/` snapshot is a reference, not proof of the live state.

The 13 production files are listed exactly in `FILES_TO_COPY.txt`: eleven `backend/` files from R20, `compose.yaml`, and `scripts/company/opensearch_runtime/.gitignore`. `README.md`, `preflight.py`, `FILES_TO_COPY.txt`, and `SHA256SUMS.txt` are transport-only. The ZIP contains no test files, image, Python wheel, private `.env`, credential, certificate, document, index data or `.json` member. No Dockerfile or dependency change is needed: the app uses Python's standard HTTP client; the OpenSearch server is the Nexus image in Compose.

This is application and deployment code, not merely `.env` and README edits. Parent/child retrieval is added by an additive Postgres migration and backend code. OpenSearch supplies BM25 and filtered vector candidates, which the backend combines with reciprocal-rank fusion. Postgres remains authoritative for documents and scope checks. This release has no cross-encoder reranker. The server is a single-node initial setup with demo certificates and admin credentials; replace those with company-approved certificates and a limited user before a production security review.

## Stage and inspect

Find the actual checkout first; notes mention both `~/projects/systems` and an older location. Extract the ZIP **outside** the checkout and apply only listed paths:

```sh
mkdir -p "$HOME/transfer-staging"
unzip /path/to/company_evidence_opensearch_single_compose_r22_2026-10-16.zip -d "$HOME/transfer-staging"
TRANSFER_DIR="$HOME/transfer-staging/company_evidence_opensearch_single_compose_r22_2026-10-16"
TARGET_REPO="$HOME/projects/systems"  # replace with the verified live checkout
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

Preflight is read-only. It verifies package hashes and syntax, company provider neutrality, expected R6/evidence/Docling source markers, and the reviewed Compose baseline. If it reports a different live `compose.yaml`, manually merge the OpenSearch additions into the live file; do not overwrite newer company work. Review every changed source file, especially `config.py` and `service.py`, for newer live changes. The private files `backend/.env`, root `.env`, and the Docling runtime records are retained, not copied from this ZIP.

Before copying, set `EVIDENCE_SEARCH_BACKEND=postgres` in the existing **private `backend/.env`**. The packaged config defaults to `auto`, which would select OpenSearch as soon as the Compose URL is present; using `postgres` holds retrieval on the existing path during migration and indexing. Keep `AI_EMBEDDING_DIMENSIONS=2560` if that is the live embedding dimension. Set `OPENSEARCH_EVIDENCE_INDEX=evidence-chunks-v1` there; the index name is a durable projection name, not a trial flag. In the existing **project-root `.env`**, add a strong private `OPENSEARCH_INITIAL_ADMIN_PASSWORD` for the new server and its two app clients. The root `.env` is for Compose interpolation; it does not select the evidence backend in R22. Do not put secrets into this transfer.

After resolving any conflicting live edits, back up the listed existing files and copy or merge the paths individually:

```sh
BACKUP_DIR="$HOME/transfer-backups/evidence-r22-$(date +%Y%m%d-%H%M%S)"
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

If you manually merged a path, skip it in the copy loop. Preserve the four existing external Postgres/Neo4j/upload volumes and all private credentials. Do not use `down -v`, volume pruning, data clearing, or the Docling fresh-setup helper for this transfer.

## Migrate and start

Confirm normal Postgres backup policy before the additive schema change. The migration adds parent passages and a nullable child link; it does not remove existing documents. Run it **before starting the R22 backend image**. Build the shared image now, but do not recreate backend/worker containers until the private CA file below exists; their Compose mounts require it:

```sh
cd "$TARGET_REPO"
docker compose exec -T postgres sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1' \
  < backend/migrations/20261014_evidence_chunk_parents.sql
docker compose build --no-cache backend
```

The parent backfill below preserves child/citation IDs and embeddings.

Check disk/RAM and `/proc/sys/vm/max_map_count` before starting OpenSearch. If map count is below 262144, have the Coder administrator set it. The Nexus image pull, architecture and capacity remain unverified. Keep the other four named volumes intact:

```sh
df -h .
free -h
cat /proc/sys/vm/max_map_count
docker compose config >/dev/null
podman pull public-docker-grp.nexus.ngine.htd.gov.sg/opensearchproject/opensearch:3.6.0
podman volume create cs-innovation_opensearch-data
docker compose up -d --no-deps opensearch
docker compose logs --tail=100 opensearch
mkdir -p scripts/company/opensearch_runtime/.runtime-records
podman cp opensearch:/usr/share/opensearch/config/root-ca.pem \
  scripts/company/opensearch_runtime/.runtime-records/root-ca.pem
chmod 0644 scripts/company/opensearch_runtime/.runtime-records/root-ca.pem
curl --fail --cacert scripts/company/opensearch_runtime/.runtime-records/root-ca.pem \
  --user admin https://localhost:9200/
```

`curl --user admin` prompts for the password. Copy only the public CA, never private keys. If TLS hostname validation fails, inspect the certificate and endpoint; keep verification enabled. The CA file is private runtime state mounted into backend and evidence-worker. Recreate all three consumers of the shared image after it exists, then link legacy children and index active Postgres chunks:

```sh
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
docker compose exec -T backend python -m app.services.evidence.parent_backfill
docker compose exec -T backend python -m app.services.evidence.parent_backfill --apply
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill --apply
```

Both backfill modules run a dry run first, then apply. Check a known child using `getEvidenceContext`: `parent` should contain surrounding source text, while `results` retain cited children. Run the existing R19 retrieval cases with Postgres as the baseline. Once indexed, change private `backend/.env` to `EVIDENCE_SEARCH_BACKEND=opensearch`, recreate backend and evidence-worker, and rerun the same cases. Compare answer-bearing passages at ranks 1/5/20, citations, scope/no-answer behavior and latency. Phrase coverage alone does not prove answer recall. OpenSearch query errors fall back to Postgres; successful empty results remain empty. No live OpenSearch query, model answer, Nexus pull or company Podman Compose execution has been verified locally.

For a retrieval rollback, set `EVIDENCE_SEARCH_BACKEND=postgres` in `backend/.env` and recreate backend and evidence-worker. To roll back code, restore the backed-up production paths and rebuild/recreate the shared backend image and its three consumers. Leave the additive Postgres schema and all five named volumes intact; no data or index deletion is needed.
