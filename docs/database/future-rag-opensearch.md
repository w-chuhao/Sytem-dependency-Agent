# Future RAG And OpenSearch Storage

## Future Plan B Postgres RAG Role

When OpenSearch is not available, Postgres can support a corporate-grade
fallback for curated RAG data if it is kept disciplined. It should store
summaries, chunks, source metadata, embeddings, and evidence references, not raw
observability firehose data.

Useful future tables:

```text
rag_sources
  source identity, type, title, URI/reference, system IDs, environment,
  lifecycle status, deletion/supersession state, and source metadata

rag_chunks
  chunk text, token count, source window, system IDs, metadata, full-text search
  vector, embedding provider/model/dimensions, pgvector embedding, status

ingestion_jobs
  source type, source URI/reference, stage/status, record and chunk counts,
  indexed count, error count, error summary, timestamps, retry information
```

The Plan B ingestion lifecycle should mirror the RAG pipeline:

```text
Bronze/raw
  original source or source reference, such as a runbook, incident report,
  Loki query window, or Prometheus query window

Silver/extracted
  text, source IDs, timestamps, system IDs, signal type, severity, and
  normalized metadata

Gold/enriched
  compact summaries, chunks, full-text vectors, pgvector embeddings, labels,
  and evidence references stored in Postgres
```

Postgres full-text search should cover exact terms such as system IDs, incident
IDs, error codes, exception names, Kubernetes object names, and configuration
keys. `pgvector` should support semantic retrieval over compact summaries,
runbook chunks, incident summaries, investigation summaries, and
`failure_pattern` memories.

For Loki and Prometheus evidence, Postgres should store compact findings and
references:

```text
service or system ID
signal type
time window
log or metric query reference
short result summary
related dependency path
confidence and source incident/session IDs when available
```

Do not store raw log lines, raw metric samples, full Prometheus time series, or
large trace payloads in Postgres RAG tables. Those remain in the selected
observability backends.


## Future OpenSearch Role

OpenSearch should be treated as a search database for text-heavy operational
evidence, not as the source of truth for dependencies, sessions, app-owned
memory records, or raw metrics.
It can support:

- full-text search over runbooks, incidents, tickets, and investigation notes
- raw log storage and search if the deployment chooses OpenSearch as the log
  platform
- vector or hybrid keyword/vector retrieval for RAG
- filtering by `systemId`, source type, time range, severity, status,
  environment, owner domain, and tags
- aggregations over indexed operational records
- citeable evidence records for the AI assistant and frontend evidence panels
- optional rebuildable search/vector copies of selected Postgres long-term
  memories, only when unified evidence-and-memory search is needed

Recommended future indexes:

```text
runbook_chunks
incident_chunks
ticket_chunks
alert_summaries
log_events
log_summaries
investigation_summaries
memory_chunks
```

`memory_chunks` is not required for the first OpenSearch implementation while
Postgres plus `pgvector` memory recall works well. Add it later only if the
backend needs one OpenSearch-backed retrieval surface across operational
evidence and selected long-term memories.

Recommended indexed fields:

| Field | Meaning |
| --- | --- |
| `source_type` | Runbook, incident, ticket, alert, log summary, or investigation summary |
| `source_id` | Stable ID from the source system |
| `chunk_id` | Stable chunk identifier for citations |
| `title` | Human-readable title |
| `chunk_text` | Text used for full-text and semantic retrieval |
| `system_ids` | Stable graph `systemId` values connected to the record |
| `environment` | Environment such as dev, uat, or prod |
| `severity` / `status` | Operational classification when available |
| `timestamp` / `time_range` | Time metadata for filtering |
| `tags` | Source-specific labels |
| `embedding` | Vector embedding when semantic retrieval is enabled |
| `source_uri` | Link or reference back to the original source |

OpenSearch records should store references back to original sources. If
OpenSearch stores raw logs, those log records are still observability data, not
Postgres memory. Postgres memory should store compact summaries and evidence
references, not duplicate large raw documents, raw logs, or raw metric samples.
Neo4j remains authoritative for dependency relationships; OpenSearch evidence
can support an answer but should not silently override the graph.


## Future Long-Term Memory Split

Long-term memory should use Postgres as the source of truth and OpenSearch only
as a search projection when richer unified retrieval is needed. The near-term
implementation should keep long-term memory recall in Postgres with `pgvector`
and use OpenSearch first for operational evidence.

Postgres should own:

- stable memory IDs
- user or tenant ownership
- memory type, confidence, and source metadata
- source session, incident, or tool-call references
- compact `embedding_text`, `embedding_provider`, `embedding_model`, and
  `pgvector` embeddings generated by backend services
- status such as active, deleted, expired, or superseded
- audit fields for creation, correction, deletion, and reindexing

OpenSearch `memory_chunks` should own:

- searchable memory text
- tags, system IDs, and memory type filters
- optional embedding vectors
- relevance scoring fields
- `sourceId` pointing back to the Postgres memory ID

The duplication is intentional:

```text
Postgres owns whether a memory is valid and visible.
OpenSearch finds memories relevant to a question.
```

When a memory is created or updated, the backend should write Postgres first,
then generate or refresh the memory embedding through the backend embedding
service. The project should not depend on `pgai` or database-side embedding
generation. If OpenSearch is later used for `memory_chunks`, the backend can
index or update that projection after the authoritative Postgres write. If
OpenSearch indexing fails, the memory still exists in Postgres and can be
reindexed later. A future implementation may track `search_index_status`,
`search_indexed_at`, and `search_index_error` on memory rows or ingestion jobs.
