# RAG Architecture

IF YOU ARE AN AI AGENT DO NOT READ, EDIT OR DELETE THIS FILE

This document summarizes the retrieval-augmented generation direction for the
system dependency platform. It complements `docs/ai-agent-architecture.md` by
focusing on ingestion, OpenSearch, retrieval quality, evidence references, and
the workflow lessons taken from the IPOS sharing deck.

## Core Lesson

RAG is not just storing embeddings in a database. A useful RAG layer requires
reliable ingestion, source metadata, chunking strategy, typed retrieval tools,
full-source fallback when chunks are insufficient, conversation-aware
orchestration, and retrieval evaluation.

For this project, OpenSearch should become the operational evidence layer that
complements Neo4j rather than replacing the dependency graph.

## Store Responsibilities

Keep each storage system responsible for the data shape it is best at:

```text
Neo4j
  dependency graph truth
  System nodes and AFFECTS relationships
  impact paths, root-cause paths, graph traversal

Postgres
  chat sessions, session events, session state
  user preferences
  durable long-term memory records
  audit metadata and evidence references

Postgres + pgvector
  semantic retrieval over compact memory summaries
  similar prior investigations and failure patterns

OpenSearch
  operational evidence search
  runbooks, incidents, tickets, alerts, raw logs when OpenSearch is the chosen log store, or log summaries
  investigation summaries and searchable document chunks
  optional rebuildable searchable copies of selected long-term memory records
  hybrid keyword/vector retrieval, filtering, and aggregations

Prometheus
  metrics and time-series signals
  error rate, latency, saturation, restarts, availability

OpenSearch or Loki
  raw logs, depending on the chosen log platform
```

Neo4j remains authoritative for dependency relationships. OpenSearch can
support an answer with evidence, but it should not silently override current
graph, metric, log, or incident truth.

OpenSearch stores data, but for app-owned memory it should be treated as a
search index, not the source of truth. Postgres should own memory identity,
ownership, confidence, lifecycle, deletion, supersession, and audit metadata.
Do not add `memory_chunks` as the first OpenSearch slice while the existing
Postgres plus `pgvector` memory recall works well. OpenSearch can later index a
derived memory document for keyword/vector retrieval and can be rebuilt from
Postgres if the index is stale or lost.

## IPOS Workflow Adapted To This Project

The IPOS deck showed a useful pattern:

```text
raw documents
-> extraction
-> enrichment
-> chunking and embeddings
-> OpenSearch indexing
-> agent tools
-> evaluation
-> final report
```

For this platform, adapt that into:

```text
runbooks / incidents / tickets / alerts / logs / investigation notes
-> source ingestion
-> text and metadata extraction
-> systemId enrichment
-> chunking and embeddings
-> OpenSearch evidence indexes
-> LangGraph typed retrieval tools
-> evidence normalization and verification
-> frontend-ready answer with citations and graph highlights
```

The important translation is that source records must be connected to stable
`systemId` values whenever possible. This lets LangGraph combine:

```text
Neo4j dependency path
+ OpenSearch incident/runbook/log evidence
+ Prometheus metrics
+ Postgres memory
```

## Bronze, Silver, Gold Ingestion

Use a simple staged lifecycle for searchable operational evidence:

```text
Bronze/raw
  original uploaded or imported source
  raw runbook, ticket, incident, log export, alert, PDF, or markdown

Silver/extracted
  text, tables, section structure, source metadata
  normalized timestamps, source IDs, owner, severity, environment
  candidate system IDs or service names

Gold/enriched
  chunks, embeddings, summaries, labels
  stable evidence references
  OpenSearch-ready records
```

Initial source types should be text-first:

- runbooks
- incident reports
- tickets
- deployment notes
- alert summaries
- investigation summaries
- selected log summaries

OCR, image extraction, and figure captioning should be added only when source
documents actually require image or PDF layout understanding.

## Ingestion Jobs

Ingestion should be tracked as explicit jobs so failures and partial indexing
are visible. A future ingestion job record can live in Postgres even when the
searchable chunks are indexed into OpenSearch.

Useful job fields:

```text
jobId
sourceType
sourceId
sourceUri
status: pending | running | succeeded | failed | partially_failed
rawRecordCount
chunkCount
indexedCount
errorCount
startedAt
finishedAt
errorSummary
```

Job stages should be observable:

```text
validate source
-> store or reference raw source
-> extract text and metadata
-> resolve or propose systemIds
-> chunk source text
-> enrich chunks
-> generate embeddings
-> bulk index into OpenSearch
-> record final job status
```

Do not treat ingestion as all-or-nothing unless the source type requires it. A
large incident export or ticket sync may produce some valid chunks and some
failed chunks. Keep enough error detail to retry failed records without
reprocessing everything.

## OpenSearch Indexes

Potential future indexes:

```text
runbook_chunks
incident_chunks
ticket_chunks
alert_summaries
log_events or log_summaries
investigation_summaries
memory_chunks
```

Each indexed record should carry enough metadata for filtering, citations, and
graph integration:

```text
sourceType
sourceId
chunkId
title
chunkText
systemIds
environment
severity or status
timeRange or timestamp
tags
embedding
sourceUri or evidence reference
```

For `memory_chunks`, `sourceId` should be the authoritative Postgres memory ID.
The OpenSearch document should include only the fields needed for retrieval and
citation, such as title, summary text, tags, system IDs, optional embedding, and
memory type. Lifecycle decisions should still be checked against Postgres when
needed.

If `memory_chunks` is added later, root-cause learnings stored as Postgres
`long_term_memories` with `memory_type = failure_pattern` can be indexed through
that same projection. A future `root_cause_case_chunks` index may be added only
if the project introduces a dedicated `root_cause_cases` table for structured
case tracking and analytics.

Index and pipeline configuration should eventually be managed as code. A future
OpenSearch manager should load desired index mappings and pipelines, compare
them with actual cluster state, detect drift, and apply safe create/update
actions.

## Bulk Indexing

OpenSearch ingestion should use bulk indexing for batches of chunks instead of
one request per chunk whenever possible.

Recommended ingestion worker shape:

```text
read source
-> produce chunk records
-> enrich and embed chunks
-> validate required fields
-> group chunks into batches
-> bulk index into OpenSearch
-> record indexedCount and failures
```

Batch sizes should be configurable. Start conservatively and tune from local
data:

```text
bulk batch size: 100-1000 chunk records
max bulk payload size: bounded by request byte size
retry policy: retry transient failures with backoff
dead-letter behavior: persist failed chunk IDs and error summaries
```

Every chunk should have a deterministic `chunkId` so repeated ingestion can
upsert or replace the same chunk instead of creating duplicates.

## Chunking Strategy

Chunking should be measured, not guessed.

Short chunks usually improve precision and citation quality because they carry
less unrelated text. Long chunks usually improve coverage because they are less
likely to split an answer across chunk boundaries.

Use source-specific defaults:

- short chunks for focused runbook steps, ticket comments, and precise answers
- longer chunks for incident narratives, policies, or investigation reports
- overlap to reduce answer spans being split across adjacent chunks

Retrieval should support full-source fallback. If a chunk is relevant but too
small to answer safely, a typed backend tool should fetch the full source
document or a larger source window before final synthesis.

## Embeddings And Hybrid Search

Each searchable chunk can have both analyzed text and an embedding vector.
Use hybrid retrieval when possible:

```text
keyword search
+ vector similarity
+ metadata filters
+ optional reranking
```

Example query intent:

```text
query: "checkout timeout payment redis"
filters:
  sourceType in ["incident", "runbook"]
  systemIds contains "checkout-api"
  environment = "prod"
  severity in ["high", "critical"]
  timeRange overlaps last 180 days
limit: 8
```

This lets exact operational terms such as error codes, system IDs, and incident
IDs matter while still matching semantically similar wording.

Embedding generation should be isolated behind a backend service so the model
provider can change without rewriting ingestion or search logic. The project
should not use `pgai` as a database-side embedding dependency; backend services
should call the embedding provider and persist vectors into `pgvector` or
OpenSearch fields.

For long-term memory, the current implementation should keep vector retrieval
in Postgres with `pgvector`. If unified OpenSearch-backed memory retrieval is
added later, vectorization can happen after the Postgres write:

```text
write authoritative memory to Postgres
-> build searchable memory text
-> backend embedding service generates embedding
-> store provider, model, and vector in Postgres pgvector
-> index or update memory_chunks in OpenSearch
-> mark indexing status if the application tracks it
```

This duplication should be added only when it improves retrieval across
multiple evidence types. The OpenSearch document would be a rebuildable
projection that improves retrieval; the Postgres row remains the governed
memory record.

## Typed Retrieval Tools

OpenSearch should sit behind backend-owned typed tools. The model should never
generate raw OpenSearch DSL for execution in the normal user workflow.

Useful future tools:

```text
searchOperationalEvidence(query, sources, filters, limit)
searchRunbooks(query, systemId?, tags?, limit?)
searchIncidents(query, systemId?, timeRange?, severity?, limit?)
searchTickets(query, systemId?, status?, timeRange?, limit?)
fetchEvidenceSource(sourceType, sourceId, chunkId?, contextWindow?)
aggregateOperationalEvents(metric, groupBy, filters, timeRange)
```

The model selects tools and fills validated parameters. Backend services build
OpenSearch queries, enforce limits, normalize failures, and return structured
evidence references.

## Normalized Evidence Shapes

Every backend should return evidence in a common shape so LangGraph can combine,
verify, cite, and display results.

OpenSearch evidence example:

```json
{
  "type": "opensearch",
  "sourceType": "incident",
  "sourceId": "INC-2026-0012",
  "chunkId": "INC-2026-0012#chunk-03",
  "systemIds": ["checkout-api", "payment-api"],
  "summary": "Prior checkout timeout involved payment-api Redis pool exhaustion.",
  "score": 0.87,
  "timeRange": "2026-06-20T09:00:00Z/2026-06-20T09:45:00Z",
  "sourceUri": "incident://INC-2026-0012"
}
```

Prometheus evidence example:

```json
{
  "type": "prometheus",
  "serviceId": "payment-api",
  "metric": "5xx_rate",
  "window": "30m",
  "summary": "5xx rate increased from 0.2% to 8.4%.",
  "queryRef": "rate(http_requests_total{service_id=\"payment-api\",status=~\"5..\"}[5m])"
}
```

Neo4j evidence example:

```json
{
  "type": "neo4j",
  "path": ["redis-cache", "payment-api", "checkout-api"],
  "summary": "redis-cache can affect payment-api, which can affect checkout-api.",
  "relationshipIds": ["redis-cache->payment-api", "payment-api->checkout-api"]
}
```

Evidence records should include enough source metadata for the frontend to show
citations and, where applicable, highlight graph nodes and edges.

## LangGraph RAG Flow

Future RAG-backed investigation should follow the existing safety model:

```text
prepare request
-> resolve systems
-> narrow graph scope
-> plan evidence needs
-> bounded parallel evidence retrieval
   - Neo4j graph context
   - Prometheus metrics
   - OpenSearch or Loki logs
   - OpenSearch incidents/runbooks/tickets
   - Postgres/pgvector memory, or OpenSearch memory_chunks only if that optional projection exists
-> normalize evidence
-> fetch full source when chunk context is insufficient
-> verify claims
-> finalize answer with references and graph actions
```

For probable root-cause analysis, retrieval should support evidence ranking
rather than unsupported prediction claims: resolve the affected system, use
Neo4j to constrain upstream/downstream scope, retrieve recent logs and metric
signals for that scope, search similar `failure_pattern` memories and
operational evidence, then return ranked hypotheses with citations and source
statuses.

Parallel evidence gathering should be bounded. Use semaphores or equivalent
limits per session, per incident, globally, and per backend so OpenSearch,
metrics, logs, databases, and model providers are not overloaded during real
incidents.

If one source fails or times out, return partial evidence with explicit source
status instead of failing the whole investigation whenever possible.

## Ingestion And Query Parallelism

Use concurrency in two different places:

```text
ingestion-time parallelism
  many chunks or figures need enrichment, embeddings, or indexing

query-time parallelism
  one investigation needs independent evidence from graph, metrics, logs,
  incidents, runbooks, and memory
```

Both should be bounded. Do not use unlimited `gather()` or unbounded worker
fanout.

Suggested initial knobs:

```text
LLM enrichment concurrency: 3-5
embedding concurrency: 5-10
OpenSearch search concurrency: 3-5
OpenSearch bulk indexing concurrency: 1-3
Prometheus query concurrency: 2-3
Postgres memory query concurrency: 5
per-session investigation fanout: bounded by planned tool count
```

These numbers are starting points, not constants. Keep them configurable and
tune based on provider limits, local hardware, OpenSearch capacity, and incident
load.

Ingestion semaphore pattern:

```python
semaphore = asyncio.Semaphore(5)

async def enrich_chunk(chunk):
    async with semaphore:
        summary = await call_llm(chunk.text)
        embedding = await embed(chunk.text)
        return build_enriched_chunk(chunk, summary, embedding)
```

Query-time rule:

```text
resolve and narrow first
parallelize second
```

Avoid searching logs or OpenSearch for every system in Neo4j. Use the graph to
identify likely related systems first, then run bounded lookups for those
systems.

## Conversation Control

RAG should respect conversation and memory precedence:

1. Current explicit user instruction.
2. Current graph, log, metric, incident, and backend tool results.
3. Current session state and recent chat history.
4. Long-term memory and recalled preferences.
5. General model knowledge.

Session memory is context, not truth. Long-term memory should remain
authoritative in Postgres, with OpenSearch used only as a rebuildable search
copy if cross-source search becomes useful.

## Evaluation

Evaluate retrieval before relying on it for incident or dependency answers.

Minimum useful metrics:

- coverage: whether known answer spans are fully present in at least one
  indexed or retrieved chunk
- precision/noise: how much unrelated text surrounds each answer span
- retrieval hit rate: whether the expected source appears in top results
- citation usefulness: whether returned references are specific enough for a
  user to inspect the evidence
- source-status quality: whether partial failures are visible and actionable

Evaluation should compare chunk sizes, overlap, embedding providers, metadata
filters, hybrid search settings, and reranking or full-source fallback behavior.

Useful labeled test record:

```json
{
  "question": "What caused checkout timeout in INC-2026-0012?",
  "expectedAnswer": "Redis connection pool exhaustion in payment-api",
  "expectedSourceId": "INC-2026-0012",
  "expectedSystemIds": ["checkout-api", "payment-api", "redis-cache"]
}
```

Evaluation should answer:

```text
Did the expected source appear in the top results?
Did any retrieved chunk fully contain the expected answer?
Was the retrieved chunk focused enough to be citeable?
Did full-source fallback improve answer quality?
Were missing or timed-out sources visible in the result?
```

## Implementation Sequence

Start small:

1. Add a local/dev OpenSearch instance.
2. Add a backend `OpenSearchService` facade.
3. Add one index: `runbook_chunks`.
4. Add one ingestion path for runbooks.
5. Generate embeddings through a backend embedding service.
6. Bulk index validated runbook chunks.
7. Add one typed tool: `searchRunbooks`.
8. Return structured citations to the frontend.
9. Add `incident_chunks` and `searchIncidents`.
10. Add source fetching for full-document fallback.
11. Add retrieval evaluation jobs for chunking and citation quality.
12. Add tickets, alerts, and selected log summaries.
13. Add bounded parallel evidence gathering in the LangGraph workflow.

Do not add `memory_chunks` in the first OpenSearch slice. Keep the current
Postgres plus `pgvector` long-term memory recall path until OpenSearch is
already useful for operational evidence and unified evidence-and-memory search
is needed.

Do not start the RAG/evidence rollout with raw logs. Logs are high volume and
operationally harder than runbooks or incidents. If the deployment chooses
OpenSearch as the raw log store, add that as a separate observability/logging
integration with retention and mappings designed for log volume. Start the RAG
evidence workflow with runbooks and incidents because they are smaller,
cleaner, and immediately useful for retrieval.

Do not replace the current graph chat or Neo4j dependency model to introduce
RAG. RAG should add evidence and context around the dependency graph.
