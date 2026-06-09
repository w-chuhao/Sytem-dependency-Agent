# Project Guidance

This project is evolving from a system dependency viewer into an observability
and dependency intelligence platform. Keep day-to-day guidance here concise so
agents do not spend tokens on long background docs unless a task needs them.

## Read First

- Treat the README and current source layout as the near-term source of truth.
- For long-term product and platform direction, read
  `docs/future-architecture.md` only when the task touches future architecture,
  observability, Kubernetes, incidents, logs, metrics, traces, or data model
  evolution.
- For graph-chat, tool-use safety, agent workflow, or memory work, read
  `docs/ai-agent-architecture.md`.

## Current System

- Frontend: Vite, React, Cytoscape, graph highlighting, graph inspection, AI
  chat, system creation, and CSV dependency import UI.
- Backend: FastAPI under `backend/app`, with API routes, service classes, Neo4j
  repositories, Gemini model access, LangGraph/LangChain graph chat, and tests
  under `backend/tests`.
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
- Long-term architecture: `docs/future-architecture.md`
- AI agent/tooling/memory direction: `docs/ai-agent-architecture.md`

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
- Do not use Pydantic AI or revive old Pydantic-agent implementations.
- Keep graph chat read-only unless a future task explicitly introduces a
  controlled write API with validation, authorization, tests, and frontend
  confirmation.
- Keep model-generated database queries out of the execution path. AI should
  choose from approved tools; backend code should own query construction and
  execution.
- For detailed AI architecture, tool safety, and memory rules, read
  `docs/ai-agent-architecture.md`.

## Engineering Preferences

- Keep changes incremental and compatible with the existing app.
- Use object-oriented design for backend, domain, and service code when it
  improves extension or testability.
- Do not force inheritance or complex patterns where a simple function,
  component, or data structure is clearer.
- Prefer clear naming, small modules, single-responsibility units, explicit data
  contracts, predictable error handling, focused tests, and minimal duplication.
- Do not replace working Neo4j, FastAPI, LangGraph, LangChain, Gemini, or React
  code just to match future architecture.
- Keep secrets out of frontend code. Browser code must call backend APIs rather
  than model providers or databases directly.

## Testing And Verification

- Backend changes: prefer focused pytest coverage under `backend/tests`.
- Graph repository changes: test query result mapping and edge cases around
  missing properties, `propagate`, protocol naming, and stable `systemId`
  handling.
- AI changes: test routing, tool selection, tool traces, unsupported/write
  blocking behavior, verifier behavior, and frontend-facing response shape.
- Frontend graph changes: verify highlighting, selected/inspected state,
  chat-driven graph actions, loading/error states, and CSV import interactions.
- Useful checks include `python -m pytest backend/tests`, `npm run build` from
  `frontend`, and targeted tests for the changed subsystem.
