# AI Chatbot Flow

This app has two AI-assisted backend paths:

- `POST /api/ai/explain` explains the graph result currently shown in the UI.
- `POST /api/ai/query-graph` powers the Graph Chat panel through the read-only
  LangGraph investigation workflow.

For full end-to-end flow details, see `structure.md`. For AI and memory
architecture direction, see `docs/ai-agent-architecture.md`.

## Current Request Shape

The frontend sends graph chat requests to:

```http
POST /api/ai/query-graph
```

Current payload:

```json
{
  "userId": "local-user-...",
  "sessionId": "...",
  "question": "What systems are affected by PAYMENTS-SVC?",
  "history": []
}
```

`userId` and `sessionId` enable Postgres-backed chat sessions and preference
memory. If `sessionId` is omitted, the backend creates or resumes a session for
the anonymous browser user and returns the actual `sessionId`.

The frontend can also call:

```http
GET /api/ai/chat-sessions?userId=...&limit=30
GET /api/ai/chat-sessions/{session_id}/history?userId=...
```

These endpoints list active chat sessions and replay visible stored chat
history.

## Runtime Flow

The current graph-chat path is:

1. The frontend sends `{ userId, sessionId, question, history }`.
2. `GraphChatService.answer_graph_query()` loads session state, recent history,
   and saved user preferences when `userId` is present.
3. Destructive graph write requests are blocked before tool execution.
4. The configured classifier model owns confident normal routing decisions.
   Deterministic intent patterns recover low-confidence or failed classifications,
   while backend safety and memory rules remain authoritative.
5. Graph prompts enter `LangGraphInvestigationAgentRunner`.
6. `AI_AGENT` chooses registered tools until it can produce an evidence-grounded draft.
7. Backend guards validate each tool call before execution.
8. Tool results are summarized into `toolTrace`, evidence, and references.
9. `AI_MODEL_NAME` writes the final answer without receiving tools.
10. `AI_VERIFIER_MODEL` verifies every normal agent answer and can request
    another bounded evidence-gathering cycle.
11. The memory coordinator persists user/assistant messages, tool events, and
    updated session state.

If the workflow cannot complete safely, the backend returns a concise safe
fallback rather than exposing raw errors or allowing arbitrary database access.

## Investigation Agent

The investigation agent lives in:

```text
backend/app/services/ai_agent/langgraph_workflow/
```

It uses these LangGraph nodes:

```text
prepare_request
ai_agent
tools
reasoning
verifier
normalize_evidence
finalize
unsupported
```

`AI_AGENT` must return JSON in one of two shapes:

```json
{
  "type": "tool_call",
  "tool": "resolveSystemReference",
  "args": { "rawSystemId": "payments" },
  "reason": "Resolve the approximate system name before traversal."
}
```

or:

```json
{
  "type": "answer_draft",
  "status": "ok",
  "message": "...",
  "answer": "...",
  "followUpSuggestions": ["..."],
  "intent": "graphToolAgent"
}
```

The AI agent never executes database work directly. It can only request
registered tools. The reasoning model cannot request tools. The verifier can
approve, revise, or return structured evidence requests to the AI agent. The
workflow permits at most ten tool executions and three reasoning/verifier
passes before safe deterministic fallback.

The current OpenSearch-backed uploaded-evidence tool and future log, metric,
incident, ticket, runbook, and memory tools follow the same contract. The model may select a tool and provide
validated structured arguments, but backend services must build the actual
Cypher, SQL, OpenSearch DSL, PromQL, or log-store query.

## Current Tools

Uploaded-evidence tools keep their existing public contract while the backend
uses OpenSearch for candidate retrieval and Postgres for authorization,
lifecycle, citation text, parent context, and fallback. The model never emits
or executes OpenSearch DSL directly.

OpenSearch is used only when the workflow calls `searchUploadedEvidence` (or a
client calls the evidence-search API directly). A successful graph-chat request
may instead use Neo4j tools, `recallLongTermMemory`, or both without performing
document search. Questions that require both prior-memory context and uploaded
reports may call both tools; neither path implicitly replaces the other.

Dependency graph tools:

| Tool | Purpose |
| --- | --- |
| `resolveSystemReference` | Resolve an approximate system name to a stored `systemId` |
| `getSystemById` | Read one stored system and its node metadata |
| `listSystems` | List all system IDs |
| `countSystems` | Count stored systems |
| `listSystemTypes` | List distinct system types |
| `getSystemsByType` | List systems matching one type |
| `groupSystemsByType` | Group explicit or previous-result systems by `systemType` |
| `getDownstreamGraph` | Get the direct downstream graph for one system, including node and edge metadata |
| `listAffectedSystems` | List impacted downstream systems |
| `listRootCauses` | List upstream root-cause candidates |
| `getFullGraph` | Read the full graph topology |

Session-memory tool:

| Tool | Purpose |
| --- | --- |
| `proposeSessionMemoryUpdate` | Propose a compact same-session memory update for validation by the backend coordinator |

Graph data writes remain outside graph chat. `proposeSessionMemoryUpdate` does
not persist by itself; the backend validates proposals before updating
`session_state`. Durable operational learnings use shared long-term memory
tools instead of user preference memory.

Neo4j graph tools expose the simplified schema. `System` nodes contain
`systemId`, `name`, `normalizedName`, and `systemType`. `AFFECTS` relationships
contain only `propagate`. `AFFECTS` direction is
failure-impact direction: if the source node is down, degraded, or changed, the
target node may be affected.

## Entity Resolution

Approximate names are grounded against real graph nodes before system-specific
reads run. `SystemReferenceResolver.resolve()`:

1. Gets repository-backed candidates from Neo4j.
2. Applies local exact, normalized, and token-overlap scoring.
3. Optionally asks the configured AI model to rerank only real shortlisted system IDs.
4. Returns `resolved`, `ambiguous`, `not_found`, or `new_node`.

If a system cannot be resolved safely, the agent asks for clarification instead
of guessing.

## Memory Behavior

When `userId` is present, graph chat uses Postgres-backed memory:

- active chat sessions
- recent visible history
- session state
- tool events
- user preferences
- validated same-session memory proposals

Responses may include:

```json
{
  "sessionId": "...",
  "userId": "...",
  "sessionState": {},
  "memoryReferences": []
}
```

Short-term/session memory is request and session context. User preferences are
durable profile memory. Neither replaces current graph/tool evidence.

Current session state can include selected systems, resolved references,
visited systems, temporary filters, task progress, session answer preferences,
pending clarification, recent context, last tool results, last result sets,
references, and evidence.

## Safety Boundaries

- Graph chat is read-only for Neo4j dependency data.
- Only the configured `AI_AGENT` role can request backend-registered tools.
- Database reads go through `GraphService` and repository/query modules.
- CSV import and manual graph creation remain separate explicit write flows.
- Model-generated Cypher, SQL, log queries, or metric queries are not executed.
- Model-generated OpenSearch DSL should also not be executed in the normal user
  workflow. Search flexibility should come from typed filters, source lists,
  time ranges, and limits.

## Future Direction

Graph chat should evolve toward a broader observability investigation workflow
while preserving the same architecture: route intent, plan evidence gathering,
call typed backend tools, verify claims, and return structured references.

Future capabilities may include log, metric, incident, runbook, Kubernetes, and
richer memory retrieval tools, plus external chat-ops channels for alerts,
suggestions, and user queries. Those should be implemented behind backend
services and typed tools, not as direct model access to production systems.

Useful future tool families:

| Tool family | Example purpose |
| --- | --- |
| Generic graph query | Impact/root-cause traversal with direction, depth, node name/type, and propagation filters |
| OpenSearch evidence search | Hybrid keyword/vector retrieval across runbooks, incidents, tickets, alerts, and investigation summaries |
| Full source fetch | Retrieve the full source document or larger context after a search hit |
| Log search | Search recent or historical logs through the chosen log backend |
| Metric lookup | Fetch error rate, latency, saturation, restart count, and availability signals |
| Incident search | Find similar incidents, timelines, root causes, and resolutions |
| Evaluation | Compare chunking and retrieval strategies with coverage and precision metrics |
| Channel adapter | Extend the current Telegram adapter for approved alert, suggestion, and query messages; add Teams later through the same backend contract |

OpenSearch should be treated as the operational evidence search backend when
the platform needs large-scale document search, hybrid keyword/vector retrieval,
filtering, aggregations, and log-style search. Neo4j remains authoritative for
dependency relationships, and Postgres remains authoritative for sessions,
preferences, audit records, and durable app memory.

PydanticAI is not forbidden as a technology choice, but LangGraph should remain
the primary workflow engine. If PydanticAI is introduced, prefer narrow helper
roles such as structured output synthesis or schema validation inside a
LangGraph node, not replacement of the full graph-chat workflow.

The current Telegram adapter should remain a thin channel over the same backend
chat services as the web app. Future chat-ops work can extend it for alerts and
suggestions, map Telegram users or chats to internal user/session identities,
and keep dependency graph writes out of chat by default. Microsoft Teams can be
added later as an enterprise channel through a separate adapter with the same
backend contract.
