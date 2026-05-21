# Project Guidance

This project is evolving from a system dependency viewer into an observability
and dependency intelligence platform. Future code changes should preserve the
current app's useful graph behavior while moving toward the target architecture
described in `docs/future-architecture.md`.

## Architecture Direction

Prefer designs that support these long-term components:

- React frontend for dependency graph exploration, health dashboards, logs,
  metrics, incidents, and AI chat.
- Backend API boundary for graph queries, observability queries, incident data,
  and AI/tool orchestration.
- Durable system identifiers that connect graph nodes to Kubernetes objects,
  logs, metrics, alerts, incidents, documents, and AI explanations.
- Graph data layer for services, systems, dependencies, ownership, exposure, and
  runtime infrastructure relationships.
- Kubernetes discovery workers that can ingest namespaces, deployments, pods,
  services, ingresses, config maps, secret metadata, persistent volumes, events,
  and health state.
- Observability integrations for logs, metrics, events, and eventually traces.
- Detection and incident layer for rule-based health signals, anomaly signals,
  incident creation, affected-service linking, and timeline construction.
- AI layer built around LangGraph workflow orchestration and LangChain
  model/tool/retrieval components, with typed tools and structured outputs for
  graph questions, incident explanation, log summarization, runbook search, and
  root-cause workflows.

## Engineering Preferences

- Keep changes incremental and compatible with the existing app.
- Use object-oriented design as the default for backend, domain, and service
  code. Prefer clear classes, interfaces/contracts, encapsulation, inheritance,
  and polymorphism when they make behavior easier to extend or test.
- Do not force inheritance or complex patterns where a simple function,
  component, or data structure is clearer. Simple, readable code is preferred
  over clever or overly abstract code.
- Follow good software engineering standards: clear naming, small modules,
  single-responsibility units, explicit data contracts, predictable error
  handling, focused tests for risky behavior, and minimal duplication.
- Do not replace working Neo4j, Express, or React code just to match the future
  architecture. Add seams and abstractions only when they reduce current risk or
  clearly prepare a near-term feature.
- Avoid one-off prompt logic for AI features. Prefer constrained tools,
  predefined query operations, schema validation, structured responses, and
  explicit LangGraph state transitions for multi-step workflows.
- Keep model-generated database queries out of the execution path unless they
  are constrained, validated, and explicitly approved by the backend.
- Treat the dependency graph as the center of the product: logs, metrics,
  Kubernetes resources, alerts, incidents, docs, and AI output should link back
  to stable service or system IDs.
- Design API responses so the frontend can highlight affected nodes and edges,
  not only display text answers.
- Prefer additive data models that can later represent runtime objects such as
  `Namespace`, `Deployment`, `Pod`, `Service`, `Ingress`, `ConfigMap`,
  `SecretMetadata`, `MetricSeries`, `LogStream`, `Alert`, and `Incident`.

## Likely Future Stack

- Frontend: React with graph visualization and dashboard views.
- Backend: current Express API can continue; FastAPI or Python services may be
  added later for AI, ML, and Kubernetes integrations.
- Graph storage: Neo4j is currently in use and remains appropriate for graph
  exploration.
- Core relational storage: Postgres may be added for users, projects, incidents,
  config, audit records, and other operational state.
- Logs: Loki, OpenSearch, or ClickHouse integration.
- Metrics: Prometheus or VictoriaMetrics integration.
- Traces: Tempo or Jaeger later.
- AI orchestration: LangGraph as the primary workflow engine for graph Q&A,
  incident investigation, and root-cause workflows; LangChain for chat model
  wrappers, tool definitions, structured output, retrieval, and integrations.
  Simple one-step agents may use LangChain directly, but durable multi-step
  investigations should be modeled as LangGraph workflows.
