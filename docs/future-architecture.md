# Future Architecture

This document is a roadmap. It describes the long-term product direction beyond
the current dependency graph app. Current implementation details live in
`structure.md`, and AI/memory details live in `docs/ai-agent-architecture.md`.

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
- Richer long-term memory records in Postgres with optional `pgvector`
  embeddings and RAG over prior investigations, incidents, runbooks, and
  evidence references.
- Incident investigation, runbook retrieval, and observability evidence panels.

Explicit non-goals for this architecture:

- Model-generated text-to-SQL. Natural-language requests must use approved,
  typed backend tools with repository-owned parameterized queries.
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
- AI chat and tool execution
- memory retrieval, memory writes, and audit records

Near-term changes should continue using the existing FastAPI backend.
Additional workers or services should be introduced only when they provide a
clear benefit for Kubernetes integrations, anomaly detection, or typed AI
orchestration.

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

- logs through Fluent Bit, Promtail, or Vector into Loki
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

Loki should be the primary log source. It should answer recent and historical
log questions using service, namespace, pod, container, and time-window labels.
The backend should expose typed log tools such as:

- `get_recent_logs(service_id, minutes)`
- `search_logs(service_id, query, window)`
- `get_error_logs(service_id, window)`

Do not copy raw logs into Postgres memory. Long-term memory should store compact
investigation summaries and evidence references such as the Loki query, time
window, service ID, and short result summary. Loki remains the log store.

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
Loki, Prometheus, Kubernetes API
  -> Detection worker
      -> Extract structured risk signals
      -> Compare against baselines and thresholds
      -> Look up similar failure patterns in pgvector memory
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

Raw Loki logs and raw Prometheus samples should remain in their native stores.
The platform should store compact summaries and references in Postgres memory,
such as:

- the service or system ID
- the signal type
- the time window
- the Loki or Prometheus query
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
  -> typed graph/log/metric/incident/runbook/memory tools
  -> evidence normalization
  -> verifier
  -> frontend-ready response with references
  -> persistence of messages, traces, evidence, and memory summaries
```

Useful future tools may include:

- `get_service_graph(service_id)`
- `get_recent_logs(service_id, minutes)`
- `get_metrics(service_id, metric, window)`
- `get_kubernetes_events(service_id, window)`
- `get_related_incidents(service_id)`
- `search_runbooks(query)`
- `search_long_term_memory(query, service_id, memory_type)`
- `save_investigation_summary(summary, system_ids, evidence_references)`
- `explain_dependency_path(source_id, target_id)`
- `retrieve_relevant_memories(service_id, query)`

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
- evidence references to Loki, Prometheus, Neo4j, Kubernetes events, and future
  trace stores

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

Use `pgvector` for semantic retrieval after exact metadata retrieval works.
The first version should support simple filters by user ID, memory type, system
ID, and time. Embeddings can then improve retrieval for similar past incidents,
related runbooks, and prior investigations.

Vectorize compact long-term summaries and failure patterns, not short-term
session state, raw logs, or raw metric samples. Useful embedded text includes:

- incident and investigation summaries
- failure pattern summaries
- pre-failure signal summaries
- runbook notes
- resolution notes

This allows the agent and detection worker to answer questions such as "have we
seen this before?" or "does this risk pattern look similar to a previous
incident?" while still checking current Loki, Prometheus, Kubernetes, and Neo4j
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

The agent should query Loki, Prometheus, Neo4j, and long-term memory through
typed backend tools, combine the evidence, and persist only compact summaries
and references into Postgres memory.
