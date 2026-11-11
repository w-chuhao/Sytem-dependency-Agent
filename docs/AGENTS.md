# Project documentation agent guide

This folder holds design and implementation explanations. Start at `index.md`
and open only the chapter needed for the task. The repository `../README.md` and
current source describe the near-term app; `../handover/README.md` is the
colleague-facing company operations handbook.
Follow the scoped `AGENTS.md` inside a chapter folder for its shortest map.

## Document map

- `app/` explains current frontend, backend, graph, evidence and search flows.
- `ai-agent-architecture.md` routes to `ai/` for graph chat, approved tools,
  retrieval, verification and memory rules.
- `future-architecture.md` routes to `architecture/` for planned observability,
  Kubernetes, incidents and platform evolution. Do not describe plans as
  shipped features.
- `database.md` and `database/` explain Postgres, Neo4j and OpenSearch roles;
  `graph-schema.md` records graph semantics.
- `../company-context/` contains company Coder notes, transfers and legacy context.
  These are evidence and history, not proof of the current live checkout.
- `interview/`, `rag/` and other focused guides serve their named topics.

## Editing rules

- Keep router files short, update the owning chapter and repair links when
  moving a page. Prefer source-backed statements over repeating old notes.
- Distinguish local code, the `../company_code/` snapshot, prepared transfers
  and verified live behavior. Route operator commands to `../handover/`.
- Preserve historical notes as dated evidence; add a current correction in an
  appropriate maintained page when an old note is superseded.
- Do not copy secrets, private evaluation cases or generated transfer files
  into documentation.

Company takeover documentation assumes the operator already has company access.
Start from the shared company repository and explain configuration, storage,
retained data and ordered startup. Keep CA setup conditional on missing/changed
trust; keep personal local development and historical evidence clearly separate.
