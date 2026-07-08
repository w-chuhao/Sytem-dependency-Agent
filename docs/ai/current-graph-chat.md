# Current Graph Chat

This document is the detailed AI, tool-use, and memory reference for the
system dependency platform. Use it when changing graph chat, LangGraph workflow
behavior, tool safety, structured evidence, verifier behavior, or memory.

For the current end-to-end request flow, see `structure.md`. For future
OpenSearch evidence architecture, see
`docs/architecture/opensearch-evidence.md`. If OpenSearch is unavailable, use
`docs/rag-plan-b-without-opensearch.md` for the Postgres/pgvector, Loki, and
Prometheus fallback design. For durable repo rules, see `AGENTS.md`.

## Current AI Graph Chat

The current graph chat is a bounded investigation workflow backed by Gemini,
LangGraph, LangChain `StructuredTool` wrappers, Neo4j graph services, Postgres
session and shared long-term memory, answer verification, and frontend-ready structured
references.

Current implementation:

```text
backend/app/services/graph_chat/chat_service.py
-> backend/app/services/ai_agent/graph_chat_workflow.py
-> backend/app/services/ai_agent/tool_providers.py
-> backend/app/services/ai_agent/session_memory_tool_provider.py
```

The compiled LangGraph workflow uses these ReAct-style nodes:

```text
prepare_request
-> agent
-> tools
-> agent
-> normalize_evidence
-> finalize
```

Unsafe or unsupported states route to:

```text
unsupported
```

The browser and model do not run database queries directly. The frontend calls
FastAPI, the model chooses from approved tools, and backend services own query
construction and execution.

Text-to-SQL is not part of the agent architecture. The model must not generate
SQL for execution; structured-data questions should be implemented through
approved typed tools backed by repository-owned parameterized queries. The AI
retrieval roadmap is text-focused and does not include geospatial search,
image/audio embeddings, or schema/database-per-tenant storage. The same rule
applies to text-to-Cypher, OpenSearch DSL, PromQL, and log-query generation in
the normal user workflow: the model may choose approved tools and fill
validated parameters, but backend services own query construction.

LangGraph is the primary orchestration layer because graph chat and future
incident-investigation flows need explicit routing, state, tool guards,
evidence normalization, verification, and persistence. PydanticAI may be
evaluated for narrow helper nodes such as structured answer synthesis or schema
validation, but it should not replace LangGraph unless a future implementation
proves it improves safety, observability, and testability.


## Current Tool Providers

`DependencyGraphToolProvider` exposes read-only dependency graph tools backed by
`GraphService` and Neo4j repositories:

```text
resolveSystemReference
getSystemById
listSystems
countSystems
listSystemTypes
listProtocols
getEdgesByProtocol
getSystemsByType
groupSystemsByType
getDownstreamGraph
listAffectedSystems
listRootCauses
getFullGraph
```

These tools use the current tier-aware Neo4j graph schema. `System` nodes may
include `displayName`, `systemType`, `tier`, `componentKind`, `ownerDomain`,
and `ownerDomain`. Directed `AFFECTS` relationships may include `protocol`,
`interactionType`, `impact`, `propagate`, and `reason`; the relationship
direction is failure-impact direction.

`SessionMemoryToolProvider` exposes an advisory same-session memory proposal
tool:

```text
proposeSessionMemoryUpdate
```

This tool does not persist by itself. It appends a proposal to the current
agent context. `GraphChatMemoryCoordinator` and `MemoryWriteGuard` validate
proposals before merging them into `session_state`.
