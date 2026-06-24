# AI Agent Architecture

This document is the detailed AI, tool-use, and memory reference for the
system dependency platform. Use it when changing graph chat, LangGraph workflow
behavior, tool safety, structured evidence, verifier behavior, or memory.

For the current end-to-end request flow, see `structure.md`. For durable repo
rules, see `AGENTS.md`.

## Current AI Graph Chat

The current graph chat is a bounded investigation workflow backed by Gemini,
LangGraph, LangChain `StructuredTool` wrappers, Neo4j graph services, Postgres
session/preference memory, answer verification, and frontend-ready structured
references.

Current implementation:

```text
backend/app/services/graph_chat/chat_service.py
-> backend/app/services/ai_agent/graph_chat_workflow.py
-> backend/app/services/ai_agent/tool_providers.py
-> backend/app/services/ai_agent/user_preference_tool_provider.py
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
image/audio embeddings, or schema/database-per-tenant storage.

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

`UserPreferenceToolProvider` exposes controlled profile-memory tools:

```text
recallUserPreferences
saveUserPreference
```

`saveUserPreference` is a write tool only for user-confirmed preferences tied
to the current `userId`. Graph chat itself remains read-only for Neo4j graph
data.

`SessionMemoryToolProvider` exposes an advisory same-session memory proposal
tool:

```text
proposeSessionMemoryUpdate
```

This tool does not persist by itself. It appends a proposal to the current
agent context. `GraphChatMemoryCoordinator` and `MemoryWriteGuard` validate
proposals before merging them into `session_state`.

## Tool Safety And Audit Shape

Tool-use safety is deterministic and Python-side before execution.

- Reject unknown tools, missing metadata, non-read-only graph tools, malformed
  arguments, blank `systemId` values, and unsupported domains.
- Normalize tool failures into stable statuses such as `invalid_tool_name`,
  `invalid_tool_args`, `missing_required_resolution`, `tool_runtime_error`, and
  `unsupported_domain`.
- Keep `toolTrace` structured with tool name, args summary, status, error type,
  duration, result summary, and selection reason.
- Keep evidence and references structured for frontend display and future
  persistence.
- Keep model-generated database queries out of the execution path.

When SQL audit persistence expands, store agent runs, tool calls, tool errors,
evidence references, verifier outcomes, and memory references in tables linked
to chat sessions and stable system IDs where available.

## Current Memory Implementation

Current memory is partly implemented with Postgres-backed session and user
preference services. It is not yet the full roadmap memory architecture.

Implemented pieces:

```text
backend/app/services/memory/service.py
backend/app/repositories/postgres_session_repository.py
backend/app/repositories/user_preference_repository.py
backend/app/services/graph_chat/memory_coordinator.py
backend/app/services/graph_chat/memory_write_guard.py
backend/app/services/graph_chat/short_term_memory.py
```

Current short-term/session memory includes:

- `agent_sessions` for active chat sessions.
- `session_events` for user messages, assistant messages, tool calls, and state
  updates.
- `session_state` for quick-access state such as current goal, selected systems,
  resolved systems, visited system IDs, filters, task progress, last tool
  results, evidence, and references.
- Frontend replay through `GET /api/ai/chat-sessions/{session_id}/history`.

Current long-term/profile memory includes:

- `user_preferences` keyed by anonymous browser `userId`.
- `recallUserPreferences` for retrieving saved preferences.
- `saveUserPreference` for user-confirmed preference writes.
- `memoryReferences` in graph-chat responses when preferences influence the
  answer.

Memory is advisory context. Neo4j graph data and current tool results remain the
source of truth for dependency questions.

## Memory Precedence

Use this precedence when memory and current evidence interact:

1. Current explicit user instruction.
2. Current graph, observability, and backend tool results.
3. Current session state and recent chat history.
4. Recalled user preferences and other long-term memory.
5. General model knowledge.

Memory must not silently override current graph/tool evidence. If memory
influences an answer, return structured memory references where possible.

## Roadmap Memory Direction

Future memory should make investigations resumable and useful across sessions
without weakening graph safety.

Roadmap items:

- Persist richer completed-investigation summaries.
- Add long-term memory records with type, source metadata, confidence,
  timestamps, and stable system links.
- Add embeddings and semantic retrieval with Postgres plus `pgvector`.
- Add a memory retrieval node to the LangGraph workflow before answer generation
  or deeper investigation.
- Return memory citations for prior sessions, incidents, runbooks, documents,
  or solved tasks when used.

RAG is the retrieval pattern, not the memory source of truth. Raw session events,
tool traces, and durable records should remain auditable.

## Roadmap Agent Architecture

Use one LangGraph workflow with multiple typed backend tools as the default AI
architecture. Treat Neo4j, logs, metrics, incidents, runbooks, and memory as
data sources behind services and tools, not as autonomous agents per database.

Future investigation workflows may add:

- log tools
- metric tools
- Kubernetes event tools
- incident tools
- runbook retrieval tools
- richer memory retrieval tools

Keep the same safety model: route intent, plan evidence gathering, call typed
tools, normalize evidence, verify claims, and return frontend-ready references.
Separate LangGraph workflows should be added only when a capability becomes
genuinely distinct, such as full incident investigation or Kubernetes health
analysis.
