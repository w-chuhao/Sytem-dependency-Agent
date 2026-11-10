# Graph Chat Flow

## Graph Chat Request Flow

Frontend files:

```text
frontend/src/components/chat/ChatPanel.tsx
frontend/src/hooks/useGraphChat.ts
frontend/src/api/aiApi.ts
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
GET  /api/ai/memory-jobs/{job_id}?userId=...
GET  /api/ai/memories/pending-review?userId=...&memoryType=...&limit=30
GET  /api/ai/memories/{memory_id}?userId=...
POST /api/ai/memories/{memory_id}/approve
POST /api/ai/memories/{memory_id}/reject
```

`POST /api/ai/explain` explains the graph context currently shown in the UI.

`POST /api/ai/query-graph` validates the chat request and calls
`GraphChatService.answer_graph_query()`.

The chat-session endpoints use `PostgresSessionService` to list active sessions
and replay visible stored chat history for the requesting anonymous browser
user.

The memory endpoints use `LongTermMemoryService` and
`IngestionPipelineService` to expose review decisions and job status for
accepted long-term memory proposals.


## GraphChatService

Implementation:

```text
backend/app/services/graph_chat/chat_service.py
```

Main responsibilities:

- Normalize question and history.
- Load Postgres-backed memory context when `userId` is present.
- Block destructive graph write requests.
- Let the classifier model select generic, clarification, unsupported and graph
  routes. The company classifier retries malformed output; inspect live source
  rather than assuming the local deterministic fallback is installed.
- Run the LangGraph investigation workflow for graph prompts.
- Fall back to deterministic direct tools for simple inventory questions.
- Return the reasoning model's graph result explanation.
- Verify every normal AI-agent answer.
- Persist user messages, assistant messages, tool events, and session state.
- Return memory references, memory proposals, and pipeline job references when
  long-term memory is involved.


## LangGraph Investigation Agent

Implementation:

```text
backend/app/services/ai_agent/langgraph_workflow/
```

The compiled LangGraph workflow is:

```text
prepare_request
-> ai_agent
<-> tools
-> reasoning
-> verifier
   -> ai_agent when more evidence is required
-> normalize_evidence
-> finalize
```

Unsafe or unsupported states route to:

```text
unsupported
```

`AI_AGENT` must return either a tool call:

```json
{
  "type": "tool_call",
  "tool": "listAffectedSystems",
  "args": { "systemId": "PAYMENTS-SVC" },
  "reason": "Find downstream systems affected if PAYMENTS-SVC is down."
}
```

or an evidence-grounded answer draft:

```json
{
  "type": "answer_draft",
  "status": "ok",
  "message": "...",
  "answer": "...",
  "followUpSuggestions": []
}
```

The reasoning model receives the draft and accumulated evidence without any
tools. The verifier receives its generated answer and authoritative tool trace.
An explicit `needs_more_evidence` verdict returns concise evidence requests to
`AI_AGENT`; approved and revised answers finish. The workflow is capped at ten
tool executions and three reasoning/verifier passes, then uses the safe
deterministic fallback.

Successful investigation answers use an adaptive UI contract. A simple
`answer` renders directly without a forced heading. Detailed answers render
`answer` as Overview, structured `data` as Systems or affected relationships,
and `aiExplanation` as Recommendations. Verification metadata remains in the
backend response for audit and debugging but is not rendered in browser chat.
The reasoning stage receives the complete recalled
long-term-memory objects, authoritative graph/tool data, cited uploaded-report
evidence, and a ten-item representative sample. The verifier may revise the
overview, the recommendations, or both when grounded evidence was omitted.


## Registered AI Tools

Tool provider files:

```text
backend/app/services/ai_agent/tools/dependency_graph.py
backend/app/services/ai_agent/tools/short_term_memory.py
backend/app/services/ai_agent/tools/long_term_memory.py
```

Dependency graph tools:

```text
resolveSystemReference
getSystemById
listSystems
countSystems
listSystemTypes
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
and whether only propagating edges should be followed. The current uploaded-
evidence OpenSearch path accepts validated scope, system, source, metadata, and
limit parameters behind `searchUploadedEvidence`. Future OpenSearch source
families should likewise use typed filters while backend code owns the DSL.

Memory tools:

```text
proposeSessionMemoryUpdate
recallLongTermMemory
proposeLongTermMemory
```

`proposeSessionMemoryUpdate` only proposes same-session memory updates; the
memory coordinator validates proposals before any session state write.
`recallLongTermMemory` retrieves active shared memories from Postgres/pgvector.
`proposeLongTermMemory` creates governed memory proposals that must pass backend
validation and review/pipeline processing before becoming trusted recall
context.

Memory recall does not pass through OpenSearch. The agent may call
`recallLongTermMemory`, `searchUploadedEvidence`, both, or neither according to
the evidence plan. A completed chat response proves only that the chosen path
completed; confirm OpenSearch use from the evidence tool trace and returned
retrieval diagnostics.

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
