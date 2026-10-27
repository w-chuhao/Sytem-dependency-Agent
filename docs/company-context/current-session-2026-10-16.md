# Company OpenSearch rollout handover - October 16, 2026

## Current decision

OpenSearch is now the selected and implemented primary search engine for
uploaded evidence. Postgres remains authoritative for sources, jobs, child and
parent passages, embeddings, scope, lifecycle, citation text, memory, and audit.
OpenSearch contains a rebuildable projection of active child chunks. The
Postgres hybrid retrieval path remains available for comparison and fallback.

Evidence R22 is the current cumulative company transfer. It combines the R20
parent/child and OpenSearch application code with the R21 main-Compose server
integration. The user confirmed AI-agent orchestration R6 was already applied.
The company Compose uses the Nexus image
`public-docker-grp.nexus.ngine.htd.gov.sg/opensearchproject/opensearch:3.6.0`,
host networking, and the external volume `cs-innovation_opensearch-data`.

## Reported rollout state

- Initial full Compose startup built the Postgres, Neo4j, backend, and frontend
  images successfully, but first failed because the external OpenSearch volume
  did not exist. The volume was then created and later appeared in
  `podman system df -v` with zero indexed data.
- A subsequent OpenSearch image pull failed while unpacking with `no space left
  on device`. Rootless Podman storage is on the persistent `/home/coder`
  filesystem, which was 9.8 GiB total with about 2.2 GiB available. The large
  removable caches reported were approximately 2.8 GiB under `.cache/pip` and
  816 MiB under `.npm`; clearing those caches does not uninstall packages from
  images or host environments.
- The user later reported that OpenSearch built successfully. No final pull,
  container log, HTTPS response, or index response was pasted, so server health
  and version remain to be verified from the live machine.
- Earlier generated `podman run` commands showed both
  `OPENSEARCH_INITIAL_ADMIN_PASSWORD=` and `OPENSEARCH_PASSWORD=` empty. R22
  expects one private `OPENSEARCH_INITIAL_ADMIN_PASSWORD` in the project-root
  `.env`; Compose maps it to the OpenSearch bootstrap variable and to the app
  containers as `OPENSEARCH_PASSWORD`. Search selection and index name live in
  private `backend/.env` as `EVIDENCE_SEARCH_BACKEND` and
  `OPENSEARCH_EVIDENCE_INDEX`.
- OpenSearch's public demo CA must be copied from the running server container
  to `scripts/company/opensearch_runtime/.runtime-records/root-ca.pem`. Compose
  mounts that file read-only as `/app/opensearch-root-ca.pem` in backend and
  evidence-worker. The existing company/Nexus root CA is a separate trust root.
- After an `.env` change, a container was reported as created 24 minutes earlier
  but up for only eight seconds. That proves a restart, not necessarily a
  replacement. The following backend `curl` could not connect. The live
  `EVIDENCE_SEARCH_BACKEND` value, backend Uvicorn startup, CA mount, and
  OpenSearch connectivity therefore remain unverified.
- No parent backfill, OpenSearch backfill, clean reingestion, or R19 comparison
  has been confirmed complete. OpenSearch is the current implementation choice;
  live retrieval quality is still an acceptance check.

## Retrieval and ingestion behavior

`EVIDENCE_SEARCH_BACKEND` controls reads only. Ingestion always writes the
authoritative Postgres records. When `OPENSEARCH_URL` is configured, a completed
source is also projected to OpenSearch regardless of whether reads are still
forced to `postgres`. Existing documents can be upgraded by running the parent
backfill and OpenSearch backfill. If the evidence data is disposable, a clean
reingestion with a fresh index name is an alternative; clearing Postgres alone
does not remove stale OpenSearch documents.

The current OpenSearch retrieval path runs BM25 and filtered Faiss HNSW vector
queries, combines their ranks with backend reciprocal-rank fusion, then asks
Postgres to recheck scope, active status, filters, citation text, and parent
context. Request errors fall back to Postgres. There is no cross-encoder
reranker yet.

## Safe company operations

An `.env`-only change requires container replacement, not an image rebuild.
With Podman Compose 1.0.6, replace services one at a time for clear failure
isolation:

```sh
docker compose up -d --force-recreate --no-deps backend
curl --fail http://127.0.0.1:8000/health
docker compose up -d --force-recreate --no-deps evidence-worker
docker compose up -d --force-recreate --no-deps memory-worker
```

If Podman only restarts an old container, stop and remove that named stateless
container, then run `docker compose up -d --no-deps SERVICE`. Never add `-v`.
Verify non-secret settings with `podman exec`; do not print expanded Compose
configuration containing passwords.

For a backend source change, build the shared image once, recreate backend and
both workers, verify health/logs, then reclaim only stopped project containers
and dangling prior images:

```sh
docker compose build backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps evidence-worker
docker compose up -d --force-recreate --no-deps memory-worker
podman container prune -f --filter 'label=io.podman.compose.project=cs-innovation'
podman image prune -f
```

Routine low-space builds should retain build cache. Use `--no-cache` only when
there is evidence that cached layers are invalid. Never use `podman image prune
-a`, volume pruning, `down -v`, `podman system reset`, or manual deletion below
the Podman graphroot. Preserve all five named volumes.

## Next verification

1. Confirm the root `.env` password expands to a non-empty value without
   printing it.
2. Confirm `root-ca.pem` is a regular file, not a directory created by an early
   bind mount.
3. Confirm the OpenSearch container is running and its HTTPS response reports
   3.6.0 using that CA.
4. Replace backend and evidence-worker, verify their non-secret search settings,
   backend health, and clean logs.
5. Populate the index through backfill or clean reingestion, then compare the
   same R19 cases before accepting OpenSearch retrieval.

No credentials, certificates, private cases, or company documents are stored in
this handover.
