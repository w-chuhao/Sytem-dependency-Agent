# Company OpenSearch runtime evidence - October 19, 2026

This is a historical checkpoint. The [October 20 update](current-session-2026-10-20.md)
supersedes its unresolved retrieval status with a successful shared-search trace
reporting OpenSearch for both documents and memories. The evidence and limits
below describe what was known before that later trace.

## Later October 19 search and backfill evidence

Later user-provided live logs narrow the earlier uncertainty below. The backend
initially fell back to Postgres because `OPENSEARCH_CA_CERT` named a **directory**
at `/app/opensearch-root-ca.pem`; the host bind-mount source was also a
directory. The OpenSearch container had a regular
`/usr/share/opensearch/config/root-ca.pem`. After the CA-path repair, both
evidence and memory search reached an HTTPS endpoint but received HTTP 404 for
their configured index searches. Subsequent OpenSearch logs show
`evidence-chunks-v1` being **created**. No count or successful application
search was supplied, so document population and retrieval remain unverified.

The user then ran the R23 memory backfill. Both its dry run and `--apply`
failed before reading Postgres because importing the module followed an eager
`evidence/__init__.py` export back into the partially initialized memory
ingestion pipeline. This is a Python import cycle, not corrupt Postgres data;
reingesting documents cannot repair it. R24 is a prepared two-file hotfix that
loads the evidence package export lazily and adds OpenSearch settings plus the
CA mount to the R22-based `memory-worker` Compose service. User logs show R23
paths executing in the live backend, but do not establish that R24 was applied
or that either backfill completed. Compare the live Compose file before using
R24; its packaged version is based on R22, not a live snapshot.

Operationally, run the memory dry run and `--apply` **after** R24 is merged and
the shared backend image/consumers are recreated. Run evidence backfill if the
active Postgres evidence count exceeds the OpenSearch count. These backfills
repair search projections from authoritative Postgres rows; neither reingests
documents. The memory backfill reconciles inactive/expired entries; the evidence
backfill does not delete stale index entries. See the
[backfill runbook](../../../docs/app/opensearch-trial.md#backfill-reingestion-and-postgres-repair)
for commands and the distinction from Postgres migrations/restores.

## What the supplied logs establish

The captured graph-chat request completed with HTTP 200. Its tool trace called
`resolveSystemReference` followed by `recallLongTermMemory`, then generated and
verified an answer. It did not call `searchUploadedEvidence`. That request
therefore used Neo4j for system resolution and Postgres/pgvector for long-term
memory; it did not execute uploaded-evidence retrieval through OpenSearch or
the Postgres evidence fallback. The memory event field
`fallback_used: false` belongs to memory retrieval and is not an OpenSearch
status.

The supplied OpenSearch logs show the single node changing from yellow to
green and creating a `top_queries-*` index. This is evidence that the
OpenSearch process and shard allocation were operating at that time.
`top_queries-*` is not the configured application evidence index
`evidence-chunks-v1`, so those lines do not prove evidence ingestion or search.
The repeated `No resource usage stats available for node` messages did not
prevent the cluster from reaching green in the captured interval.

The Neo4j `displayName` unknown-property notification and the LangGraph
pending-deprecation warning are separate from OpenSearch evidence retrieval.
Neither explains whether an evidence request used OpenSearch.

## Earlier R22 storage and retrieval boundary

At the earlier R22 checkpoint, OpenSearch was the primary candidate-search
engine only for uploaded evidence. R23 later added a separate active-memory
index for shared knowledge search; the original `recallLongTermMemory` tool
still uses Postgres/pgvector:

```text
searchUploadedEvidence or POST /api/evidence/search
  -> OpenSearch BM25 and vector candidate searches
  -> backend reciprocal-rank fusion
  -> Postgres scope, lifecycle, filter, citation, and parent-context checks
```

Other paths intentionally remain outside OpenSearch:

- `recallLongTermMemory` uses authoritative Postgres/pgvector memory records;
- graph resolution and dependency queries use Neo4j;
- `getEvidenceContext` reads bounded parent/child context from Postgres;
- an OpenSearch evidence-request error uses the Postgres evidence fallback.

The LangGraph agent chooses approved tools. A question about a previous
incident can select only memory, only uploaded evidence, or both. Merely asking
the browser chat a question does not guarantee an OpenSearch request.

## What remains unverified

The pasted backend excerpt omitted the ingestion interval and no
evidence-worker logs were supplied. Current successful OpenSearch projection is
silent; only projection failure emits an application exception log. The
captured OpenSearch INFO logs also do not list every request. Consequently, the
following still need direct verification:

1. backend and evidence-worker loaded non-empty OpenSearch settings and the
   intended `EVIDENCE_SEARCH_BACKEND` value;
2. `evidence-chunks-v1` exists with the expected mapping and a nonzero document
   count after ingestion/backfill;
3. a direct `/api/evidence/search` result contains
   `retrievalDiagnostics.searchBackend = opensearch` and
   `rankingMethod = rrf`;
4. an end-to-end chat trace calls `searchUploadedEvidence` when document
   evidence is required.

For ingestion verification, inspect `evidence-worker`, not only backend. The
backend normally shows upload/confirm/status API traffic, while the worker runs
conversion, embedding, Postgres persistence, and OpenSearch projection. Compare
the `evidence-chunks-v1` count before and after a known ingestion or run the
idempotent OpenSearch backfill.

## Operational conclusion

The new logs improve the rollout status from "OpenSearch process unverified"
to "OpenSearch node reached green." They do not yet establish that the RAG
index was populated or that the observed chat request used it. No new source
change or transfer revision was requested or prepared from this diagnosis.
