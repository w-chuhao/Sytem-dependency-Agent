# Project Guidance

This project is evolving from a system dependency viewer into an observability
and dependency intelligence platform. Future changes should preserve the
current graph exploration behavior while moving toward the target architecture
described in `docs/future-architecture.md`.

## Current System

The current app is a full-stack dependency graph viewer:

- Frontend: Vite, React, Cytoscape, graph highlighting, graph inspection, AI
  chat, system creation, and CSV dependency import UI.
- Backend: FastAPI service under `backend/app`, with API routes, service
  classes, Neo4j repositories, Gemini model access, and tests under
  `backend/tests`.
- Graph storage: Neo4j using `System` nodes identified by `systemId` and
  directed `AFFECTS` relationships with properties such as `protocol` and
  `propagate`.
- AI graph chat: bounded, read-only graph tooling backed by Gemini, LangGraph
  workflow orchestration, LangChain `StructuredTool` wrappers, system reference
  resolution, tool traces, answer verification, and structured frontend data.

Treat the README and current source layout as the near-term source of truth.
Treat `docs/future-architecture.md` as the long-term product direction.

## Architecture Direction

Prefer designs that support these long-term components:

- React frontend for dependency graph exploration, health dashboards, logs,
  metrics, incidents, Kubernetes views, runbooks, and AI chat.
- FastAPI backend API boundary for graph queries, observability queries,
  incident data, import flows, and AI/tool orchestration.
- Durable system identifiers that connect graph nodes to Kubernetes objects,
  logs, metrics, alerts, incidents, documents, runbooks, and AI explanations.
- Graph data layer for services, systems, dependencies, ownership, exposure, and
  runtime infrastructure relationships.
- Kubernetes discovery workers that ingest namespaces, deployments, pods,
  services, ingresses, config maps, secret metadata, persistent volumes, jobs,
  cron jobs, events, and health state.
- Observability integrations for logs, metrics, events, and eventually traces.
- Detection and incident layer for rule-based health signals, anomaly signals,
  incident creation, affected-service linking, and timeline construction.
- AI layer built around LangGraph workflow orchestration and LangChain
  model/tool/retrieval components, with typed tools and structured outputs for
  graph questions, incident explanation, log summarization, runbook search, and
  root-cause workflows.

## Current Code Boundaries

- Keep FastAPI routes thin. Routes should validate request shape, translate
  expected domain errors into HTTP responses, and delegate behavior to services.
- Keep backend orchestration in service classes. Services should validate
  payload semantics, coordinate repositories/model clients/resolvers, and return
  frontend-ready structured data.
- Keep Neo4j access in repository classes and query modules. Do not scatter
  Cypher across routes, frontend code, or AI prompts.
- Keep frontend API calls inside `frontend/src/api`, graph transformation and
  action logic inside `frontend/src/graph`, reusable UI inside components, and
  data loading inside hooks where practical.
- Preserve the existing CSV import flow: preview first, surface row-level
  validation issues, and only write dependency rows during an explicit apply
  action.
- Preserve frontend graph behavior when adding features. API responses that
  identify systems or relationships should include enough stable IDs for the UI
  to select, inspect, fit, or highlight affected nodes and edges.

## AI And Graph Tooling

- LangGraph is the primary orchestration layer for multi-step AI workflows,
  including graph Q&A now and future incident/root-cause investigations.
- LangChain is still useful inside those workflows for typed tools, model
  wrappers, retrieval, and integrations. The current graph agent uses LangChain
  `StructuredTool` objects inside a LangGraph state machine.
- Do not use Pydantic AI or revive old Pydantic-agent implementations. Pydantic
  itself is still acceptable for FastAPI request models, settings, and explicit
  structured schemas where it fits the current codebase.
- Keep graph chat read-only unless a future task explicitly introduces a
  controlled write API with validation, authorization, tests, and frontend
  confirmation.
- Avoid one-off prompt logic for AI features. Prefer constrained tools,
  predefined query operations, schema validation, structured responses, explicit
  LangGraph state transitions, and testable service boundaries.
- Keep model-generated database queries out of the execution path. AI should
  choose from approved tools; backend code should own query construction and
  execution.
- AI output should include structured references to systems, nodes, edges, logs,
  metrics, alerts, incidents, events, and evidence whenever those concepts are
  available, so the frontend can highlight the graph and show supporting data.

## Data Model Direction

- Treat the dependency graph as the center of the product. Logs, metrics,
  Kubernetes resources, alerts, incidents, docs, runbooks, and AI output should
  link back to stable service or system IDs.
- Keep the existing `System` and `AFFECTS` model working unless a task
  explicitly includes a migration. Prefer additive extensions over breaking
  graph schema changes.
- Future runtime and observability models should be able to represent objects
  such as `Namespace`, `Deployment`, `Pod`, `Service`, `Ingress`, `ConfigMap`,
  `SecretMetadata`, `PersistentVolumeClaim`, `MetricSeries`, `LogStream`,
  `Alert`, `Incident`, and timeline events.
- Kubernetes discovery should be a backend worker/data-ingestion capability, not
  prompt logic inside an AI agent.
- Observability integrations should query existing systems such as Loki,
  OpenSearch, ClickHouse, Prometheus, VictoriaMetrics, Tempo, Jaeger, and the
  Kubernetes API rather than building collectors from scratch.

## Engineering Preferences

- Keep changes incremental and compatible with the existing app.
- Use object-oriented design as the default for backend, domain, and service
  code when it improves extension or testability. Prefer clear classes,
  interfaces/contracts, encapsulation, and polymorphism for meaningful behavior
  boundaries.
- Do not force inheritance or complex patterns where a simple function,
  component, or data structure is clearer.
- Follow good software engineering standards: clear naming, small modules,
  single-responsibility units, explicit data contracts, predictable error
  handling, focused tests for risky behavior, and minimal duplication.
- Do not replace working Neo4j, FastAPI, LangGraph, LangChain, Gemini, or React
  code just to match future architecture. Add abstractions only when they reduce
  current risk or clearly prepare a near-term feature.
- Keep secrets out of frontend code. Browser code must call backend APIs rather
  than model providers or databases directly.

## Testing And Verification

- For backend changes, prefer focused pytest coverage under `backend/tests`.
  Use test doubles for repositories, model clients, resolvers, and agent runners
  where that keeps tests deterministic.
- For graph repository changes, test query result mapping and edge cases around
  missing properties, `propagate`, protocol naming, and stable `systemId`
  handling.
- For AI changes, test routing, tool selection, tool traces, unsupported/write
  blocking behavior, verifier behavior, and frontend-facing response shape.
- For frontend graph changes, verify highlighting, selected/inspected state,
  chat-driven graph actions, loading/error states, and CSV import interactions.
- Useful checks include `python -m pytest backend/tests`, `npm run build` from
  `frontend`, and targeted tests for the changed subsystem.

## Future Stack Direction

- Frontend: React with graph visualization, dashboards, logs, metrics,
  incidents, Kubernetes resource views, and AI chat.
- Backend: FastAPI remains the primary API boundary unless a future service
  split has a clear reason.
- Graph storage: Neo4j remains appropriate for graph exploration and dependency
  intelligence.
- Core relational storage: Postgres may be added for users, projects, incidents,
  config, audit records, and other operational state.
- Logs: Loki, OpenSearch, or ClickHouse integration.
- Metrics: Prometheus or VictoriaMetrics integration.
- Traces: Tempo or Jaeger later.
- AI orchestration: LangGraph for durable workflows; LangChain for tools, model
  wrappers, structured output support, retrieval, and integrations inside those
  workflows.
