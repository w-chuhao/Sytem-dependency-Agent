# Company Checkout Guidance

This file can be copied to the root of the company Linux/Coder checkout. In
this parent repository, `company_code/` is a reference snapshot with selected
updates, not a verified copy of the live checkout. Start with `README.md` in
this folder to understand its date and known gaps. The parent repository's
`handover/README.md` explains the product and operator tasks; its
`output/transfers/README.md` indexes later candidate changes. If this file is
in the live company checkout, use that checkout and running services as the
current authority. Read only the relevant docs and source for each task.
Inside this parent repository, follow the smaller guides under `backend/`,
`frontend/`, `scripts/company/` or `docs/` for a focused file map.

## Establish the baseline

- Treat the live checkout, its current `README.md`, source, configuration, and
  running services as the source of truth. Older snapshots, transfer packages,
  and handover notes are references, not proof of what is deployed.
- Before changing behavior, inspect the relevant files and `git status`. Preserve
  unrelated local changes. Compare any incoming transfer file with its live
  counterpart and merge conflicts deliberately.
- For architecture direction, start at `docs/index.md` and the relevant
  `docs/architecture/` chapter. For chat, tools, retrieval, and memory, start at
  `docs/ai-agent-architecture.md` and the relevant `docs/ai/` chapter. Historical
  company handovers, when present, live under `docs/company-context/`.

## Current boundaries

- The React/Vite frontend owns UI and graph interactions. Keep API calls in
  `frontend/src/api`, graph actions in `frontend/src/graph`, reusable UI in
  components, and data loading in hooks where practical.
- The FastAPI backend owns API validation and orchestration. Keep routes thin,
  behavior in focused `backend/app/services` packages, and Neo4j access in
  repositories/query modules. Tests belong under `backend/tests`.
- Neo4j owns the dependency graph: stable `systemId` identifiers and directed
  `AFFECTS` edges. Preserve relationship semantics, `protocol`, `propagate`,
  and IDs used by frontend selection and highlighting.
- Postgres owns sessions, evidence records, long-term memory validity and
  review state, jobs, and audit. OpenSearch holds rebuildable search indexes,
  including `evidence-chunks-v1` and `memory-chunks-v1` where deployed. The
  current index names and embedding dimensions are contracts; verify mappings
  and data before changing either.
- Docling converts supported uploaded documents into extractable content; it
  does not own the records or search index. Keep the tested native extraction
  fallback. Short-term session memory and Neo4j graph queries keep their own
  paths.

## AI and retrieval

- Use the company's provider-neutral `AITextClient` and `AIEmbeddingClient`
  interfaces, OpenAI-compatible client path, and `AI_*` settings. Preserve the
  live model assignments, gateway, certificate trust, and embedding contract.
  Do not introduce Gemini-specific clients, settings, or dependencies into the
  company checkout.
- LangGraph coordinates bounded read-only chat workflows; LangChain supplies
  typed tools and integrations. Models select approved tools and structured
  arguments. Backend code constructs database and search queries. Never execute
  model-generated Cypher, SQL, or OpenSearch DSL.
- Use shared `searchKnowledge` for documented or historical questions so both
  document passages and active long-term memories are searched. Keep graph tools
  for topology and current dependency questions. Keep
  `POST /api/evidence/search` document-only; `POST /api/knowledge/search` returns
  both kinds where deployed.
- Resolve returned scope, status, expiry, and citations against Postgres before
  trusting a search hit. A memory is historical context; cite a supporting
  document passage when available. An AI summary draft is not searchable until
  explicit promotion produces an active memory.
- OpenSearch failures may fall back to Postgres; a successful empty search is
  not a failure. Check retrieval diagnostics and the chat tool trace before
  attributing a missing answer to ingestion, routing, or the model.
- Keep chat read-only. A future write action needs a validated backend API,
  authorization, audit, tests, and user confirmation in the product.

## Changes and operations

- Keep changes incremental and readable. Preserve API contracts, stable IDs,
  CSV preview-before-apply behavior, and frontend graph behavior.
- Never copy `.env` files, credentials, private cases, CA keys/certificates, or
  model weights into source control or transfer artifacts. Keep TLS verification
  enabled and preserve company Nexus/provider settings.
- Preserve named Postgres, Neo4j, upload, and OpenSearch volumes. Do not use
  `compose down -v`, prune volumes, reset the container runtime, or clear tables
  as a routine repair step.
- OpenSearch backfill repairs or rebuilds projections from Postgres; it does not
  re-extract documents, re-chunk text, re-embed data, or repair Postgres schema.
  Use the current backfill runbook and verify index counts and search
  diagnostics. Changes to source extraction, chunking, embedding model, or
  vector dimensions need a separate migration/reprocessing plan.
- For backend or worker source changes, rebuild the shared backend image and
  recreate every service using it, including `backend`, `memory-worker`, and
  `evidence-worker` when present. Check the live Compose file and actual service
  names first. Do not assume a successful local build means the live service was
  recreated.

## Verification

- Run focused `pytest` coverage for changed backend behavior. For AI changes,
  check tool selection, scope and citation handling, fallback diagnostics,
  verifier behavior, and frontend-facing responses.
- For frontend changes, run `npm run typecheck` and `npm run build` in
  `frontend`, plus focused UI checks for affected graph and chat flows.
- For retrieval or deployment changes, verify a direct OpenSearch search, index
  counts, an API response reporting the expected backend, and an end-to-end chat
  tool trace. Record what was tested locally and what remains unverified live.

## Handover navigation

Start at handover/README.md. Use handover/initial-setup.md for installation and handover/future-changes.md for updates and recovery. Follow the nearest AGENTS.md in backend/, frontend/, docs/ and handover/ to read only the relevant branch.
