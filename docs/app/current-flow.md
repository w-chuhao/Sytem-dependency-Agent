# Current Flow

This document describes the current request flow and source layout. For future
architecture direction, see `docs/future-architecture.md`. For AI, tool safety,
and memory details, see `docs/ai-agent-architecture.md`.

## High-Level Shape

```text
React page
-> React hook state
-> frontend API helper
-> FastAPI route
-> backend service
-> repository
-> Neo4j, Postgres, or OpenSearch evidence search
-> structured JSON response
-> React graph/chat/import state update
```

For AI graph chat:

```text
React ChatPanel
-> useGraphChat
-> POST /api/ai/query-graph
-> GraphChatService
-> GraphChatMemoryCoordinator
-> LangGraph workflow
-> approved LangChain tool
-> GraphService or memory service
-> repository
-> frontend-ready answer, tool trace, state, and references
```

The browser and model do not run database queries directly. The frontend calls
FastAPI, the model chooses from approved tools, and backend services own query
construction and execution.

Current OpenSearch uploaded-evidence retrieval and future log, metric, incident,
ticket, runbook, or long-term-memory retrieval preserve this request shape:
frontend requests go through FastAPI, LangGraph chooses approved typed tools,
backend services validate parameters, repositories or clients build the actual
queries, and responses return structured evidence references for the UI.


## Repository Guidance

Always-on project guidance lives in:

```text
AGENTS.md
```

Use installed Agent-Skills for task-specific engineering procedures, alongside
the remaining repository-local skills in `.codex/skills/`. Personal coding-style
preferences live in the user's global `~/.codex/AGENTS.md`. Project contracts remain
in this repository's `AGENTS.md` files.


## Current Source Layout

Backend:

```text
backend/app/api                  FastAPI routes
backend/app/core                 settings and connection helpers
backend/app/repositories         Neo4j/Postgres data access and Cypher queries
backend/app/services/graph       graph service, resolver, verifier helpers
backend/app/services/graph_chat  chat facade, routing, memory, and memory worker
backend/app/services/ai_agent    LangGraph workflow and LangChain tools
backend/app/services/memory      compatibility imports for graph-chat memory services
backend/app/services/csv_import  CSV preview/apply import pipeline
backend/app/services/ai_model    AI client boundary and explanation service
backend/app/services/shared      concurrency and shared runtime helpers
backend/app/services/telegram    Telegram bot adapter, client, and polling worker
backend/migrations               Postgres schema migrations
backend/tests                    pytest coverage
```

Frontend:

```text
frontend/src/App.tsx             route composition
frontend/src/api                 fetch helpers and backend clients
frontend/src/components          graph, chat, import, memory review, and shell UI
frontend/src/graph               Cytoscape elements, styles, inspection, actions
frontend/src/hooks               graph data, chat, import, and page state
frontend/src/constants           frontend API and graph option constants
```

Documentation:

```text
docs/ai-agent-architecture.md    detailed AI and memory architecture
docs/chatbot.md                  graph-chat request and tool behavior
docs/database.md                 Neo4j/Postgres responsibilities and table docs
docs/future-architecture.md      long-term platform roadmap
docs/graph-schema.md             Neo4j graph model and query semantics
docs/architecture/opensearch-evidence.md
                                  current evidence search and future operational expansion
docs/rag-plan-b-without-opensearch.md
                                  fallback Postgres/pgvector RAG direction when OpenSearch is unavailable
```


## Data Stores

Neo4j:

- Source of truth for `System` nodes.
- Source of truth for directed `AFFECTS` relationships.
- Stores stable node IDs, globally unique names, and Internal/External types.
- Stores only `propagate` on `AFFECTS` relationships.
- Owns dependency traversal, type filters, and graph topology.

Postgres:

- Durable chat sessions.
- Session event history.
- Latest quick-access session state.
- User preference memory.
- Shared long-term operational memory.
- Memory proposal review state, ingestion jobs, chunks, embeddings, and
  pipeline evaluations.

OpenSearch:

- Rebuildable index of active uploaded-evidence child chunks.
- BM25 keyword and filtered vector candidate search with backend RRF.
- Never owns source lifecycle, access scope, citation text, or durable memory.
- Falls back to Postgres search on request errors.

See `docs/graph-schema.md` and `docs/database.md` for schema-level details.
