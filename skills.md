# System Dependency Repo Skill

Use this playbook when working in the `system_dependency` repo on FastAPI,
React graph UI, Neo4j graph behavior, CSV imports, graph chat, or AI tooling.

## Trigger

Use this file when the task touches:

- Backend API routes, services, repositories, or tests.
- Frontend graph exploration, Cytoscape behavior, chat UI, import UI, or data
  loading.
- Neo4j `System` nodes, `AFFECTS` relationships, `systemId`, `protocol`, or
  `propagate`.
- LangGraph/LangChain graph-chat workflows, tool execution, tool traces,
  answer verification, or structured references.
- Future observability, Kubernetes, incidents, logs, metrics, runbooks, or
  memory only when the requested change directly needs those details.

## Fast Repo Map

- `backend/app/api`: FastAPI routes.
- `backend/app/services`: orchestration, domain behavior, AI runners, model
  clients, resolvers, tool execution, grouped by domain package where practical.
  Current service packages include `ai_agent`, `ai_model`, `csv_import`, `graph`,
  `graph_chat`, `memory`, and `shared`.
- `backend/tests`: pytest coverage.
- `frontend/src/api`: browser-to-backend API calls.
- `frontend/src/graph`: graph transformation, highlighting, selection, actions.
- `frontend/src/components`: reusable React UI.
- `frontend/src/hooks`: data loading and frontend state hooks.
- `docs/future-architecture.md`: long-term product/platform direction.
- `docs/ai-agent-architecture.md`: AI workflow, tool safety, and memory
  direction.

## Default Architecture Rules

- Keep FastAPI routes thin; put behavior in services.
- Keep Cypher in repositories or query modules.
- Keep frontend API calls in `frontend/src/api`.
- Keep graph transformation/action logic in `frontend/src/graph`.
- Preserve stable `systemId` values in backend responses used by the UI.
- Preserve graph selection, inspection, fit, and highlight behavior.
- Preserve CSV import as preview first, then explicit apply.
- Keep graph chat read-only unless the task explicitly adds a validated write
  flow with authorization, tests, and frontend confirmation.
- Use LangGraph for multi-step AI workflows.
- Use LangChain `StructuredTool` wrappers for approved typed tools.
- Do not use Pydantic AI.
- Do not let model output generate raw database queries for execution.

## Coding Style And Design Preferences

- Prefer simple, readable code over clever, compact, or unnecessarily complex
  code.
- Use object-oriented design where it creates clearer behavior boundaries,
  better extension points, or easier testing.
- Do not force OOP where a small function, plain data structure, or React
  component is clearer.
- Apply core software engineering practices: abstraction, encapsulation,
  separation of concerns, single responsibility, explicit data contracts,
  predictable error handling, and minimal duplication.
- Keep `backend/app/services` organized into domain folders when there are
  multiple related service files. Avoid adding new loose service modules at the
  services root unless the file is genuinely cross-cutting and a package would
  make the code harder to understand.
- Name modules, classes, functions, variables, and tests clearly enough that the
  code explains the domain intent.
- Add file-level comments or docstrings when a file's purpose is not obvious
  from its name and location.
- Add function or method comments when behavior has important domain rules,
  non-obvious control flow, side effects, or integration constraints.
- Keep comments useful and maintainable. Explain intent, constraints, and
  reasoning; avoid restating obvious code line by line.
- Keep naming of the files and functions intuitive

## LangGraph Agent Coding Style

- Prefer readable ReAct-style workflow names for agent graphs when they match
  the behavior: use names such as `agent`, `tools`, `prepare_request`,
  `normalize_evidence`, `finalize`, and `unsupported`.
- Do not copy tutorial code blindly. Adopt course-style naming or graph shape
  only when it improves clarity without weakening this app's contracts.
- Keep LangGraph internal state as an explicit `TypedDict` when nodes need
  workflow fields such as `history`, `plan`, `evidence`, `references`,
  `toolTrace`, `lastToolData`, `status`, or `finalAnswer`.
- Use Pydantic `BaseModel` for API schemas, tool argument schemas, stable
  response objects, and other validation boundaries.
- Use decorators when they make contracts explicit: `@override` for concrete
  implementations of inherited or protocol methods, FastAPI route decorators for
  API endpoints, and LangChain `@tool` only when it preserves stable tool names,
  typed schemas, metadata, guards, traces, and tests.
- Keep custom tool execution nodes when the app needs deterministic guards,
  request-local context, structured trace/evidence output, duration metadata,
  and stable frontend-facing error statuses.
- Do not replace guarded `StructuredTool.from_function` registration with
  tutorial-style `@tool` decorators unless the task proves it improves this
  codebase without weakening safety or frontend contracts.
- Preserve public tool names, API response shapes, safety metadata, and verifier
  inputs unless a task explicitly changes those contracts with tests.

## Common Checks

Run the smallest useful check first, then broaden when shared behavior changed.

- Backend targeted tests: `python -m pytest backend/tests/<test_file>.py`
- Backend suite: `python -m pytest backend/tests`
- Backend syntax: `python -m compileall backend/app backend/tests`
- Frontend build: from `frontend`, run `npm run build`

## Backend Change Checklist

- Route validates request shape and maps expected domain errors to HTTP
  responses.
- Service owns orchestration and semantic validation.
- Repository owns database access and Cypher.
- Response shape includes frontend-ready IDs and references.
- Tests use doubles for repositories, model clients, resolvers, and runners
  where deterministic behavior matters.

## Graph And Neo4j Checklist

- Preserve existing `System` and `AFFECTS` behavior unless the task explicitly
  includes a migration.
- Keep node/system and relationship/edge repository logic in the same file while
  the module remains readable, but group methods with comments by node/system
  operations, relationship/edge operations, traversal queries, and graph
  projection/mapping helpers.
- Split node and edge repositories into separate files only when the combined
  repository becomes hard to scan or new graph domains make the boundary
  useful.
- Test missing properties, `propagate`, protocol naming, and stable `systemId`
  handling.
- Return enough IDs for frontend select, inspect, fit, and highlight actions.
- Prefer additive changes over breaking graph schema changes.

## AI Graph Chat Checklist

- Validate selected tools before execution.
- Reject unknown tools, missing metadata, non-read-only tools, malformed
  arguments, blank `systemId`, and unsupported future domains.
- Normalize failures into stable statuses such as `invalid_tool_name`,
  `invalid_tool_args`, `missing_required_resolution`, `tool_runtime_error`, and
  `unsupported_domain`.
- Keep `toolTrace` and evidence structured: tool name, args summary, status,
  error type, duration, result summary, and selection reason.
- Final answers should be supported by current tool evidence and include
  structured references when available.

## Frontend Checklist

- Keep API fetch logic in `frontend/src/api`.
- Keep graph-specific transforms and actions in `frontend/src/graph`.
- Verify loading, error, empty, selected, inspected, highlighted, and chat-driven
  graph states when touching graph UI behavior.
- Keep controls dense and practical for repeated operational use.

## When To Read More

- Read `docs/future-architecture.md` for observability, Kubernetes, incidents,
  runtime infrastructure, data model direction, or platform roadmap work.
- Read `docs/ai-agent-architecture.md` for graph chat, tool safety, verifier,
  tool trace, LangGraph workflow, or memory work.
- Avoid reading broad docs for narrow mechanical edits unless the task depends
  on that context.
