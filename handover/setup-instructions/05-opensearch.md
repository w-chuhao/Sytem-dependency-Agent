# 05. Start OpenSearch, install its CA, and populate search

[Setup index](README.md) | [Next: start and test the app](06-testing-and-first-use.md)

## 1. Confirm the overlay and runtime prerequisites

Use evidence R22 or equivalent merged application/Compose code. Shared document/memory search additionally requires R23 and the R24 import/worker configuration fix. Compare live Compose edits before using a transfer file. `company_code/compose.yaml` alone predates the OpenSearch service.

The candidate uses a single-node Nexus OpenSearch **3.6.0** image with host networking and loopback HTTP binding. Root `.env` must privately supply a nonempty `OPENSEARCH_INITIAL_ADMIN_PASSWORD`; keep the working password for an already initialized store. Initially keep `EVIDENCE_SEARCH_BACKEND=postgres` in `backend/.env` while validating the projection.

```sh
df -h .
free -h
cat /proc/sys/vm/max_map_count
```

The transfer calls for `vm.max_map_count` at least 262144; ask the Coder administrator if the host needs adjustment. Do not change host settings blindly. Allow sufficient persistent image/index storage and memory. The initial 512 MiB heap setting is a candidate baseline, not a production capacity guarantee.

## 2. Start only the search server

First inspect the external volume. Create it only if it is a genuinely new search projection destination, not when investigating apparently missing retained storage:

```sh
podman volume inspect cs-innovation_opensearch-data --format '{{.Name}} {{.Mountpoint}}'
```

For the confirmed new projection store:

```sh
podman volume create cs-innovation_opensearch-data
```

Then:

```sh
podman pull public-docker-grp.nexus.ngine.htd.gov.sg/opensearchproject/opensearch:3.6.0
docker compose up -d --no-deps opensearch
docker compose logs --tail=100 opensearch
```

If pull/unpack fails with insufficient space, resolve capacity without deleting durable volumes or Podman graphroot. A process that starts or a cluster that becomes green still needs the application checks below.

## 3. Create the regular CA bind source before app containers

R22's runtime candidate supplies a server root CA in its running OpenSearch container. This is **separate from the company/Nexus CA**. Under an approved production certificate setup, obtain the appropriate trusted CA chain instead of assuming the demo root remains correct.

```sh
SEARCH_CA_DIR=scripts/company/opensearch_runtime/.runtime-records
mkdir -p "$SEARCH_CA_DIR"
chmod 0700 "$SEARCH_CA_DIR"
if test -d "$SEARCH_CA_DIR/root-ca.pem"; then
  printf '%s\n' 'STOP: the intended CA file path is a directory; inspect the bind source first.'
  exit 1
fi
podman cp opensearch:/usr/share/opensearch/config/root-ca.pem "$SEARCH_CA_DIR/root-ca.pem"
chmod 0644 "$SEARCH_CA_DIR/root-ca.pem"
test -f "$SEARCH_CA_DIR/root-ca.pem"
openssl x509 -in "$SEARCH_CA_DIR/root-ca.pem" -noout -subject -issuer -dates -fingerprint -sha256
curl --fail --cacert "$SEARCH_CA_DIR/root-ca.pem" --user admin https://localhost:9200/
```

Verify any replacement of an existing CA against the intended server before overwriting it. `--user admin` prompts for its password. Copy only the public CA, never a private key. Keep certificate/runtime paths locally excluded as in chapter 01.

If an earlier start created a directory at the intended CA path, stop the affected stateless consumers, inspect it and preserve anything unexpected. An empty mistaken directory can be removed with `rmdir` after confirming its exact path, then the certificate can be copied. Do not recursively delete a computed certificate directory. TLS hostname failures need the correct endpoint/certificate, not `curl -k`.

## 4. Check all app consumer mounts and settings

The verified R24-based Compose should mount the regular CA read-only at `/app/opensearch-root-ca.pem` and supply OpenSearch URL, username/password and CA path for backend, evidence-worker **and memory-worker**. R22 lacked the memory-worker additions; R24 supplies them. Compose obtains the password from the private root `.env`.

Do not start app consumers before the file exists. Continue with chapter 06's startup, then return here for population. After startup:

```sh
podman exec backend test -f /app/opensearch-root-ca.pem
podman exec evidence-worker test -f /app/opensearch-root-ca.pem
podman exec memory-worker test -f /app/opensearch-root-ca.pem
podman exec backend python -c 'from app.core.config import get_settings; s=get_settings(); assert s.opensearch_url and s.opensearch_ca_cert and s.opensearch_password; print("PASS: search settings present; mode:",s.evidence_search_backend)'
podman exec backend python -c 'import app.services.memory.long_term.opensearch_backfill; print("PASS: memory backfill imports")'
```

An import cycle here is a code problem addressed by R24, not corrupt source data. Reuploading documents cannot repair it.

## 5. Populate from authoritative records

For legacy children, apply the reviewed parent migration from chapter 03, then count/link parents as needed. Run the dry runs before applying:

```sh
docker compose exec -T backend python -m app.services.evidence.parent_backfill
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill
```

After verifying destinations and counts:

```sh
docker compose exec -T backend python -m app.services.evidence.parent_backfill --apply
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill --apply
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill --apply
```

Parent backfill preserves existing child IDs and embeddings. Search backfills project stored chunks/vectors; they do not re-extract or re-embed. An empty new database legitimately gives zero active counts. In that case ingest/promote the approved test data in chapter 06 and repeat verification; do not assume a created empty index represents complete ingestion.

Memory backfill reconciles inactive/expired entries. Evidence backfill upserts active children but does not remove every stale indexed document. Clearing Postgres does not clear search. Use a fresh compatible index for a deliberate fresh corpus or a reviewed stale-index cleanup; do not delete an index as a generic repair.

If installed, R30 `python -m app.rag_refresh --reindex --apply` reconciles the
document projection for selected active sources from existing Postgres data,
including removal of obsolete entries for those sources. Automatic `--apply`
also refreshes changed processing stages; ordinary backfill does not. It does
not operate on the memory index. See [R30 commands](../company/operations.md#stored-document-refresh-r30).

R29 requires no OpenSearch upgrade or mapping change. Its filtering works on
existing indexed chunks after code deployment; new chunking requires stored-source
processing. Normal document ingestion calls `ensure_index()` and creates a missing
configured document index with the required mapping. Projection errors are caught
separately, so successful Postgres ingestion alone does not prove search writes.
Memory-index creation occurs separately when eligible memories are projected.

## 6. Check counts and actual search

Allow an index refresh before comparing active Postgres counts with search counts:

```sh
curl --fail --cacert "$SEARCH_CA_DIR/root-ca.pem" --user admin https://localhost:9200/evidence-chunks-v1/_count
curl --fail --cacert "$SEARCH_CA_DIR/root-ca.pem" --user admin https://localhost:9200/memory-chunks-v1/_count
```

Use actual configured names if different. HTTP 404 means check the name and whether that index exists; zero means no indexed documents. Neither is proof the source is absent from Postgres. Counts alone do not verify scope/citations or ranking.

Once indexed, edit private `backend/.env` to select `EVIDENCE_SEARCH_BACKEND=opensearch` or `auto`, then recreate backend and both workers as described in chapter 07. No image build is required for this env-only change. Call direct document and shared search in chapter 06, requiring intended backend diagnostics.

A document result should identify `searchBackend=opensearch` and `rankingMethod=rrf`. Shared search has independent document/memory backend diagnostics. OpenSearch errors fall back to Postgres; a successful empty search stays empty. A successful chat using only `recallLongTermMemory` does not qualify this search path.

## Recorded company boundary

October 20 logs now show a completed `searchKnowledge` request with document
passages and an active memory, both retrieved through OpenSearch without fallback.
This supersedes the October 19 retrieval uncertainty. Full corpus counts, exact
R24 source/worker rollout and the effective memory-mapping setting remain
unaudited. See the [current checkpoint](../../company-context/archive/sessions/current-session-2026-10-20.md).

During diagnosis, Lucene prefetch failed with `Operation not permitted` in
`MappedMemoryUtils.isLoaded0`. The proposed workaround was
`- node.store.allow_mmap=false` in the OpenSearch service environment and
recreation of that service with its volume retained. A later connection-refused/
503 interval was followed by successful authenticated HTTPS and application
search. Use the [runtime recovery checks](../../docs/app/opensearch-trial.md#runtime-failures-and-recovery-checks)
if this recurs; these failures alone do not call for reingestion.

Maintained commands and behavior: [OpenSearch runbook](../../docs/app/opensearch-trial.md), [R22 README](../../company-context/transfers/versions.md#company_evidence_opensearch_single_compose_r22_2026-10-16), [R24 README](../../company-context/transfers/versions.md#company_shared_knowledge_search_hotfix_r24_2026-10-19).
