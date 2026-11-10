# OpenSearch Migration Status And Expansion

Uploaded evidence has now crossed this migration boundary: the retrieval
service can use OpenSearch BM25 and vector candidates behind the existing API
and tool contracts, while Postgres remains authoritative and provides fallback.
The broader Plan B material remains useful for outages and for future source
families that have not yet been indexed in OpenSearch.

## Limits Of Plan B

Plan B is suitable when:

- the project is early or medium scale
- company approval for OpenSearch is uncertain
- most searchable sources are memories, runbooks, and incident summaries
- logs are handled by Loki
- metrics are handled by Prometheus

Plan B becomes weaker when:

- document volume grows very large
- many teams need fast faceted search and aggregations
- operational search needs complex ranking across many source types
- raw logs need to be searched with document-style analytics
- the system needs OpenSearch-style dashboards or search operations

For uploaded evidence, OpenSearch is now the rebuildable search projection and
Postgres remains the app-owned source of truth. The same pattern can be extended
later to additional operational sources.


## Implemented uploaded-evidence migration

The service boundary allowed OpenSearch to be added without changing LangGraph
tool or frontend response shapes.

Good boundary:

```text
LangGraph tool: searchOperationalEvidence(...)
  -> RetrievalService
      -> OpenSearch evidence candidates today
      -> Postgres validation and fallback
```

The agent should depend on normalized evidence records, not on where search was
executed.


## Index Strategy

The current long-term memory path can start with normal `pgvector` indexes.
Future `rag_chunks` should use both full-text and vector indexes:

```text
GIN index on search_tsvector
GIN or B-tree indexes on metadata filters such as system_ids, source_type,
environment, status, tenant/workspace, and time
vector index on embedding for semantic recall
```

Use IVFFlat when the dataset is modest and operationally simple. Consider HNSW
when recall and latency matter more than write/index cost. Consider
`pgvector-scale` or StreamingDiskANN only after measuring that normal
`pgvector` indexes do not meet filtered-search latency or recall targets.

The current uploaded-evidence implementation follows this sequence:

1. Keep Postgres authoritative for memory, ingestion jobs, and source metadata.
2. Backfill OpenSearch indexes from Postgres `rag_sources`, `rag_chunks`, and
   `long_term_memories`.
3. Switch selected retrieval paths behind the same `EvidenceRetrievalService`.
4. Keep Loki and Prometheus as log and metric truth unless the deployment
   deliberately chooses OpenSearch for raw logs.
5. Keep `pgvector` as fallback memory retrieval even if OpenSearch projection
   is temporarily unavailable.
