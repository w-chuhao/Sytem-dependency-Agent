# Backend agent guide

This folder is the local FastAPI backend for the system dependency platform.
It serves the React UI, reads and writes the dependency graph through Neo4j,
stores sessions, uploaded evidence and reviewed memory in Postgres, and uses
OpenSearch as a rebuildable search index. AI investigation uses approved tools
through LangGraph; document conversion and embedding are backend concerns.

## Start here

- Follow `app/AGENTS.md` to the route, service or repository that owns the
  change. Tests and migrations are routed below.
- Read the repository `../README.md` and root `../AGENTS.md` for current behavior and
  shared rules. `../structure.md` and `../docs/app/current-flow.md` map the
  request flow. Read only the chapter relevant to the change.
- `app/api/` holds thin FastAPI routes; `app/services/` holds domain behavior;
  `app/repositories/` holds persistence; `app/core/` holds shared settings.
  `app/evaluation_test/` contains evaluation tooling. `tests/` holds tests.
- `migrations/README.md` explains schema and explicit data operations. Consult
  `../handover/initial-setup.md` or `../handover/future-changes.md` before
  suggesting an operator command.
- For graph chat and tool safety, start at `../docs/ai-agent-architecture.md`.
  For evidence and memory search, see `../docs/app/opensearch-trial.md` and
  `../docs/database.md`.

## Working rules

- Keep routes thin, service logic in focused domain packages, and Cypher in
  repositories/query modules. Preserve stable `systemId` and edge IDs used by
  the UI. Keep graph chat read-only and database queries backend-owned.
- Postgres owns durable records; OpenSearch indexes can be rebuilt. A search
  repair does not replace a Postgres migration or document reprocessing.
- This local backend is not automatically the deployable company source. For
  company changes, compare `../company_code/`, the transfer index and the live
  checkout before copying files or changing provider settings.
- Run focused `pytest` tests for changed behavior. For AI and graph changes,
  check tool traces, scope, citations, error handling and response IDs.
