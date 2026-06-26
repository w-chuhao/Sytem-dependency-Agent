# Future Architecture

This document is a roadmap. It describes the long-term product direction beyond
the current dependency graph app. Current implementation details live in
`structure.md`, AI/memory details live in `docs/ai-agent-architecture.md`, and
RAG/OpenSearch evidence details live in `docs/rag-architecture.md`.

## Current vs Future

Current implementation:

- React/Vite frontend for graph exploration, graph chat, and CSV dependency
  import.
- Backend graph APIs for system creation and dependency updates.
- FastAPI backend with Neo4j graph repositories and service boundaries.
- LangGraph/LangChain/Gemini graph-chat workflow with approved tools.
- Postgres-backed chat sessions, session events, session state, and user
  preferences.

Roadmap, not yet fully implemented:

- Kubernetes discovery workers.
- Logs, metrics, traces, alerts, and incident stores.
- Chat-ops delivery through external messaging channels, starting with a
  Telegram bot MVP for alerts, suggestions, and user queries, with Microsoft
  Teams as a later enterprise channel.
- Richer long-term memory records in Postgres with optional `pgvector`
  embeddings and RAG over prior investigations, incidents, runbooks, and
  evidence references.
- OpenSearch for large-scale operational document search, hybrid keyword/vector
  retrieval, indexed filtering, aggregations, log-style search, and high-volume
  evidence retrieval over runbooks, incidents, tickets, logs, and investigation
  artifacts.
- Incident investigation, runbook retrieval, and observability evidence panels.

Explicit non-goals for this architecture:

- Model-generated text-to-SQL. Natural-language requests must use approved,
  typed backend tools with repository-owned parameterized queries.
- Model-generated text-to-Cypher, OpenSearch DSL, PromQL, or log-store queries
  in the normal user workflow. Query flexibility should come from validated
  structured tool parameters, not free-form generated query execution.
- Geospatial or location-based vector retrieval.
- Image, audio, or other multimodal embedding pipelines.
- Schema-per-tenant or database-per-tenant storage. If tenant isolation is
  introduced, begin with shared tables, an explicit `tenant_id`, and enforced
  authorization boundaries.

The dependency graph remains the center of the product rather than a feature
that gets replaced.

## Target Shape

```text
React frontend
  -> Backend API
      -> Graph data layer
      -> Observability query layer
      -> Detection and incident layer
      -> AI orchestration layer
      -> Memory and audit layer

Kubernetes and other runtime systems
  -> Discovery workers
  -> Graph data layer

Logs, metrics, events, traces
  -> Telemetry collectors
  -> Observability stores
  -> Detection and incident layer

Postgres and pgvector
  -> Session memory, user preferences, long-term memories, audit records
  -> Semantic retrieval over prior investigations and runbooks

OpenSearch
  -> Runbook, incident, ticket, log, alert, and investigation-document search
  -> Optional raw log store when the deployment chooses OpenSearch for logs
  -> Rebuildable search/vector projections of selected long-term memories
  -> Hybrid keyword/vector retrieval, filtering, and aggregations
```

## Frontend Roadmap

The frontend should eventually support:

- dependency graph exploration
- service and system health dashboards
- logs and metrics views
- incident timeline views
- affected-dependency highlighting
- AI assistant chat
- evidence panels for graph, logs, metrics, incidents, runbooks, and memory

Graph interactions should remain first-class. When an API or AI response
identifies affected systems, the frontend should highlight relevant nodes and
edges using stable IDs.

## Backend Roadmap

The backend should own stable APIs for:

- graph queries
- system and service metadata
- health state
- logs and metrics lookup
- alerts and incidents
- chat-ops channel adapters for Telegram first and Teams later
- AI chat and tool execution
- memory retrieval, memory writes, and audit records
- operational document ingestion and retrieval
- OpenSearch index, pipeline, and mapping management once that backend is added

Near-term changes should continue using the existing FastAPI backend.
Additional workers or services should be introduced only when they provide a
clear benefit for Kubernetes integrations, anomaly detection, or typed AI
orchestration.

## Chat-Ops Channel Roadmap

External messaging channels should be treated as thin delivery and input
adapters over the same backend services used by the web app. The next MVP
channel should be a Telegram bot because it is free to start, has a simple
HTTP-based bot API, and is suitable for personal or small-team alerts,
suggestions, and dependency queries.

Near-term Telegram bot capabilities:

- receive deterministic alerts or risk suggestions from the backend
- accept short user queries such as impacted systems, possible root causes, or
  recent risk signals
- call the same FastAPI/LangGraph graph-chat endpoint or a channel-specific
  backend facade
- return concise text plus stable references to systems, incidents, or evidence
- preserve read-only graph behavior unless a future confirmed action flow is
  explicitly designed

Microsoft Teams is feasible later and should be treated as an enterprise
chat-ops channel. Teams can support conversational bots, notification bots,
command bots, and workflow bots, but it usually adds more setup around app
registration, tenant permissions, installation scopes, and enterprise identity.
The platform should therefore keep channel-specific code behind adapters so
Telegram can be replaced or complemented by Teams without rewriting graph,
alerting, memory, or AI orchestration logic.

Suggested channel boundary:

```text
Telegram or Teams webhook/activity
  -> channel adapter
  -> backend channel service
  -> graph, alert, incident, memory, or LangGraph tools
  -> normalized response
  -> channel formatter
```

Channel adapters should not contain dependency traversal, incident scoring, or
AI prompt logic. They should authenticate the sender, normalize the incoming
message, map the channel user or chat to an internal user/session identity,
call backend services, and format the response for that channel.

## Graph Data Layer

The graph is the product's core map. It should represent both logical and
runtime relationships.

Current logical examples:

- `System A AFFECTS System B`
- protocol-specific dependencies
- propagation behavior
- possible root causes

Future runtime examples:

- `Deployment owns Pod`
- `Service selects Pod`
- `Ingress exposes Service`
- `Pod uses ConfigMap`
- `Pod references SecretMetadata`
- `Incident affects Service`
- `Alert triggeredBy MetricSeries`
- `LogStream belongsTo Pod`

Every runtime object should connect back to a stable service or system ID when
possible.

## Kubernetes Discovery

Kubernetes should be treated as a live data source for real deployed systems.
Discovery workers should eventually ingest:

- namespaces
- deployments
- replica sets
- pods
- services
- ingresses
- config maps
- secret metadata
- persistent volume claims
- jobs and cron jobs
- Kubernetes events
- readiness, liveness, restart, and scheduling status

The discovery layer should update graph relationships and health state. It
should not be implemented as prompt logic inside an AI agent.

## Observability Layer

Use existing observability tools instead of building collectors from scratch.

Likely integrations:

- logs through Fluent Bit, Promtail, Vector, or OpenTelemetry Collector into
  Loki or OpenSearch
- metrics through Prometheus or VictoriaMetrics
- traces through OpenTelemetry Collector into Tempo or Jaeger
- Kubernetes events through the Kubernetes API

The app backend should query these systems and normalize results around stable
system or service IDs.

Prometheus should be the primary metrics source. It should answer time-series
questions such as error rate, request volume, latency, saturation, pod restarts,
CPU usage, memory pressure, and service availability. The backend should expose
typed metric tools such as:

- `get_service_metrics(service_id, metric, window)`
- `get_error_rate(service_id, window)`
- `get_latency(service_id, window)`
- `get_restart_count(service_id, window)`

Logs should have one primary raw log source. Loki and OpenSearch are both
acceptable choices; use Loki when the stack wants a purpose-built log store, or
OpenSearch when log search, document search, and dashboards are intentionally
consolidated there. Avoid duplicating all raw logs into both systems without a
specific retention, cost, or query reason.

The raw log source should answer recent and historical log questions using
service, namespace, pod, container, and time-window labels. The backend should
expose typed log tools such as:

- `get_recent_logs(service_id, minutes)`
- `search_logs(service_id, query, window)`
- `get_error_logs(service_id, window)`

Do not copy raw logs into Postgres memory. Long-term memory should store compact
investigation summaries and evidence references such as the log query, time
window, service ID, backend source, and short result summary. The selected raw
log backend remains the log source of truth.

OpenSearch can complement a separate log store when the product needs
cross-source operational search across runbooks, incidents, tickets, alert
summaries, investigation documents, and selected log-derived summaries. If
OpenSearch is chosen as the raw log store, keep metrics in Prometheus and keep
app memory/session truth in Postgres; do not turn OpenSearch into the owner for
all platform data. Treat OpenSearch as a search database with stable references
back to source systems and original records.

## OpenSearch Evidence Layer

OpenSearch should be introduced when the platform needs large-scale text search,
hybrid keyword/vector retrieval, strong metadata filtering, aggregations, or
log-style search over operational evidence. It is a search database/service, not
just a library and not a text-to-SQL engine.

Recommended responsibilities:

- Store searchable chunks and metadata for runbooks, incident reports, tickets,
  alert summaries, log summaries or selected raw log events, deployment notes,
  and investigation artifacts.
- Store raw logs only when the deployment explicitly chooses OpenSearch as the
  log platform. Otherwise store compact log findings or summaries with
  references back to the log source.
- Store rebuildable search/vector projections of selected long-term memory
  records, keyed back to authoritative Postgres memory IDs.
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

## Ingestion And Enrichment

The platform should eventually use a simple data lifecycle for searchable
operational evidence:

```text
Bronze/raw
  original uploaded/imported source
Silver/extracted
  text, tables, metadata, source references, normalized system IDs
Gold/enriched
  chunks, embeddings, summaries, labels, search records
```

Initial source types can be text-first: runbooks, incident reports, tickets,
deployment notes, and investigation summaries. OCR and figure captioning should
be added only when source documents actually require image or PDF layout
understanding.

Long documents should be split before indexing when they risk exceeding token
or indexing limits. Chunking should be source-specific:

- short chunks for focused question answering and low-noise citations
- longer chunks for preserving context in policy, runbook, or incident
  narrative documents
- overlap to reduce answer spans being split across chunk boundaries

LLM enrichment should run asynchronously and with concurrency limits. If a
future worker needs to caption many diagrams or summarize many sections, use a
bounded semaphore or queue worker settings to limit concurrent model calls,
avoid provider rate-limit spikes, and keep job progress observable.

The same bounded-concurrency rule should apply to investigation-time evidence
gathering. Multiple independent evidence queries can run in parallel, but the
platform should cap concurrency per session, per incident, and per backend so
OpenSearch, Prometheus, log stores, databases, and model providers are not
overloaded during real incidents.

## Detection And Incidents

Detection should start with deterministic rules:

- pod down
- deployment unavailable
- service has no ready endpoints
- restart count increasing
- error rate above threshold
- latency spike
- memory pressure or OOM kills
- image pull failures
- failed mounts

Later, anomaly or prediction models can look for unusual log volume, rising
error trends, abnormal latency, memory leak patterns, repeated restarts, or
traffic drops.

Incident records should link affected services, relevant logs, metrics,
Kubernetes events, dependency paths, memory references, and timeline entries.

Prediction should start as risk scoring, not as a trained model. The first
version should combine deterministic rules, trend detection, anomaly signals,
dependency graph context, and similar past incident memories. A trained
prediction model should be introduced only after the platform has enough labeled
incident history, including start/end times, affected systems, root causes,
pre-failure signals, normal baseline windows, resolutions, and false positives.

Recommended future detection flow:

```text
Selected log backend, Prometheus, Kubernetes API, OpenSearch evidence
  -> Detection worker
      -> Extract structured risk signals
      -> Compare against baselines and thresholds
      -> Look up similar failure patterns in pgvector memory and OpenSearch
      -> Score at-risk systems
      -> Store incident candidates and supporting evidence
```

The system should avoid absolute claims such as "this service will go down."
It should report risk with supporting evidence, for example:

```text
checkout is at elevated risk because payment-api timeout logs are increasing,
payment-api 5xx rate is rising, and checkout depends on payment-api.
```

Useful future records may include:

- `risk_signals` for structured observations such as rising timeout logs,
  latency spikes, restart loops, memory pressure, failed mounts, or dependency
  errors.
- `incident_candidates` for active at-risk systems, risk score, supporting
  signals, similar memories, and status.
- `failure_patterns` as long-term memory records that describe what was
  observed before a confirmed incident.

Raw log records and raw Prometheus samples should remain in their native stores.
If OpenSearch is the chosen log backend, raw logs remain in OpenSearch rather
than being copied into Postgres memory. The platform should store compact
summaries and references in Postgres memory, such as:

- the service or system ID
- the signal type
- the time window
- the log or Prometheus query
- a short result summary
- related dependency path
- confirmed root cause and resolution when known
- confidence and source incident/session IDs

## AI Layer

The AI layer should sit on top of reliable data pipelines. It should use
controlled tools and structured responses rather than free-form access to
production systems.

Recommended direction:

- Use LangGraph as the primary workflow engine for graph Q&A, incident
  investigation, and root-cause workflows.
- Use LangChain components inside LangGraph for chat model wrappers, tool
  definitions, structured output, retrieval, and integrations.
- Keep all AI tools constrained behind backend services.
- Do not allow model-generated database queries or direct production-system
  access unless constrained, validated, and explicitly approved.
- Consider PydanticAI only for narrow helper roles, such as a structured-output
  synthesis node or schema-validation helper, if it makes a specific LangGraph
  node simpler without reducing workflow visibility, guardrails, or auditability.

The preferred architecture is a single LangGraph workflow with typed tools, not
an orchestrator agent managing one autonomous agent per database. Neo4j, log
stores, metrics stores, Postgres memory, runbooks, and incidents are data
sources behind backend services and typed tools.

Future investigation flow:

```text
User request
  -> input guardrails
  -> intent router
  -> LangGraph workflow state
  -> current session/preference memory
  -> long-term memory retrieval
  -> planner
  -> bounded parallel typed graph/log/metric/incident/runbook/memory tools
  -> evidence normalization
  -> verifier
  -> frontend-ready response with references
  -> persistence of messages, traces, evidence, and memory summaries
```

Parallel evidence gathering should be dependency-aware. Resolve the relevant
systems and graph scope first, then run independent lookups such as metrics,
logs, runbooks, prior incidents, and memory concurrently. Return partial results
with explicit source statuses when one backend times out or is degraded.

Useful future tools may include:

- `get_service_graph(service_id)`
- `get_recent_logs(service_id, minutes)`
- `get_metrics(service_id, metric, window)`
- `get_kubernetes_events(service_id, window)`
- `get_related_incidents(service_id)`
- `search_runbooks(query)`
- `search_operational_evidence(query, sources, filters, limit)`
- `search_incidents(query, system_id, time_range, severity, limit)`
- `search_tickets(query, system_id, status, time_range, limit)`
- `aggregate_operational_events(metric, group_by, filters, time_range)`
- `search_long_term_memory(query, service_id, memory_type)`
- `save_investigation_summary(summary, system_ids, evidence_references)`
- `explain_dependency_path(source_id, target_id)`
- `retrieve_relevant_memories(service_id, query)`

Generic typed tools should be preferred over many tiny one-off tools. For
example, a graph impact tool can accept direction, max depth, protocol filters,
tier filters, owner-domain filters, and `propagateOnly` rather than requiring a
new tool for every query wording. OpenSearch tools should accept validated
filters and limits while backend services build the search DSL.

AI output should include structured references to systems, nodes, edges, logs,
metrics, incidents, runbooks, and memories so the frontend can show evidence and
highlight the graph.

## Long-Term Memory Layer

Postgres should remain the durable memory and audit store. Short-term session
state should stay in `session_state`, while cross-session memory should use
separate long-term memory tables instead of overloading chat history or logs.

Long-term memory should store:

- completed investigation summaries
- reusable system facts learned during investigations
- incident learnings and resolution notes
- failure patterns and pre-failure signal summaries
- summarized Loki findings with log-query references
- summarized Prometheus findings with metric-query references
- runbook references
- user-confirmed durable preferences
- evidence references to the selected log backend, Prometheus, Neo4j,
  Kubernetes events, and future trace stores

Recommended storage shape:

```text
long_term_memories
  id
  user_id
  memory_type
  title
  summary
  details JSONB
  system_ids
  source_session_id
  confidence
  created_at
  updated_at
  expires_at
  embedding
```

Use `pgvector` or OpenSearch vector fields for semantic retrieval after exact
metadata retrieval works. The first version should support simple filters by
user ID, memory type, system ID, and time. Embeddings can then improve
retrieval for similar past incidents, related runbooks, and prior
investigations.

When OpenSearch is used for memory retrieval, it should store a derived
`memory_chunks` search projection, not become the memory source of truth:

```text
Postgres long_term_memories
  -> authoritative memory ID, ownership, confidence, lifecycle, audit metadata

OpenSearch memory_chunks
  -> searchable text, tags, system IDs, optional embedding, sourceId -> memory ID
```

This intentional duplication gives memory two capabilities: Postgres governs
whether a memory is active, deleted, expired, superseded, user-confirmed, or
visible to a user/team; OpenSearch finds relevant memories quickly through
keyword, filter, and vector search. The OpenSearch index should be rebuildable
from Postgres, and indexing failures should not destroy the underlying memory.

Vectorize compact long-term summaries and failure patterns, not short-term
session state, raw logs, or raw metric samples. Useful embedded text includes:

- incident and investigation summaries
- failure pattern summaries
- pre-failure signal summaries
- runbook notes
- resolution notes

This allows the agent and detection worker to answer questions such as "have we
seen this before?" or "does this risk pattern look similar to a previous
incident?" while still checking current log, Prometheus, Kubernetes, and Neo4j
evidence before making claims.

Memory precedence should remain:

1. Current explicit user instruction.
2. Current graph, log, metric, Kubernetes, and backend tool results.
3. Current session state and recent chat history.
4. Long-term memory and recalled user preferences.
5. General model knowledge.

Memory must not silently override current evidence. If long-term memory
influences an answer, the response should include memory references and, where
available, links back to the original evidence references.

## RAG Evaluation

RAG quality should be measured before relying on it for incident or dependency
answers. Evaluation should compare retrieval pipelines, chunk sizes, overlap,
embedding providers, and metadata filters using small labeled datasets before
changing defaults.

Minimum useful metrics:

- coverage: what fraction of known answer spans are fully present in at least
  one indexed or retrieved chunk
- precision/noise: how much unrelated text surrounds each answer span in its
  chunk
- retrieval hit rate: whether the expected source appears in the top results
- citation usefulness: whether returned references are specific enough for a
  user to inspect the underlying evidence

Short chunks generally improve precision and citations. Long chunks generally
improve coverage and context. The default should be chosen from measured
project data, not from generic RAG advice.

## Evidence Reference Model

Observability data and memory should connect through references, not direct
database coupling.

Example evidence references:

```json
{
  "type": "loki",
  "serviceId": "payment-api",
  "query": "{service_id=\"payment-api\"} |= \"timeout\"",
  "window": "2026-06-17T10:00:00Z/2026-06-17T10:30:00Z"
}
```

```json
{
  "type": "prometheus",
  "serviceId": "payment-api",
  "query": "rate(http_requests_total{service_id=\"payment-api\",status=~\"5..\"}[5m])",
  "window": "2026-06-17T10:00:00Z/2026-06-17T10:30:00Z"
}
```

The agent should query the selected log backend, Prometheus, Neo4j, and
long-term memory through typed backend tools, combine the evidence, and persist
only compact summaries and references into Postgres memory.

OpenSearch evidence references should use the same style:

```json
{
  "type": "opensearch",
  "index": "incident_chunks",
  "sourceId": "INC-2026-0412",
  "chunkId": "INC-2026-0412#chunk-07",
  "systemIds": ["payment-api"],
  "query": "payment timeout checkout 504",
  "filters": {
    "severity": "high",
    "timeRange": "2026-04-01T00:00:00Z/2026-04-30T23:59:59Z"
  }
}
```
