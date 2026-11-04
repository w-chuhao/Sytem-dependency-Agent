# 05. Start OpenSearch, configure its certificate, and populate indexes

[Setup index](README.md) | [Next: start and test the app](06-testing-and-first-use.md)

## 1. Check the company search configuration and host capacity

Use the company Compose configuration with OpenSearch settings and CA mounts
for the API, evidence worker, and memory worker.

The company stack uses a single-node Nexus OpenSearch **3.6.0** image with host networking and loopback HTTP binding. Root `.env` must privately supply a nonempty `OPENSEARCH_INITIAL_ADMIN_PASSWORD`; keep the working password for an already initialized store. Initially keep `EVIDENCE_SEARCH_BACKEND=postgres` in `backend/.env` while validating the projection.

```sh
df -h .
free -h
cat /proc/sys/vm/max_map_count
```

The server requires `vm.max_map_count` at least 262144; ask the Coder administrator if the host needs adjustment. Do not change host settings blindly. Allow sufficient persistent image/index storage and memory. The initial 512 MiB heap setting is a starting configuration, not a production capacity guarantee.

## 2. Verify the search volume and start OpenSearch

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

## 3. Create the CA certificate file before starting app containers

The OpenSearch container supplies a server root CA in its running OpenSearch container. This is **separate from the company/Nexus CA**. Under an approved production certificate setup, obtain the appropriate trusted CA chain instead of assuming the demo root remains correct.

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

## 4. Verify backend and worker certificate mounts and settings

The verified company Compose should mount the regular CA read-only at `/app/opensearch-root-ca.pem` and supply OpenSearch URL, username/password and CA path for backend, evidence-worker **and memory-worker**. Compose obtains the password from the private root `.env`.

Do not start app consumers before the file exists. Continue with chapter 06's startup, then return here for population. After startup:

```sh
podman exec backend test -f /app/opensearch-root-ca.pem
podman exec evidence-worker test -f /app/opensearch-root-ca.pem
podman exec memory-worker test -f /app/opensearch-root-ca.pem
podman exec backend python -c 'from app.core.config import get_settings; s=get_settings(); assert s.opensearch_url and s.opensearch_ca_cert and s.opensearch_password; print("PASS: search settings present; mode:",s.evidence_search_backend)'
podman exec backend python -c 'import app.services.memory.long_term.opensearch_backfill; print("PASS: memory backfill imports")'
```

An import cycle here requires repairing code imports and rebuilding the affected consumers. Reuploading documents cannot repair it.

## 5. Populate parent links and search indexes from Postgres

For legacy children, apply the reviewed parent migration from chapter 03, then
preview and apply the parent backfill only when needed:

```sh
docker compose exec -T backend python -m app.services.evidence.parent_backfill
```

Inspect the preview and selected database before applying:

```sh
docker compose exec -T backend python -m app.services.evidence.parent_backfill --apply
```

Parent backfill links existing children without changing their IDs or embeddings.
Next use the [evidence and memory backfill commands](../code-changes.md#repair-missing-or-stale-document-and-memory-search-indexes),
checking the configured destinations and counts before apply. For an empty new
database, ingest/promote the approved test data in chapter 06 first.

The same command guide explains document reindexing for stale entries. For refresh
reference guards and checkpoint behavior, see [stored-document refresh safeguards](../company/operations.md#understand-stored-document-refresh-and-handle-failures).

Content filtering requires no OpenSearch upgrade or mapping change. Its filtering works on
existing indexed chunks after code deployment; new chunking requires stored-source
processing. Normal document ingestion calls `ensure_index()` and creates a missing
configured document index with the required mapping. Projection errors are caught
separately, so successful Postgres ingestion alone does not prove search writes.
Memory-index creation occurs separately when eligible memories are projected.

## 6. Check index counts and verify the selected search backend

Allow an index refresh before comparing active Postgres counts with search counts:

```sh
curl --fail --cacert "$SEARCH_CA_DIR/root-ca.pem" --user admin https://localhost:9200/evidence-chunks-v1/_count
curl --fail --cacert "$SEARCH_CA_DIR/root-ca.pem" --user admin https://localhost:9200/memory-chunks-v1/_count
```

Use actual configured names if different. HTTP 404 means check the name and whether that index exists; zero means no indexed documents. Neither is proof the source is absent from Postgres. Counts alone do not verify scope/citations or ranking.

Once indexed, edit private `backend/.env` to select `EVIDENCE_SEARCH_BACKEND=opensearch` or `auto`, then recreate backend and both workers as described in chapter 07. No image build is required for this env-only change. Call direct document and shared search in chapter 06, requiring intended backend diagnostics.

A document result should identify `searchBackend=opensearch` and `rankingMethod=rrf`. Shared search has independent document/memory backend diagnostics. OpenSearch errors fall back to Postgres; a successful empty search stays empty. A successful chat using only `recallLongTermMemory` does not qualify this search path.

## Apply document review or ranking changes after initial setup

Keep ranking experiments off during initial search acceptance. Review changes
need processing refresh; ranking-only settings do not. See the
[review and ranking update rules](../company/operations.md#apply-document-review-changes-or-adjust-search-ranking)
and [retrieval contracts](../data/document-processing-and-search.md#adjust-search-ranking-and-optional-reranking).

## Diagnose search failures after setup

Validate document and active-memory retrieval separately. Inspect index counts,
scopes, citations, backend diagnostics, and worker configuration.

If Lucene prefetch raises `Operation not permitted` in
`MappedMemoryUtils.isLoaded0`, review memory-mapping support. If required, set
`node.store.allow_mmap=false`, recreate OpenSearch with its volume retained,
and follow the [runtime checks](../../docs/app/opensearch-trial.md#runtime-failures-and-recovery-checks).
Transport failures alone do not require reingestion.

Further implementation details: [OpenSearch runbook](../../docs/app/opensearch-trial.md).
