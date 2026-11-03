# OpenSearch evidence search workflow

For optional exact-match boosts, Postgres RRF experiments, bounded reranking,
and benchmark/rollback settings, see [V4 retrieval](rag-v4-retrieval.md).

The filename is retained for link compatibility; this is the implemented
uploaded-evidence workflow, not a temporary trial design. The October 16
company R22 package carries the application and main-Compose changes. Company
runtime verification is still in progress.

The current implementation makes OpenSearch the primary retrieval engine for uploaded evidence
when `OPENSEARCH_URL` is configured. `EVIDENCE_SEARCH_BACKEND=auto` selects it;
`postgres` forces the comparison or rollback path. The existing
`searchUploadedEvidence` tool and `/api/evidence/search` response contract remain
unchanged. No OpenSearch server, model, or Python dependency is installed here:
the backend uses its standard-library HTTP client and an endpoint you provide.

## End-to-end path

```text
Upload and explicit review/confirm
  -> Docling or native extraction, then section-aware chunks
  -> backend embedding service
  -> Postgres source, parent/child chunks, embeddings, status, citations
  -> OpenSearch index of active chunks, stable IDs, filters, text, vectors

Question -> approved searchUploadedEvidence tool / evidence search API
  -> backend embeds the query once
  -> OpenSearch BM25 text search + filtered vector k-NN
  -> reciprocal rank fusion of both candidate lists
  -> Postgres recheck of active status, scope, filters, and current citation text
  -> top cited passages -> answer synthesis and citation verification
```

The OpenSearch index is the normal search path. Postgres owns source approval,
access scope, citation text, and lifecycle; Neo4j owns graph relationships.
OpenSearch indexes citeable children; Postgres supplies bounded parent context
through `getEvidenceContext` when a retrieved child needs more surrounding text.
The R23 shared-search implementation also projects active long-term memory
chunks into a separate `memory-chunks-v1` index. Postgres still owns memory
status, expiry, embeddings, and evidence references. The existing
`/api/evidence/search` remains document-only; `/api/knowledge/search` and
`searchKnowledge` combine document and memory candidates. R24 repairs the
memory-backfill import cycle and supplies the missing OpenSearch settings to
the company memory-worker. Neither revision indexes logs, tickets, metrics,
or graph nodes.

OpenSearch provides BM25 lexical relevance and Faiss HNSW vector candidates.
The backend currently makes two OpenSearch queries and combines their ranks
with RRF. It asks each query for up to 20-80 candidates, depending on the final
result limit. RRF does not read document text as a model would. The Postgres
recheck can remove stale or unauthorized hits, but stale hits can still occupy
candidate slots until the index is rebuilt. A successful empty OpenSearch
result stays empty so missing-index problems remain visible in evaluation. An
OpenSearch request error falls back to the Postgres hybrid search path.

## Proving which path ran

An ordinary chat completion does not prove OpenSearch use because LangGraph may
choose graph or long-term-memory tools without calling uploaded-evidence search.
For an end-to-end evidence request, the tool trace must contain
`searchUploadedEvidence`. A nonempty OpenSearch-backed result contains:

```json
{
  "retrievalDiagnostics": {
    "searchBackend": "opensearch",
    "rankingMethod": "rrf"
  }
}
```

Call `/api/evidence/search` directly when testing retrieval independently of
agent tool choice. The current successful OpenSearch search and ingestion paths
do not emit explicit application INFO logs. Search errors log the Postgres
fallback, and projection errors tell the operator to run backfill. Therefore,
also verify that the configured evidence index exists and that its document
count changes after ingestion. OpenSearch-managed indices such as
`top_queries-*` are not evidence that `evidence-chunks-v1` was used.

## Configure and populate

Use an approved OpenSearch endpoint with k-NN and filtered Faiss HNSW support.
The index dimensions must match `AI_EMBEDDING_DIMENSIONS` (2560 by default).
Check the actual server version and mapping support before using a company
endpoint. Credentials require HTTPS; keep them and private CA files outside the
repository. TLS verification stays enabled. Set the same OpenSearch settings
for the backend and ingestion worker if they have separate environments.

```text
EVIDENCE_SEARCH_BACKEND=postgres
OPENSEARCH_URL=https://your-internal-opensearch
OPENSEARCH_EVIDENCE_INDEX=evidence-chunks-v1
OPENSEARCH_USERNAME=...
OPENSEARCH_PASSWORD=...
OPENSEARCH_CA_CERT=...
```

Use a fresh index name for the first build. Keep `postgres` forced until the
evidence backfill below has populated the index and a direct search has been
checked. Newly completed evidence jobs also project active chunks. A failed
projection leaves the completed Postgres job intact and can be repaired with
backfill. Never point an index at embeddings with a different dimension or
model without rebuilding it.

## Backfill, reingestion, and Postgres repair

An OpenSearch backfill copies **existing authoritative Postgres rows** into a
rebuildable search index. It does not rerun Docling, split text again, call the
embedding model again, or restore missing Postgres records. Use it after a CA,
network, or worker projection failure, after creating a fresh compatible index,
or to check/repair a count mismatch. Both commands default to a read-only count;
`--apply` creates the configured index if needed and writes active chunks.
Run from the repository root after the backend image and relevant workers have
the required code and OpenSearch CA mount:

```sh
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill --apply
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill --apply
```

The evidence backfill is available with R22. The memory backfill requires R23
and the R24 import fix on the company machine. It projects only active,
unexpired memories and reconciles indexed memories that have become inactive or
expired. A generated AI-summary draft is absent until promotion creates an
active memory. Both backfills reuse stable chunk IDs, so rerunning does not
create duplicate records. An `--apply` count of zero can still create an empty
index; check the count before assuming documents or memories were indexed.

Before relying on search, compare active Postgres chunk counts with the two
OpenSearch index counts, call the direct search API, and require diagnostics to
report OpenSearch rather than Postgres fallback. A green cluster or an index
creation log alone does not prove that any chunks were indexed. A 404 on a
configured index search commonly means that index is absent; check the exact
configured name before changing data. If backfill itself raises an import,
configuration, TLS, mapping, or embedding-dimension error, fix that cause and
rerun it; reuploading documents does not repair code or connection errors.
The dry-run outputs above give the active Postgres chunk counts. On the company
host, after `--apply` and an index refresh, inspect the matching OpenSearch
counts with the mounted CA's host copy; `--user admin` prompts for the password:

```sh
CA=scripts/company/opensearch_runtime/.runtime-records/root-ca.pem
curl --fail --cacert "$CA" --user admin https://localhost:9200/evidence-chunks-v1/_count
curl --fail --cacert "$CA" --user admin https://localhost:9200/memory-chunks-v1/_count
```

Use the actual `OPENSEARCH_EVIDENCE_INDEX` and `OPENSEARCH_MEMORY_INDEX` values
if they differ from these defaults. A lower index count needs investigation;
equal counts still need a direct scoped search and citation check.

Postgres needs no equivalent **routine projection backfill** because ingestion
writes the authoritative rows there directly, and its database indexes track
those writes. If a Postgres row is missing, OpenSearch cannot rebuild it; use
the original source and ingestion workflow or a verified database backup.
Schema changes may include a targeted Postgres migration or data backfill: for
example, `app.services.evidence.parent_backfill` links legacy child chunks to
new parent passages without re-embedding. That is separate from repairing a
missed OpenSearch projection. Database maintenance such as `REINDEX` is also
not an application-data backfill.

Reingest only when the authoritative extracted text, chunking, or embeddings
must change, or when the Postgres source rows really are gone. A deliberate
fresh dataset should use fresh OpenSearch index names or a separately verified
index-cleanup procedure; clearing Postgres does not clear either search index.

Compare the same reviewed RAG questions with `EVIDENCE_SEARCH_BACKEND=postgres`
and `EVIDENCE_SEARCH_BACKEND=opensearch`. Measure answer-bearing chunk
Hit@1/5/20, reviewed relevance, no-answer behavior, citation usefulness, and
latency. Check that all intended active chunks are indexed and that scoped
queries cannot return another scope's source. A retrieval-only evaluator does
not validate live LangGraph tool selection or answer synthesis; test those
separately. Then use `auto` for the normal OpenSearch path. Force `postgres`
for rollback or baseline comparison; OpenSearch errors also trigger it.

Changing only `.env` values requires recreating the affected consumers
(backend, evidence-worker, and memory-worker when memory projection settings
change), not rebuilding their image. Clearing and reingesting Postgres evidence
can replace the **evidence** backfill for a deliberately fresh document dataset;
it does not reconstruct existing long-term memories or replace their backfill.
Use a fresh evidence index name so old chunk IDs do not remain in candidate
searches.

## Runtime failures and recovery checks

Diagnose the exception before changing source data:

- `IsADirectoryError` at CA loading: the configured CA path must name a regular
  PEM file in each client container. Verify the host bind source and container
  target; a missing bind source may have become a directory.
- HTTP 404 on an index search: verify the configured index name and existence,
  then backfill authoritative rows if its projection is absent or incomplete.
- HTTP 500 with Lucene `MappedMemoryUtils.isLoaded0` and `Operation not permitted`:
  inspect OpenSearch logs. The company workaround proposed after this error was
  `- node.store.allow_mmap=false` under the OpenSearch service environment,
  followed by recreation of that service while preserving its data volume.
  This disables memory-mapped reads for the default index store. Check for
  explicitly configured `mmapfs`/`hybridfs` indexes first; those stores require
  memory mapping. The precise runtime permission restriction was not established.
- Connection refused or HTTP 503: check container state, startup/cluster logs,
  and the endpoint from the client environment. A later successful request can
  indicate recovery, but does not by itself establish why the earlier one failed.

After recovery, test actual search as well as the root endpoint. Require shared
diagnostics `documentBackend: opensearch` and `memoryBackend: opensearch` when
testing both sources; examine per-document ranking diagnostics and cited content.
A successful empty search remains empty. Fixing transport or file-read settings
does not itself require backfill, reingestion, or an index-name change; repair
projections only when they were missed or a compatible index needs rebuilding.

The [October 20 company checkpoint](../../company-context/archive/sessions/current-session-2026-10-20.md)
records successful mixed retrieval after these failures, with corpus counts and
effective runtime settings still unaudited. OpenSearch documents
[memory-mapping configuration](https://docs.opensearch.org/latest/install-and-configure/configuring-opensearch/configuration-system/)
and [index store types](https://docs.opensearch.org/latest/install-and-configure/configuring-opensearch/index-settings/).

## Where a cross-encoder reranker fits

A cross-encoder takes the question and one candidate passage together and
scores how well that passage answers the question. Unlike an embedding search,
it can inspect their token-level relationship, so it can move an answer-bearing
passage from rank 3-5 to rank 1. It is slower because it scores each candidate
pair separately. The intended stage is after BM25/vector retrieval and RRF,
over perhaps 20-50 candidates, before selecting the final five cited passages.
It cannot recover an answer absent from that candidate set.

No cross-encoder model or rerank processor is configured by the current implementation.
OpenSearch supports a separate model-backed `rerank` search pipeline, but it
requires a deployed compatible model and server configuration. Evaluate
retrieval Hit@20 first; if answers are usually present there but ranked poorly,
test reranking against the same labeled questions. If answers are missing at
Hit@20, investigate extraction, chunking, metadata filters, indexing, or query
coverage before adding a reranker. OpenSearch-native hybrid RRF is also
available in supported versions; this branch uses backend RRF so it can work
without assuming a specific server-side search-pipeline version.

OpenSearch reference: [hybrid search](https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/index/),
[filtered k-NN](https://docs.opensearch.org/latest/vector-search/filter-search-knn/efficient-knn-filtering/),
and [cross-encoder reranking](https://docs.opensearch.org/latest/search-plugins/search-relevance/rerank-cross-encoder/).
