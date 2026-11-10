# Overview

This document describes the fallback RAG and incident-investigation architecture
when the current OpenSearch evidence service is unavailable, or for future source
families that are not yet indexed there. It is
a roadmap design, not a claim that all components exist in the current codebase.

The goal is to preserve the important capabilities:

- searchable long-term memory
- searchable runbooks and incident summaries
- logs and metrics evidence for root-cause analysis
- typed AI tools with backend-owned queries
- citations and evidence references
- a backend-neutral boundary already used to select OpenSearch or Postgres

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

This remains a valid outage and rollback architecture. It also keeps durable
memory in Postgres instead of duplicating memory into another search system.
The tradeoff is that Postgres should not become the long-term raw-log store or
large-scale document search engine.

In this split, RAG is not the mechanism for monitoring current logs and
metrics. Loki and Prometheus answer current-state questions. RAG and
long-term memory answer historical-knowledge questions such as whether a
current signal combination resembles a previous incident, what fixed it last
time, or which runbook is relevant.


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
