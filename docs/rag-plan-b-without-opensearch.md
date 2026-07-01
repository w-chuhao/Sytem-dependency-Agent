# Plan B RAG Architecture Without OpenSearch

This document describes a fallback RAG and incident-investigation architecture
if OpenSearch is not approved, not available, or not worth operating yet. It is
a roadmap design, not a claim that all components exist in the current codebase.

The goal is to preserve the important capabilities:

- searchable long-term memory
- searchable runbooks and incident summaries
- logs and metrics evidence for root-cause analysis
- typed AI tools with backend-owned queries
- citations and evidence references
- a path to add OpenSearch later without rewriting the agent

## Summary Recommendation

Without OpenSearch, keep the product split like this:

```text
Neo4j
  dependency graph truth
  system relationships, impact paths, root-cause paths

Postgres
  chat sessions, session state, audit records
  durable long-term memory
  runbook metadata and incident-summary metadata
  ingestion job records

Postgres + pgvector
  semantic search over memories, runbook chunks, incident summaries,
  investigation summaries, and failure patterns

Postgres full-text search
  keyword search over the same document chunks
  exact operational terms, error codes, system IDs, incident IDs

Loki
  raw logs and recent log search

Prometheus
  raw metrics and time-series signals

LangGraph
  typed investigation workflow and evidence ranking
```

This is a valid architecture for the current project scale. It is simpler than
operating OpenSearch and avoids duplicating memory into another search system.
The tradeoff is that Postgres should not become the long-term raw-log store or
large-scale document search engine.

## Project-Specific Priorities

The useful Postgres and `pgvector` lessons for this project are not a reason to
add every Postgres AI extension or RAG technique immediately. Apply them in this
order:

1. Keep the current Postgres plus `pgvector` long-term memory path reliable.
2. Add `rag_sources`, `rag_chunks`, and `ingestion_jobs` only when the product
   has real runbooks, incident reports, deployment notes, or investigation
   summaries to ingest.
3. Make hybrid retrieval the default for those operational chunks: metadata
   filters first, then full-text search for exact operational terms, then vector
   similarity for semantic matches.
4. Add retrieval evaluation fixtures before using RAG evidence for root-cause
   or incident claims.
5. Add explicit tenant, workspace, or visibility filters before shared
   operational documents are indexed for multiple users or teams.

The following are not near-term requirements:

- `pgai` or database-side embedding generation. Embeddings should remain owned
  by backend services and stored in `pgvector`.
- Free-form text-to-SQL. Natural-language analytical questions should become
  typed backend tools with validated parameters.
- `pgvector-scale` or StreamingDiskANN. Consider these only if large filtered
  vector workloads exceed normal `pgvector` index performance.
- Raw log or raw metric ingestion into Postgres. Store compact findings and
  evidence references instead.

## Design Principles From The Sharing Deck

The IPOS sharing deck's useful lessons still apply when OpenSearch is removed.
Translate the OpenSearch-specific pieces into backend-owned Postgres,
`pgvector`, full-text search, Loki, and Prometheus responsibilities:

- Keep a staged ingestion lifecycle instead of writing raw source data directly
  into the retrieval tables.
- Track ingestion as jobs with explicit stages, counts, source references,
  partial failures, and retryable errors.
- Split extraction from enrichment. First collect text, timestamps, source IDs,
  and candidate `systemId` values; then summarize, chunk, embed, and label.
- Use bounded async processing for repeated LLM and embedding calls. A worker
  may fan out over chunks, figures, log windows, or summaries, but it should use
  semaphores or queue limits.
- Keep embedding provider, model name, and vector dimensions as configuration,
  not hardcoded assumptions.
- Provide both a semantic search tool and an exact source fetch tool. Retrieved
  chunks should be enough for many answers, but the agent must be able to fetch
  the full source or a wider source window when chunk context is insufficient.
- Evaluate chunking and retrieval quality before relying on RAG for incident
  claims.

## What This Replaces

The OpenSearch-based design would normally provide:

- large-scale operational document search
- hybrid keyword/vector retrieval
- high-volume filtering and aggregations
- optional log-style search
- searchable indexes such as `runbook_chunks`, `incident_chunks`, and
  `memory_chunks`

Plan B replaces those responsibilities with:

- `pgvector` for semantic retrieval
- Postgres full-text search for keyword retrieval
- Loki for raw log search
- Prometheus for metrics
- careful ingestion limits and smaller source types

## Store Responsibilities

### Neo4j

Neo4j remains the source of truth for dependency relationships. It should answer
questions such as:

- what systems does this service depend on?
- what systems are affected if this system is down?
- what upstream systems could be root causes?
- what dependency path connects two systems?

The RAG layer should use Neo4j to narrow scope before querying logs, metrics,
memory, runbooks, or incident summaries.

### Postgres

Postgres remains the authoritative application database. It should own:

- chat sessions
- session events
- session state
- user preferences
- durable long-term memories
- investigation summaries
- failure-pattern memories
- runbook and incident-summary source metadata
- ingestion jobs
- audit records

Postgres should store compact, app-owned records and searchable document chunks.
It should not store high-volume raw logs or raw Prometheus samples.

### Postgres + pgvector

`pgvector` becomes the main semantic retrieval layer. It can support:

- similar prior investigations
- similar failure patterns
- long-term memory recall
- runbook chunk retrieval
- incident-summary retrieval
- resolution-note retrieval

Embedding generation should stay in backend code using the configured embedding
model. Do not add database-side embedding extensions such as `pgai`.

### Postgres Full-Text Search

Postgres full-text search should complement vector retrieval. It is useful for
exact terms that embeddings can miss:

- system IDs
- incident IDs
- error codes
- exception names
- Kubernetes object names
- config keys
- command names
- product-specific terms

The retrieval service can combine full-text rank and vector similarity into one
hybrid score.

Vector-only retrieval embeds the user query and compares it with chunk
embeddings. It is useful for fuzzy semantic questions such as "similar timeout
incidents" or "runbooks about cache saturation," but it is weaker for exact
identifiers such as `PAYMENT_API_ERR_1042`, `checkout-api`, incident IDs,
version strings, protocol names, and configuration keys.

Hybrid retrieval combines:

```text
metadata filters
+ full-text or keyword rank
+ vector similarity
+ optional recency/source weighting
+ optional reranking
```

For this dependency platform, hybrid retrieval should be the default for
operational evidence because incident questions usually mix exact identifiers
with fuzzy language. For example, "Has checkout-api had Redis timeout incidents
in prod this month?" needs an exact system filter, environment and time filters,
keyword matches for terms such as `Redis` or `timeout`, and semantic retrieval
for differently worded incident summaries.

### Loki

Loki should be the raw log backend in Plan B. Logs can be collected through
Promtail, Fluent Bit, Vector, or OpenTelemetry Collector depending on the
company stack.

The backend should expose typed tools such as:

```text
get_recent_logs(service_id, window)
search_logs(service_id, query_terms, window)
get_error_logs(service_id, window)
```

The model should not generate raw LogQL for execution. LangGraph should select
typed tools and parameters; backend services should construct the actual Loki
queries.

### Prometheus

Prometheus should be the metrics backend. It should answer:

- error rate
- request rate
- latency
- CPU and memory pressure
- restart count
- pod readiness and availability
- saturation and queue depth where available

The backend should expose typed tools such as:

```text
get_error_rate(service_id, window)
get_latency(service_id, window)
get_restart_count(service_id, window)
get_resource_pressure(service_id, window)
```

The model should not generate raw PromQL for execution. Backend services should
own query construction and limits.

## Postgres Search Schema Direction

Keep the existing `long_term_memories` table as the durable memory source of
truth. Add document/chunk tables only when the project starts ingesting runbooks
or incident reports.

Possible future tables:

```text
rag_sources
  id
  tenant_id or workspace_id
  source_type
  source_uri
  title
  system_ids
  environment
  visibility_scope
  source_metadata JSONB
  status
  deleted_at
  created_at
  updated_at

rag_chunks
  id
  source_id
  tenant_id or workspace_id
  chunk_index
  chunk_text
  token_count
  system_ids
  environment
  visibility_scope
  metadata JSONB
  source_window JSONB
  embedding_provider
  embedding_model
  embedding_dimensions
  embedding vector
  search_tsvector
  status
  created_at
  updated_at

ingestion_jobs
  id
  tenant_id or workspace_id
  source_type
  source_uri
  status
  raw_record_count
  chunk_count
  indexed_count
  error_count
  error_summary
  started_at
  finished_at
```

If a source is deleted, superseded, or reprocessed, the application should
update `rag_sources` first, then delete or mark stale the related `rag_chunks`.
The agent should not retrieve chunks whose source is inactive, deleted, or
outside the user's visibility scope.

Use shared tables with explicit tenant, workspace, or visibility fields rather
than schema-per-tenant or database-per-tenant storage. Repository methods should
always receive the caller's visibility context and apply those filters in SQL;
prompt instructions are not an access-control boundary.

For near-term root-cause learning, continue storing compact reusable outcomes
as `long_term_memories` with `memory_type = failure_pattern`. A future
dedicated `root_cause_cases` table can be added later if the product needs
confirmed-vs-suspected status, structured evaluation, or dashboards.

## Ingestion Without OpenSearch

Use the same Bronze/Silver/Gold lifecycle, but write Gold chunks into Postgres
instead of OpenSearch.

```text
Bronze/raw
  original runbook, incident report, ticket export, investigation note,
  Loki query reference, or Prometheus query reference

Silver/extracted
  text, metadata, source IDs, timestamps, candidate system IDs,
  metric/log signal type, source query, and source time window

Gold/enriched
  chunks, embeddings, full-text vector, summaries, evidence references
  stored in Postgres
```

Recommended ingestion flow:

```text
validate source
-> create ingestion job
-> extract text and metadata
-> resolve or propose systemIds
-> split into chunks
-> generate embeddings in backend
-> write chunks and full-text search vectors to Postgres
-> mark job succeeded, failed, or partially_failed
```

Potential API and worker shape:

```http
POST /api/rag/sources
POST /api/rag/sources/{source_id}/ingest
GET  /api/rag/ingestion-jobs/{job_id}
POST /api/evaluation/rag
GET  /api/evaluation/rag/{job_id}
```

For uploaded files, the backend may return either a normal upload endpoint or a
presigned object-store URL. For Loki and Prometheus evidence, the source can be
a typed query reference instead of an uploaded file. In both cases, the API
should create an ingestion job first and let a worker process the source
asynchronously.

Useful ingestion job stages:

```text
created
validated
raw_source_recorded
extraction_started
extraction_completed
system_resolution_completed
chunking_completed
embedding_completed
indexing_completed
succeeded
partially_failed
failed
cancelled
```

The worker should record counts for raw records, extracted records, chunks,
embedded chunks, indexed chunks, skipped chunks, and failed chunks. Each failed
item should keep enough error detail to retry the item without reprocessing the
whole source.

Useful worker task decomposition:

```text
FetchSourceTask
ExtractTextTask
ExtractOperationalSignalsTask
ResolveSystemIdsTask
ChunkSourceTask
SummarizeOrCaptionTask
EmbedChunksTask
WriteRagRecordsTask
UpdateIngestionJobTask
```

For runbooks or PDFs with diagrams, `SummarizeOrCaptionTask` can crop figures,
collect surrounding text, and ask the model for a structured caption. This is a
later enhancement; observability evidence should start with text and signal
summaries.

For Loki and Prometheus, the Gold record should be compressed operational
knowledge, not the raw firehose:

```text
Loki raw logs
Prometheus raw metrics
-> typed backend query
-> compact finding or signal summary
-> evidence references with query, serviceId, and time window
-> Postgres summary/chunk/memory row
-> backend-generated embedding in pgvector
```

Start with text-first sources:

- runbooks
- incident reports
- deployment notes
- investigation summaries
- manually entered incident updates from chat
- compact Loki findings with log-query references
- compact Prometheus findings with metric-query references

Do not start by ingesting raw logs into Postgres. Logs should stay in Loki, and
the app should store only compact log summaries and evidence references.
Raw Prometheus samples should likewise stay in Prometheus.

## Chunking And Tokenization Without OpenSearch

OpenSearch handled tokenization, chunking, and embedding through index and
search pipelines in the sharing deck. In Plan B, backend services should own
that work before writing to Postgres.

Recommended starting points:

```text
incident, log, and metric summaries: 200-500 tokens
runbook sections: 300-800 tokens
long narrative reports: 1000-3000 token fallback chunks
overlap: 10-20%, tuned through evaluation
```

Short chunks usually improve precision and citation quality because less
unrelated text surrounds the answer. Long chunks usually improve coverage
because answer spans are less likely to be split across chunk boundaries. The
default chunk size should be chosen from project evaluation results rather than
generic defaults.

Postgres full-text search should index `chunk_text` and selected metadata so
exact operational terms remain findable:

```text
system IDs
incident IDs
error codes
exception names
Kubernetes object names
configuration keys
command names
```

`pgvector` should index compact embedding text that includes the chunk summary,
related systems, source type, symptoms, signals, and resolution notes when
known. Avoid embedding raw logs, raw metric samples, or full chat transcripts.

Embedding requests should be isolated behind a backend service:

```text
EmbeddingService.embed(text, purpose, provider, model)
  -> returns vector, provider, model, dimensions, token_count
```

The service should batch where possible, apply concurrency limits, record model
metadata, and make failures retryable. Do not let database triggers or `pgai`
call the embedding provider.

## Query Flow

For a user report such as "system A is down", the Plan B workflow should be:

```text
User message
-> LangGraph workflow
-> resolve "system A" to a stable systemId
-> query Neo4j for upstream dependencies and blast radius
-> query Prometheus for recent metrics in the graph scope
-> query Loki for recent logs in the graph scope
-> query Postgres/pgvector for similar memories and incident/runbook chunks
-> optionally query Postgres full-text search for exact terms
-> fetch a full source or wider source window when chunk context is insufficient
-> rank evidence-backed probable causes
-> return cited hypotheses and source statuses
-> save compact investigation summary or failure_pattern memory when useful
```

Example answer shape:

```text
Likely cause candidates:

1. payment-api timeout increase
   Evidence: 5xx rate increased, timeout logs increased, and the affected
   system depends on payment-api.

2. redis-cache saturation
   Evidence: similar prior failure_pattern memory linked Redis pool exhaustion
   to this symptom pattern.
```

The answer should be framed as evidence ranking, not an unsupported prediction.

## Hybrid Retrieval In Postgres

Plan B can still support hybrid retrieval:

```text
metadata filters
+ full-text search rank
+ vector similarity
+ optional recency/source weighting
+ optional reranking
```

Useful filters:

- `user_id`
- `system_ids`
- `source_type`
- `memory_type`
- `status`
- `environment`
- `severity`
- `created_at` or incident time range

Retrieval should return citeable records:

```json
{
  "type": "postgres_rag_chunk",
  "sourceType": "runbook",
  "sourceId": "RB-001",
  "chunkId": "RB-001#chunk-03",
  "systemIds": ["payment-api"],
  "summary": "Restart payment-api only after Redis pool saturation is cleared.",
  "score": 0.82
}
```

Plan B should keep a single service boundary so the agent does not care whether
the search backend is Postgres today or OpenSearch later:

```text
LangGraph tool: searchOperationalEvidence(...)
  -> RetrievalService
      -> Postgres hybrid search today
      -> OpenSearch evidence search later
```

## Agent Tool Boundary

The AI workflow should keep the same safety rule as the OpenSearch design:

```text
model selects typed tool and structured parameters
backend validates parameters
backend constructs SQL, vector queries, LogQL, PromQL, or Cypher
backend returns normalized evidence
LangGraph verifies and synthesizes the answer
```

Do not let the model directly generate SQL, Cypher, LogQL, PromQL, or future
search DSL for execution in the normal workflow.

Useful Plan B tools:

```text
searchLongTermMemory(query, systemIds, memoryTypes, limit)
searchRagChunks(query, sourceTypes, systemIds, filters, limit)
fetchRagSource(sourceId, chunkId?, contextWindow?)
getRecentLogs(serviceId, window)
searchLogs(serviceId, queryTerms, window)
getMetricSignals(serviceId, metrics, window)
getDependencyScope(systemId, direction, maxDepth)
saveInvestigationSummary(summary, systemIds, evidenceReferences)
```

`searchRagChunks` should return normalized evidence, not raw SQL rows:

```json
{
  "type": "postgres_rag_chunk",
  "sourceType": "incident_summary",
  "sourceId": "INC-2026-0012",
  "chunkId": "INC-2026-0012#chunk-03",
  "systemIds": ["checkout-api", "payment-api"],
  "summary": "Checkout timeouts correlated with payment-api Redis saturation.",
  "score": 0.86,
  "scoreBreakdown": {
    "fullText": 0.71,
    "vector": 0.91,
    "recency": 0.6
  },
  "sourceUri": "incident://INC-2026-0012",
  "sourceWindow": {
    "startOffset": 1200,
    "endOffset": 1800
  }
}
```

`fetchRagSource` should fetch a whole source or source window by stable
identifier. It should enforce visibility filters and return enough metadata for
citations:

```json
{
  "sourceId": "INC-2026-0012",
  "sourceType": "incident_summary",
  "title": "Checkout timeout incident",
  "systemIds": ["checkout-api", "payment-api"],
  "content": "...",
  "sourceUri": "incident://INC-2026-0012"
}
```

Agent configuration should stay explicit and bounded:

```text
history_window default: 10 turns
history_window minimum: 1
history_window maximum: 50
max tool steps: bounded by workflow settings
temperature: low for investigation and summary tasks
token limit: configured per workflow node
```

The history window should slice prior messages by turn number before the model
sees them. Persisted session events remain in Postgres, but only the bounded
window plus relevant retrieved memory should be placed in the model context.

Keep temporary investigation evidence separate from persistent knowledge:

```text
temporary investigation context
  current Loki log windows, current Prometheus metric windows,
  current Neo4j dependency scope, current user question

persistent knowledge
  runbooks, previous incidents, long-term memories, failure patterns,
  resolution notes, investigation summaries
```

The final answer may combine both, but durable memory writes should store only
compact summaries and references after validation.

## Evaluation

Plan B still needs RAG evaluation. The search backend changed, but the quality
questions are the same:

- coverage: does the expected answer appear fully in a retrieved chunk?
- precision/noise: is the chunk focused enough to cite?
- retrieval hit rate: does the expected source appear in top results?
- citation usefulness: can the user inspect the original source?
- source-status quality: are Loki, Prometheus, Neo4j, and Postgres failures
  visible in the final answer?
- root-cause ranking quality: when a confirmed cause is known, does it appear
  in the top ranked hypotheses?

Evaluation should compare:

- chunk size
- chunk overlap
- embedding model
- full-text-only retrieval
- vector-only retrieval
- hybrid full-text plus vector retrieval
- metadata filtering
- full-source fallback

Useful evaluation job shape:

```text
POST /evaluation/rag
-> create evaluation job
-> load questions, expected answer spans, expected source IDs, and system IDs
-> run multiple chunking and retrieval strategies
-> calculate coverage, precision/noise, hit rate, and citation usefulness
-> store results in Postgres
```

Possible evaluation tables:

```text
rag_evaluation_jobs
  id
  dataset_name
  status
  strategies JSONB
  started_at
  finished_at
  error_summary

rag_evaluation_cases
  id
  job_id
  question
  expected_answer
  expected_answer_spans
  expected_source_ids
  expected_system_ids

rag_evaluation_results
  id
  job_id
  case_id
  strategy_name
  retrieved_source_ids
  retrieved_chunk_ids
  coverage
  precision_noise
  retrieval_hit
  citation_usefulness
  root_cause_rank
```

Evaluation strategies should vary chunk size, overlap, embedding model,
full-text-only retrieval, vector-only retrieval, hybrid retrieval, metadata
filters, reranking, and full-source fallback. The default retrieval strategy
should be chosen from these results rather than from generic RAG advice.

Synthetic QA pairs can be generated from documents to bootstrap evaluation, but
important incident and runbook tests should eventually be reviewed by a human so
the expected answer spans and source IDs are trustworthy.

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

If those needs appear, OpenSearch can be added later as a rebuildable search
projection while keeping Postgres as the app-owned source of truth.

## Migration Path To OpenSearch Later

Design the Plan B service boundary so OpenSearch can be added without changing
LangGraph tools or frontend response shapes.

Good boundary:

```text
LangGraph tool: searchOperationalEvidence(...)
  -> RetrievalService
      -> PostgresRagRepository today
      -> OpenSearchEvidenceRepository later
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

When OpenSearch becomes available later:

1. Keep Postgres authoritative for memory, ingestion jobs, and source metadata.
2. Backfill OpenSearch indexes from Postgres `rag_sources`, `rag_chunks`, and
   `long_term_memories`.
3. Switch selected retrieval paths behind the same `RetrievalService`.
4. Keep Loki and Prometheus as log and metric truth unless the deployment
   deliberately chooses OpenSearch for raw logs.
5. Keep `pgvector` as fallback memory retrieval even if OpenSearch projection
   is temporarily unavailable.

## Recommended Implementation Sequence

1. Keep current Postgres plus `pgvector` long-term memory working.
2. Add `failure_pattern` memory writes for useful root-cause learnings.
3. Add a small retrieval evaluation fixture set for memory and future RAG
   questions before using retrieved evidence for incident claims.
4. Add typed Loki and Prometheus backend tools when those systems are available.
5. Add Postgres `rag_sources`, `rag_chunks`, and `ingestion_jobs` only when
   real runbooks or incident reports need ingestion.
6. Implement backend chunking and embedding services.
7. Add hybrid Postgres retrieval: metadata filters, full-text search, and
   vector similarity.
8. Add LangGraph tools for `searchRagChunks` and `fetchRagSource`.
9. Add tenant, workspace, or visibility filters before indexing shared
   operational documents for multiple users or teams.
10. Add OpenSearch later only if scale, search quality, or company requirements
   justify operating it.
