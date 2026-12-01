# Project Guidance

This project is evolving from a system dependency viewer into an observability
and dependency intelligence platform. Keep day-to-day guidance here concise so
agents do not spend tokens on long background docs unless a task needs them.

## Read First

- Treat the README and current source layout as the near-term source of truth.
- Use the nearest `AGENTS.md` as a folder map when entering `backend/`,
  `frontend/`, `docs/`, `handover/`, `company_code/` or `company-context/`.
  Follow only the branch related to the task.
- For company context, source provenance and transfer selection, start at
  `company-context/README.md`; the source snapshot is in `company-context/company_code/`.
- For a colleague taking over the company deployment, start at
  `handover/README.md`; use `handover/initial-setup.md` for first setup and
  `handover/code-changes.md` for updates and recovery. The live company
  checkout and running services must be checked before acting on these notes.
- For long-term product and platform direction, read
  `docs/index.md` first, then the relevant `docs/architecture/` chapter when the task touches future architecture, observability, Kubernetes, incidents, logs, metrics, traces, or data model evolution.
- For graph-chat, tool-use safety, agent workflow, or memory work, read `docs/ai-agent-architecture.md` first, then the relevant `docs/ai/` chapter.

## Current System

- Frontend: Vite, React, TypeScript, Cytoscape, graph highlighting, graph
  inspection, AI chat, memory review, system creation, and CSV dependency
  import UI.
- Backend: FastAPI under `backend/app`, with API routes, service classes, Neo4j
  repositories, Postgres repositories, Gemini model access,
  LangGraph/LangChain graph chat, long-term memory pipeline services, Telegram
  adapters, and tests under `backend/tests`.
- Evidence search: OpenSearch is the primary uploaded-document retrieval path
  when configured; Postgres remains authoritative and provides fallback search.
- Graph storage: Neo4j using `System` nodes identified by `systemId` and
  directed `AFFECTS` relationships with properties such as `protocol` and
  `propagate`.

## Repo Map

- Backend API routes: `backend/app/api`
- Backend services and orchestration: `backend/app/services`
- Backend tests: `backend/tests`
- Frontend API clients: `frontend/src/api`
- Frontend graph logic: `frontend/src/graph`
- Frontend reusable UI: `frontend/src/components`
- Frontend data hooks: `frontend/src/hooks`
- Documentation router: `docs/index.md`
- Long-term architecture router: `docs/future-architecture.md` and `docs/architecture/`
- AI agent/tooling/memory router: `docs/ai-agent-architecture.md` and `docs/ai/`

## Code Boundaries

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
  identify systems or relationships should include stable IDs for the UI to
  select, inspect, fit, or highlight affected nodes and edges.

## AI And Graph Tooling

- LangGraph is the primary orchestration layer for multi-step AI workflows.
- LangChain is used inside workflows for typed tools, model wrappers, retrieval,
  and integrations.
- The future multi-agent design should use one LangGraph supervisor with bounded
  specialist subgraphs. Keep telemetry ingestion, Kubernetes discovery,
  detection, query construction, and action execution in deterministic backend
  workers and services rather than autonomous agents.
- PydanticAI is not the default orchestration layer. It may be considered for
  narrow structured-output or schema-validation helper nodes only when it
  improves the LangGraph workflow without reducing tool safety, auditability, or
  testability.
- Keep graph chat read-only unless a future task explicitly introduces a
  controlled write API with validation, authorization, tests, and frontend
  confirmation.
- Keep model-generated database queries out of the execution path. AI should
  choose from approved tools; backend code should own query construction and
  execution.
- Current OpenSearch evidence search and future log, metric, incident, ticket,
  runbook, and memory retrieval should follow the same tool contract: the model selects approved
  tools and structured parameters, while backend services build and execute the
  actual query.
- Treat OpenSearch as the current rebuildable search projection for uploaded
  evidence and the future large-scale operational evidence layer. Treat Docling as a backend-owned
  document-conversion option for layout, table, and OCR-sensitive sources;
  retain lightweight native extraction as a tested fallback.
- Keep Postgres authoritative for session state, shared durable long-term
  memory records, review status, pipeline jobs, ownership, lifecycle, and
  audit. OpenSearch may store raw logs if chosen as the log backend and may
  store rebuildable search/vector projections of long-term memories, but it
  should not own memory validity or lifecycle.
- Use backend-owned embedding services with `pgvector` for memory embeddings.
  Do not add `pgai` as a project dependency or database-side embedding path.
- Keep Telegram and future chat-ops channels as thin adapters over backend
  services. Channel code should not own graph traversal, memory rules, or AI
  workflow logic.
- For detailed AI architecture, tool safety, and memory rules, read `docs/ai-agent-architecture.md` and only the relevant `docs/ai/` chapter.

## Engineering Preferences

- Keep changes incremental and compatible with the existing app.
- Prefer simple, readable code over clever, compact, or unnecessarily complex
  code.
- Use object-oriented design for backend, domain, and service code when it
  improves extension or testability.
- Do not force inheritance or complex patterns where a simple function,
  component, or data structure is clearer.
- Apply core software engineering practices: abstraction, encapsulation,
  separation of concerns, single responsibility, explicit data contracts,
  predictable error handling, focused tests, and minimal duplication.
- Keep `backend/app/services` organized into domain folders when there are
  multiple related service files. Avoid adding new loose service modules at the
  services root unless the file is genuinely cross-cutting and a package would
  make the code harder to understand.
- Name modules, classes, functions, variables, and tests clearly enough that the
  code explains the domain intent. Keep file and function names intuitive.
- Add file-level comments or docstrings when a file's purpose is not obvious
  from its name and location.
- Add function or method comments when behavior has important domain rules,
  non-obvious control flow, side effects, or integration constraints.
- Keep comments useful and maintainable. Explain intent, constraints, and
  reasoning; avoid restating obvious code line by line.
- Do not replace working Neo4j, FastAPI, LangGraph, LangChain, Gemini, or React
  code just to match future architecture.
- Keep secrets out of frontend code. Browser code must call backend APIs rather
  than model providers or databases directly.

## Development Loop

For implementation and bug-fix tasks:

1. Read applicable instructions and inspect the relevant code. Identify the
   expected behavior and how to verify it.
2. For bugs, reproduce the failure where practical. For features, define
   observable acceptance criteria.
3. Make a focused change using existing project patterns.
4. Run checks appropriate to the change: focused pytest coverage for backend
   changes, relevant tests and typecheck for frontend changes, and a frontend
   build for integration or bundling changes. Use the subsystem guidance below.
5. If a check fails, diagnose it before editing again. Distinguish a regression
   from an existing or environment failure. After two unsuccessful repairs of
   the same failure, reassess the hypothesis and gather new evidence before
   continuing.
6. Review the final diff for correctness, unrelated edits, missing validation,
   and broken contracts. Fix findings and rerun checks affected by those fixes.
7. Finish when the requested behavior is implemented and relevant checks pass,
   or clearly report what remains incomplete or unverified and why.

## Testing And Verification

- Backend changes: prefer focused pytest coverage under `backend/tests`.
- Graph repository changes: test query result mapping and edge cases around
  missing properties, `propagate`, protocol naming, and stable `systemId`
  handling.
- Graph traversal checks should cover outgoing `AFFECTS` for blast radius,
  incoming relationships for upstream-cause queries, `propagate=false` stopping
  propagation where required, duplicate paths producing unique UI results,
  unknown IDs returning safe responses, and parameterized Cypher.
- AI changes: test routing, tool selection, tool traces, unsupported/write
  blocking behavior, verifier behavior, and frontend-facing response shape.
- Frontend graph changes: verify highlighting, selected/inspected state,
  chat-driven graph actions, loading/error states, and CSV import interactions.
- Useful checks include `python -m pytest backend/tests`, `npm run build` from
  `frontend`, `npm run typecheck` from `frontend`, and targeted tests for the
  changed subsystem.
