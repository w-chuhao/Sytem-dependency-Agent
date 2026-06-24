# Documentation Map

Use this map to decide where each update belongs.

## `README.md`

Use for high-level current state, setup implications, short roadmap notes, and
links to deeper docs. Avoid detailed architecture essays here.

## `AGENTS.md`

Use for durable repo guidance for future agents, code boundaries, AI/tooling
rules that affect future edits, and concise future direction that changes
implementation choices. Keep it short.

## `structure.md`

Use for current request flow, current source layout, current backend/frontend
boundaries, and future flow notes only when they clarify how future features
should fit. Do not turn it into a long roadmap.

## `docs/ai-agent-architecture.md`

Use for LangGraph workflow, tool safety, memory behavior, RAG/tool-use
architecture, verifier behavior, PydanticAI vs LangGraph positioning, and
generated query boundaries.

## `docs/future-architecture.md`

Use for long-term platform roadmap, observability, OpenSearch, Kubernetes,
incidents, logs, metrics, traces, ingestion pipelines, detection and risk
scoring, and frontend evidence panels.

## `docs/chatbot.md`

Use for user-facing graph chat behavior, agent tool contract, future tool
families, and safety boundaries.

## `docs/database.md`

Use for current Neo4j/Postgres responsibilities, future database/search backend
responsibilities, memory storage boundaries, and OpenSearch index roles when
relevant.

## `docs/graph-schema.md`

Use for Neo4j graph model, dependency direction, node/edge fields, and traversal
semantics.
