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

## Tool Use Safety And Audit Direction

The near-term agent should keep tool-use safety deterministic and low-latency.
Use Python-side checks before tool execution rather than extra model calls for
basic validation. Current graph tools should carry static metadata such as
domain, read-only mode, risk level, and whether they require a resolved
`systemId`.

- Validate selected tools before execution. Reject unknown tools, missing
  metadata, non-read-only tools, malformed arguments, blank `systemId` values,
  and unsupported future domains before calling backend services.
- Normalize tool failures into stable statuses such as `invalid_tool_name`,
  `invalid_tool_args`, `missing_required_resolution`, `tool_runtime_error`, and
  `unsupported_domain`.
- Keep `toolTrace` and evidence entries structured enough for the frontend and
  future persistence: tool name, args summary, status, error type, duration,
  result summary, and reason for selection.
- Keep current recovery simple: unresolved or ambiguous systems should ask for
  clarification, invalid tool names should stop safely, invalid arguments may be
  surfaced as tool errors, and runtime failures should return partial evidence
  when available.
- Do not add database persistence only for tool errors yet. When SQL persistence
  is introduced, store agent runs, tool calls, tool errors, evidence references,
  and verifier outcomes as auditable records.
- Use future evaluation and monitoring to track routing quality, wrong-tool
  choices, unsupported-domain handling, retry behavior, verifier outcomes, and
  frontend-facing response shape.

## Agentic Architecture Pattern Selection

Use one LangGraph workflow with multiple typed backend tools as the default AI
architecture. Treat Neo4j, log stores, metric stores, Postgres memory, incident
records, and runbook indexes as data sources behind tools and services, not as
separate autonomous agents per database.

- Use routing to classify graph, log, metric, incident, memory, runbook, and
  unsupported write requests before deeper workflow steps.
- Use planning for multi-step dependency, observability, and root-cause
  investigations where the agent must gather evidence from more than one source.
- Use tool use through typed LangChain `StructuredTool` wrappers backed by
  backend services. Tools should expose approved operations; they should not
  expose raw database query generation to the model.
- Use memory management with LangGraph state and checkpointing for short-term
  memory, and Postgres plus `pgvector` for long-term recall when that layer is
  added.
- Use retrieval-augmented generation for runbooks, docs, prior incidents, and
  durable memory summaries. Retrieval should provide evidence, not silently
  override current graph or observability results.
- Use reflection or verification before final answers to check that claims are
  supported by current tool evidence.
- Use exception handling for missing systems, ambiguous names, unavailable log
  or metric stores, timeouts, and partial evidence.
- Use guardrails and safety checks to keep graph chat read-only unless a future
  validated write flow is explicitly added with authorization, tests, and
  frontend confirmation.
- Use evaluation and monitoring for routing, tool choice, references, verifier
  behavior, unsupported-action blocking, and frontend-facing response shape.

Avoid heavy multi-agent collaboration and inter-agent communication for now. Add
separate LangGraph workflows only when a future capability becomes genuinely
distinct, such as full incident investigation, Kubernetes health analysis, or
long-running remediation planning.

## Agent Memory Architecture

The long-term AI direction is an agent that becomes more useful across steps
and sessions without losing the current graph safety boundaries. Memory should
make the agent less reactive by preserving prior context, historical actions,
solved investigations, user preferences, and domain knowledge, while still
grounding decisions in current tool results.

- Implement short-term memory as explicit LangGraph workflow state. It should
  track current conversation history, current task goal, selected graph context,
  intermediate tool outputs, task progress state, explored systems, pending
  questions, and scratchpad-style reasoning state that is safe to persist.
- Use LangGraph checkpointing for resumable short-term memory. A conversation
  or investigation should be able to resume from a `thread_id` without
  rebuilding state only from the latest user message.
- Store canonical chat and workflow records in SQL, preferably Postgres as the
  project matures. Do not treat a vector database as the source of truth for
  conversations, actions, tool traces, task outcomes, or user preferences.
- Model long-term memory as persistent records with clear types, source
  metadata, confidence, timestamps, and links back to stable system IDs where
  possible. Useful memory types include conversation memory, working memory,
  episodic memory, semantic/domain memory, preference memory, incident memory,
  and solved-task memory.
- Use vector search for semantic recall over long-term memory, not as the only
  memory layer. Postgres with `pgvector` is the preferred first implementation
  before adding a separate vector database.
- Use retrieval-augmented generation as the pattern for injecting long-term
  memory into the agent. RAG is not the memory store itself; it is the retrieval
  step that selects relevant memories, docs, runbooks, incidents, or prior
  conclusions and adds them to the agent context.
- Retrieve long-term memory through explicit workflow nodes or services before
  final reasoning. Retrieval should be filtered by project, user/session scope,
  system IDs, memory type, confidence, and recency where applicable.
- Store durable outcomes, not every token. Prefer saving concise summaries of
  what was investigated, which tools were used, which systems were involved,
  what conclusion was reached, what evidence supported it, and what remains
  unresolved.
- Keep raw messages and tool traces auditable. Summaries and embeddings should
  supplement the original records, not replace them.
- Long-term memory should enrich reasoning, suggest hypotheses, and recall
  prior context, but it must not silently override current graph/tool results.
  Current user instructions and current backend tool outputs take precedence
  over retrieved memory.
- When agent responses use long-term memory, return structured memory
  references so the frontend can show which prior session, incident, runbook,
  document, or solved task influenced the answer.
- Do not let memory introduce uncontrolled write behavior. Graph chat remains
  read-only unless a future task explicitly adds validated write APIs,
  authorization, tests, and frontend confirmation.

Recommended precedence for agent reasoning:

1. Current explicit user instruction.
2. Current graph, observability, and tool results.
3. Current LangGraph short-term state.
4. Retrieved long-term memory.
5. General model knowledge.

Recommended incremental implementation order:

1. Persist chat threads, messages, assistant responses, tool traces, and graph
   references in SQL.
2. Extend LangGraph graph-chat state with current goal, selected systems,
   visited system IDs, tool observations, intermediate conclusions, pending
   questions, and answer references.
3. Add LangGraph checkpointing keyed by `thread_id`.
4. Add memory summaries for completed turns or meaningful investigations.
5. Add long-term memory tables with memory type, content, source thread,
   linked system IDs, confidence, timestamps, and usage metadata.
6. Add embeddings and semantic retrieval using Postgres with `pgvector`.
7. Add a memory retrieval node to the LangGraph workflow before answer
   generation or deeper investigation.
8. Return memory citations/references in frontend-facing responses whenever
   retrieved memory influences the answer.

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
- Agent memory: LangGraph state and checkpointing for short-term memory;
  Postgres for canonical long-term memory records; `pgvector` for semantic
  recall; Neo4j links through stable `systemId` values when memories refer to
  graph entities.
