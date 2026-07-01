# System Dependency App Structure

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
-> Neo4j or Postgres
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
-> LangGraphInvestigationAgentRunner
-> approved LangChain tool
-> GraphService or memory service
-> repository
-> frontend-ready answer, tool trace, state, and references
```

The browser and model do not run database queries directly. The frontend calls
FastAPI, the model chooses from approved tools, and backend services own query
construction and execution.

Future OpenSearch, Postgres/pgvector RAG, log, metric, incident, ticket,
runbook, or long-term-memory retrieval should preserve this same request shape:
frontend requests go through FastAPI, LangGraph chooses approved typed tools,
backend services validate parameters, repositories or clients build the actual
queries, and responses return structured evidence references for the UI.

## Repository Guidance

Always-on project guidance lives in:

```text
AGENTS.md
```

Repo-local Codex workflow guidance lives in:

```text
.codex/skills/workflow
```

Invoke `$workflow` only when a task needs a process guide. Do not update the
workflow skill reference Markdown as part of ordinary product documentation
refreshes unless the workflow itself changes.

## Current Source Layout

Backend:

```text
backend/app/api                  FastAPI routes
backend/app/core                 settings and connection helpers
backend/app/repositories         Neo4j/Postgres data access and Cypher queries
backend/app/services/graph       graph service, resolver, verifier helpers
backend/app/services/graph_chat  chat facade, routing, memory coordination
backend/app/services/ai_agent    LangGraph workflow and LangChain tools
backend/app/services/memory      Postgres session/preference services
backend/app/services/csv_import  CSV preview/apply import pipeline
backend/app/services/ai_model    Gemini client and explanation service
backend/migrations               Postgres schema migrations
backend/tests                    pytest coverage
```

Frontend:

```text
frontend/src/App.jsx             route composition
frontend/src/api                 fetch helpers and backend clients
frontend/src/components          graph, chat, import, and shell UI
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
docs/rag-architecture.md         RAG, OpenSearch evidence, ingestion, and evaluation direction
docs/rag-plan-b-without-opensearch.md
                                  fallback Postgres/pgvector RAG direction when OpenSearch is unavailable
```

## Frontend Routing

Entry file:

```text
frontend/src/App.jsx
```

`App()` creates the page-level hooks:

```js
useGraphWorkspace()
useGraphChat({ onGraphAction: applyChatGraphAction })
useCsvImport({ refreshAll })
```

Routes:

```text
/       -> redirects to /graph
/graph  -> GraphWorkspace
/import -> ImportWorkspace
*       -> redirects to /graph
```

`DashboardShell` renders the persistent navigation and dashboard frame.

## Graph Workspace Flow

Main files:

```text
frontend/src/components/GraphWorkspace.jsx
frontend/src/hooks/useGraphWorkspace.js
frontend/src/hooks/useGraphData.js
frontend/src/api/graphApi.js
```

`useGraphWorkspace()` owns graph UI state such as selected system, query mode,
inspection target, graph fit behavior, and AI explanation requests.

`useGraphData()` loads graph data from:

```http
GET /api/graph/full
GET /api/graph/affected/{system_id}
GET /api/graph/root-causes/{system_id}
GET /api/graph/edges/protocol/{protocol}
GET /api/graph/systems/type/{system_type}
```

The graph UI uses stable node and edge IDs so chat responses and normal graph
queries can select, inspect, fit, and highlight the same elements.

## Graph API Flow

Route file:

```text
backend/app/api/graph_routes.py
```

Service file:

```text
backend/app/services/graph/service.py
```

Repository files:

```text
backend/app/repositories/neo4j_graph_repository.py
backend/app/repositories/graph_queries.py
```

The graph routes validate request shape and delegate to `GraphService`.
`GraphService` validates graph payload semantics and delegates Neo4j work to the
repository. Cypher stays in `graph_queries.py`.

Current graph endpoints:

```http
POST /api/graph/systems
GET  /api/graph/systems
GET  /api/graph/affected/{system_id}
GET  /api/graph/root-causes/{system_id}
GET  /api/graph/downstream/{system_id}
GET  /api/graph/edges/protocol/{protocol}
GET  /api/graph/systems/type/{system_type}
GET  /api/graph/full
```

## CSV Import Flow

Frontend files:

```text
frontend/src/components/ImportWorkspace.jsx
frontend/src/hooks/useCsvImport.js
frontend/src/api/graphApi.js
```

Backend files:

```text
backend/app/api/import_routes.py
backend/app/services/csv_import/service.py
backend/app/services/csv_import/utils.py
```

The import route is:

```http
POST /api/import/csv
```

It accepts JSON:

```json
{ "csvText": "...", "filename": "systems.csv", "apply": false }
```

It also accepts `text/csv` or `text/plain` bodies with `filename` and `apply`
query parameters.

Import behavior:

```text
apply: false -> preview rows and return validation issues
apply: true  -> persist valid node and dependency rows to Neo4j
```

Each CSV row creates or updates the source `System` node. If `target_system_id`
is present, the same row also creates or updates one directed `AFFECTS` edge to
an existing Neo4j node or a node planned as a `source_system_id` elsewhere in
the same CSV batch. The current recommended headers are:

```text
source_system_id,source_display_name,source_system_type,source_tier,source_component_kind,source_owner_domain,target_system_id,protocol,interaction_type,impact,propagate,reason
```

Rows without a target are node-only. Rows with a target are node-plus-edge rows
and require `protocol`, `interaction_type`, `impact`, and `propagate`. The
source is the failure source and the target is the affected component; for a
three-tier stack this usually means `database -> app -> web`.

After a successful apply, the frontend calls `refreshAll()` so the graph reloads
from Neo4j.

## Graph Chat Request Flow

Frontend files:

```text
frontend/src/components/chat/ChatPanel.jsx
frontend/src/hooks/useGraphChat.js
frontend/src/api/aiApi.js
```

`useGraphChat()` stores:

```text
userId      -> localStorage key systemDependencyUserId
sessionId   -> localStorage key systemDependencyGraphChatSessionId
history     -> localStorage key systemDependencyGraphChatHistory
```

When the user submits a question, the frontend sends:

```http
POST /api/ai/query-graph
Content-Type: application/json
```

Example payload:

```json
{
  "userId": "local-user-...",
  "sessionId": "...",
  "question": "What systems are affected by PAYMENTS-SVC?",
  "history": []
}
```

If `sessionId` is empty, the backend creates or resumes a durable session and
returns the actual `sessionId`.

## AI Routes

Route file:

```text
backend/app/api/graph_ai_routes.py
```

Endpoints:

```http
POST /api/ai/explain
POST /api/ai/query-graph
GET  /api/ai/chat-sessions?userId=...&limit=30
GET  /api/ai/chat-sessions/{session_id}/history?userId=...
```

`POST /api/ai/explain` explains the graph context currently shown in the UI.

`POST /api/ai/query-graph` validates the chat request and calls
`GraphChatService.answer_graph_query()`.

The chat-session endpoints use `PostgresSessionService` to list active sessions
and replay visible stored chat history for the requesting anonymous browser
user.

## GraphChatService

Implementation:

```text
backend/app/services/graph_chat/chat_service.py
```

Main responsibilities:

- Normalize question and history.
- Load Postgres-backed memory context when `userId` is present.
- Block destructive graph write requests.
- Route generic, clarification, unsupported, and graph prompts.
- Run the LangGraph investigation workflow for graph prompts.
- Fall back to deterministic direct tools for simple inventory questions.
- Add graph result explanations.
- Verify higher-risk graph answers.
- Persist user messages, assistant messages, tool events, and session state.

## LangGraph Investigation Agent

Implementation:

```text
backend/app/services/ai_agent/graph_chat_workflow.py
```

The compiled LangGraph workflow is:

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

The model must return either a tool call:

```json
{
  "type": "tool_call",
  "tool": "listAffectedSystems",
  "args": { "systemId": "PAYMENTS-SVC" },
  "reason": "Find downstream systems affected if PAYMENTS-SVC is down."
}
```

or a final answer:

```json
{
  "type": "final_answer",
  "status": "ok",
  "message": "...",
  "answer": "...",
  "followUpSuggestions": []
}
```

The loop is capped by `AGENT_MAX_STEPS`.

## Registered AI Tools

Tool provider files:

```text
backend/app/services/ai_agent/tool_providers.py
backend/app/services/ai_agent/user_preference_tool_provider.py
backend/app/services/ai_agent/session_memory_tool_provider.py
```

Dependency graph tools:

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

Future tools should prefer flexible typed query schemas over one-off tools for
every question variant. For example, a future graph query tool may accept
validated filters such as direction, max depth, protocols, tiers, owner domains,
and whether only propagating edges should be followed. Future OpenSearch tools
should similarly accept source types, time ranges, system IDs, severity/status,
tags, and limits, while backend code owns the OpenSearch DSL.

Memory tools:

```text
recallUserPreferences
saveUserPreference
proposeSessionMemoryUpdate
```

`saveUserPreference` writes only user-confirmed profile preferences.
`proposeSessionMemoryUpdate` only proposes same-session memory updates; the
memory coordinator validates proposals before any session state write.

Graph chat remains read-only for Neo4j dependency data.

## Tool Safety

Tool guard file:

```text
backend/app/services/ai_agent/tool_execution_guard.py
```

Before a model-selected tool runs, the guard checks:

```text
tool exists
metadata exists
tool is allowed for its domain/mode
arguments are an object
required systemId-style arguments are present
```

Tool calls are recorded in `toolTrace` with arguments, status, error type,
duration, result summary, and evidence/reference metadata.

## Memory Flow

Memory service files:

```text
backend/app/services/graph_chat/memory_coordinator.py
backend/app/services/graph_chat/short_term_memory.py
backend/app/services/graph_chat/memory_write_guard.py
backend/app/services/memory/service.py
backend/app/repositories/postgres_session_repository.py
backend/app/repositories/user_preference_repository.py
```

Postgres tables:

```text
agent_sessions
session_events
session_state
user_preferences
```

Current memory behavior:

- `prepare()` creates or resumes a chat session, loads state, recent history,
  and user preferences.
- The agent sees current session state and recalled profile preferences.
- `finalize()` appends user/assistant/tool/state events and updates the latest
  session state.
- Session memory is advisory and must not override current graph/tool evidence.

See `docs/database.md` for table-level details.

## System Reference Resolution

Implementation:

```text
backend/app/services/graph/system_reference_resolver.py
```

The resolver maps approximate user text to real Neo4j `systemId` values using:

- repository-backed candidates
- exact and normalized matching
- token-overlap scoring
- optional Gemini reranking over real shortlisted IDs

Possible statuses include:

```text
resolved
ambiguous
not_found
new_node
```

If a reference cannot be resolved safely, the agent asks for clarification
instead of guessing.

## Backend Response Shape

A successful graph-chat response usually includes:

```json
{
  "status": "ok",
  "intent": "graphToolAgent",
  "message": "Answered via read-only investigation agent.",
  "answer": "...",
  "data": [],
  "toolTrace": [],
  "evidence": [],
  "references": [],
  "aiExplanation": "...",
  "verification": { "status": "approved" },
  "followUpSuggestions": [],
  "sessionId": "...",
  "userId": "...",
  "sessionState": {},
  "memoryReferences": [],
  "memoryProposals": []
}
```

Exact fields depend on route, routing outcome, and whether explanation,
verification, memory, or clarification was needed.

## Frontend Chat Result Handling

After `queryGraph()` returns, `useGraphChat()`:

- stores the returned `sessionId`
- updates `chatResult`
- appends user and assistant turns to local compact history
- refreshes the chat-session list
- calls `onGraphAction?.(data)`

`onGraphAction` points to `useGraphWorkspace().applyChatGraphAction()`, which
uses:

```text
frontend/src/graph/chatGraphAction.js
```

The graph action mapper converts successful tools into UI actions:

```text
listAffectedSystems -> impact-analysis
getDownstreamGraph  -> impact-analysis
listRootCauses      -> root-cause-analysis
getSystemById       -> select-system
getSystemsByType    -> systems-by-type
getEdgesByProtocol  -> edges-by-protocol
```

The graph then reloads or highlights matching nodes/edges through normal graph
state hooks.

## Data Stores

Neo4j:

- Source of truth for `System` nodes.
- Source of truth for directed `AFFECTS` relationships.
- Stores node metadata such as `tier`, `componentKind`, and `ownerDomain`.
- Stores edge metadata such as `protocol`, `interactionType`, `impact`,
  `propagate`, and `reason`.
- Owns dependency traversal, protocol filters, type filters, and graph topology.

Postgres:

- Durable chat sessions.
- Session event history.
- Latest quick-access session state.
- User preference memory.

See `docs/graph-schema.md` and `docs/database.md` for schema-level details.
