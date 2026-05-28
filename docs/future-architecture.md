# Future Architecture

The long-term product direction is a real-time observability and dependency
intelligence platform. The existing dependency graph should become the center of
the system rather than a feature that gets replaced.

## Target Shape

```text
React frontend
  -> Backend API
      -> Graph data layer
      -> Observability query layer
      -> Detection and incident layer
      -> AI orchestration layer

Kubernetes and other runtime systems
  -> Discovery workers
  -> Graph data layer

Logs, metrics, events, traces
  -> Telemetry collectors
  -> Observability stores
  -> Detection and incident layer
```

## Frontend

The frontend should eventually support:

- dependency graph exploration
- service and system health dashboards
- logs and metrics views
- incident timeline views
- affected-dependency highlighting
- AI assistant chat

Graph interactions should remain first-class. When an API or AI response
identifies affected systems, the frontend should be able to highlight the
relevant nodes and edges.

## Backend

The backend should own stable APIs for:

- graph queries
- system and service metadata
- health state
- logs and metrics lookup
- alerts and incidents
- AI chat and tool execution

Near-term changes should continue using the existing FastAPI backend. Additional
workers or services should be introduced only when they provide a clear benefit
for Kubernetes integrations, ML/anomaly detection, or typed AI orchestration.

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

- logs through Fluent Bit, Promtail, or Vector into Loki, OpenSearch, or
  ClickHouse
- metrics through Prometheus or VictoriaMetrics
- traces through OpenTelemetry Collector into Tempo or Jaeger
- Kubernetes events through the Kubernetes API

The app backend should query these systems and normalize results around stable
system or service IDs.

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

Later, anomaly or prediction models can look for:

- unusual log volume
- rising error trends
- abnormal latency
- memory leak patterns
- repeated restarts
- traffic drops

Incident records should link affected services, relevant logs, metrics,
Kubernetes events, dependency paths, and timeline entries.

## AI Layer

The AI layer should sit on top of reliable data pipelines. It should use
controlled tools and structured responses rather than free-form access to
production systems.

Recommended direction:

- Use LangGraph as the primary workflow engine for graph Q&A, incident
  investigation, and root-cause workflows.
- Use LangChain components inside LangGraph for chat model wrappers, tool
  definitions, structured output, retrieval, and integrations.
- Simple one-step graph answers may use LangChain directly, but workflows that
  collect health, check deployments, review logs, query metrics, search past
  incidents, and produce a root-cause hypothesis should be modeled as LangGraph
  stateful workflows.
- Keep all AI tools constrained behind backend services. Do not allow
  model-generated database queries or direct production-system access unless
  constrained, validated, and explicitly approved.

The preferred agent architecture is a single LangGraph workflow with typed
tools, not an orchestrator agent managing one autonomous agent per database. The
current implementation starts this direction with `backend/app/services/ai_agent`:
one generalized investigation workflow, dependency graph tools as the first tool
provider, and empty extension providers for future observability, incident,
runbook, and memory tools. The future investigation flow should look like this:

```text
User request
  -> input guardrails
  -> intent router
  -> LangGraph workflow state
  -> long-term memory retrieval when persistence is added
  -> planner
  -> typed graph/log/metric/incident/runbook tools
  -> evidence normalization
  -> verifier
  -> frontend-ready response with references
  -> persistence of messages, traces, evidence, and memory summaries when SQL is added
```

Neo4j, log stores, metrics stores, Postgres memory, runbooks, and incidents are
data sources behind backend services and typed tools. The workflow should route,
plan, call tools, merge evidence, verify claims, and return structured
references. Separate autonomous agents should only be introduced later as
separate workflows for genuinely distinct domains, not as one agent per storage
system.

The current runtime should keep tool-use checks lightweight: static tool
metadata, deterministic pre-execution validation, stable tool error statuses,
and structured `toolTrace`/evidence entries. These checks do not require extra
model calls, external services, or a database. They should catch unknown tools,
non-read-only tools, malformed arguments, blank system IDs, unsupported future
domains, and runtime failures before they become misleading answers.

When SQL persistence is added, agent observability should persist the same
runtime shape rather than inventing a separate audit model. Useful tables will
likely include `agent_runs`, `tool_calls`, `tool_errors`,
`evidence_references`, and `answer_verifications`, linked to chat threads,
messages, and stable system IDs where available. This makes wrong-tool choices,
retries, partial evidence, verifier revisions, and unsupported-domain decisions
auditable over time.

Useful AI tools may include:

- `get_service_graph(service_id)`
- `get_recent_logs(service_id, minutes)`
- `get_metrics(service_id, metric, window)`
- `get_kubernetes_events(service_id, window)`
- `get_related_incidents(service_id)`
- `search_runbooks(query)`
- `explain_dependency_path(source_id, target_id)`
- `retrieve_relevant_memories(service_id, query)`

AI output should include structured references to systems, nodes, edges, logs,
metrics, incidents, runbooks, and memories so the frontend can show evidence and
highlight the graph.
