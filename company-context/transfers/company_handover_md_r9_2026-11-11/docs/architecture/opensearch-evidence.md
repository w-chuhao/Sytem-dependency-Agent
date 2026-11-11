# OpenSearch Evidence Layer


OpenSearch is implemented for uploaded-document evidence search. It performs
BM25 and filtered vector candidate retrieval over active child chunks; backend
code fuses the ranks and rechecks scope, lifecycle, filters, citation text, and
parent context in Postgres. It is a search database/service, not the system of
record and not a text-to-SQL engine.

OpenSearch is also the intended long-term operational evidence layer. The
current slice indexes uploaded evidence only. Incidents, tickets, alerts, logs,
investigation summaries, and optional memory projections remain roadmap work.
The Postgres hybrid path is the supported fallback.

## Current uploaded-evidence flow

```text
confirmed upload
  -> extraction, child chunks, embeddings, parent passages in Postgres
  -> active child projection in evidence-chunks-v1

question
  -> BM25 candidates + filtered Faiss HNSW vector candidates
  -> backend reciprocal-rank fusion
  -> Postgres authorization, lifecycle, filter, text, and citation recheck
  -> cited children plus bounded parent context
```

New completed ingestion jobs project automatically. Existing active chunks use
the idempotent OpenSearch backfill, or a clean reingestion can populate a fresh
index name. `EVIDENCE_SEARCH_BACKEND` changes retrieval selection only; it does
not move authoritative records away from Postgres. OpenSearch request failures
fall back to Postgres search.

## Future operational-data flow

The following is a roadmap expansion beyond the current uploaded-evidence
index. OpenSearch can become the fast, detailed search layer for high-volume
operational data; it is not long-term memory and does not replace Postgres or Neo4j.

```text
Kubernetes and applications
  -> logs, events, alerts, and selected telemetry
  -> OpenSearch indexes for fast search, filtering, and aggregation
  -> backend typed retrieval tools with a graph-scoped system and time window
  -> a user- or automation-proposed investigation finding with citations
  -> Postgres long-term memory after the normal review and lifecycle checks
```

For example, OpenSearch can locate Payment Application timeout events around a
deployment and group them by affected service. The platform may then propose a
compact `failure_pattern` or `investigation_summary` memory that links to the
OpenSearch query, time range, system IDs, and representative evidence. The raw
events remain in OpenSearch; only the durable, reviewed lesson is stored in
Postgres memory.

Automation may create a memory *proposal*, but it must not silently make raw
telemetry into trusted memory. Postgres continues to own approval status,
validity, expiration, ownership, and audit history. A future OpenSearch
`memory_chunks` index is only a rebuildable search projection of those approved
Postgres records.

Recommended responsibilities:

- Store searchable chunks and metadata for runbooks, incident reports, tickets,
  alert summaries, log summaries or selected raw log events, deployment notes,
  and investigation artifacts.
- Store raw logs only when the deployment explicitly chooses OpenSearch as the
  log platform. Otherwise store compact log findings or summaries with
  references back to the log source.
- Store rebuildable search/vector projections of selected long-term memory
  records only if unified evidence-and-memory search becomes useful later; keep
  the existing Postgres/pgvector memory retrieval path first.
- Support hybrid retrieval where lexical search and vector similarity both
  matter.
- Support filters such as `systemId`, source type, time range, severity, owner
  domain, environment, status, tags, and incident ID.
- Support aggregations such as counts by service, severity, source type,
  failure pattern, or time bucket.
- Return citeable evidence records that can be displayed in frontend evidence
  panels and linked to graph nodes or edges.

Recommended boundaries:

- Neo4j remains the source of truth for dependency relationships.
- Postgres remains the source of truth for sessions, audit records, durable
  app memory, and user preferences.
- Prometheus or an equivalent metrics system remains the source of truth for raw
  metric time series.
- Loki or OpenSearch can be the source of truth for raw logs, but choose one
  primary raw log backend unless duplication is deliberate.
- OpenSearch stores searchable evidence and selected denormalized metadata; it
  should not silently override current graph, metric, memory, or incident truth.
  For long-term memory, OpenSearch should be treated as a rebuildable search
  index over Postgres-owned memory records.

Potential indexes:

```text
runbook_chunks
incident_chunks
ticket_chunks
alert_summaries
log_events or log_summaries
investigation_summaries
memory_chunks
```

`memory_chunks` is optional and should be added only after OpenSearch is useful
for operational evidence. The first OpenSearch rollout should prioritize
runbooks, incident reports, investigation notes, alerts, logs, or log summaries
instead of duplicating long-term memory that already works in Postgres with
`pgvector`.

Each indexed record should include stable identifiers and references:

```text
sourceType
sourceId
chunkId
title
chunkText
systemIds
environment
severity/status
timeRange or timestamp
tags
embedding
sourceUri or evidence reference
```

Index and pipeline configuration should be managed as code. A future
OpenSearch manager should load desired mappings and pipelines, read actual
cluster state, detect drift, plan changes, and apply safe create/update actions.
