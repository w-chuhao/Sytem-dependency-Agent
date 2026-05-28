# AI Chatbot Flow

This app has two AI-assisted backend paths:

- `POST /api/ai/explain` explains the graph result currently shown in the UI.
- `POST /api/ai/query-graph` powers the Graph Chat panel through the generalized read-only LangGraph investigation agent.

The chatbot no longer runs a second full intent-classifier fallback stack. The runtime path is now:

1. The frontend sends `{ question, history }` to `POST /api/ai/query-graph`.
2. `GraphChatService.answer_graph_query()` checks for blocked write requests such as deleting a node.
3. If the request is allowed and graph-related, `LangGraphInvestigationAgentRunner` starts a short Gemini tool loop.
4. Gemini receives the question, recent conversation, the registered read-only tools, workflow state, evidence, references, and prior tool trace.
5. Gemini either asks for one registered tool call or returns a final answer.
6. The backend executes only approved tools and feeds a summarized result back into the workflow.
7. If the agent cannot complete safely, the backend returns one minimal conversational fallback answer.

## Investigation Agent

The investigation agent is the primary graph-chat path on this branch. Its goal
is to let Gemini use safe backend tools inside one LangGraph workflow instead of
splitting each backend data source into a separate autonomous agent.

The implementation lives under `backend/app/services/ai_agent`. Dependency graph
tools are the first concrete provider. Placeholder providers exist for future
memory, observability, runbook, and incident tools, but they currently register
no tools and do not add storage or external integrations.

The current tools are:

| Tool | Purpose |
| --- | --- |
| `resolveSystemReference` | Resolve an approximate system name to a stored systemId |
| `getSystemById` | Read one stored system |
| `listSystems` | List all systemIds |
| `countSystems` | Count stored systems |
| `listSystemTypes` | List distinct system types |
| `getEdgesByProtocol` | List direct edges for one protocol |
| `getSystemsByType` | List systems matching one type |
| `getDownstreamGraph` | Get the direct downstream graph for one system |
| `listAffectedSystems` | List impacted downstream systems |
| `listRootCauses` | List upstream root-cause candidates |
| `getFullGraph` | Read the full graph topology |

The agent prompt is built from `INVESTIGATION_AGENT_PROMPT`. Gemini must return JSON in one of two shapes:

```json
{ "type": "tool_call", "tool": "resolveSystemReference", "args": { "rawSystemId": "tide cdn" }, "reason": "..." }
```

or

```json
{ "type": "final_answer", "status": "ok", "message": "...", "answer": "...", "followUpSuggestions": ["..."], "intent": "graphToolAgent" }
```

The backend never lets Gemini execute database work directly. It can only request one of the registered tools, and the loop is capped at a small maximum step count.

## Entity Resolution

Approximate names are still grounded against real graph nodes before a system-specific read runs.

`SystemReferenceResolver.resolve()` in `backend/app/services/system_reference_resolver.py`:

1. Uses repository-backed candidate listing to get a shortlist from Neo4j.
2. Applies local fuzzy scoring for exact matches, normalized matches, and token overlap.
3. Optionally asks Gemini to rerank only the shortlisted real system IDs.
4. Returns either a resolved `systemId`, an ambiguous candidate list, or `new_node`.

This keeps system-name handling flexible without letting Gemini invent node IDs.

## Minimal Fallback

If the agent cannot complete safely because of invalid JSON, rate limiting, or another runtime failure, the backend does not switch to a second classifier/router pipeline. It returns a concise product-safe answer through `synthesizeSafeQueryFailureAnswer()`.

Blocked destructive requests such as deleting a node are handled separately by `detectDisabledWriteRequest()` and `buildDisabledWriteResponse()`.

## Safety Boundaries

- The primary chat path is a read-only investigation agent.
- Gemini can only invoke tools declared by the backend; no write/delete tool exists.
- Database reads still go through `GraphService` and repository/query modules.
- CSV import and manual graph creation remain separate flows and are not part of the chat agent.

## Future Direction

Graph chat should remain read-only and graph-focused while it evolves toward a
broader observability investigation workflow. Keep the same LangGraph model: one
workflow routes the request, plans the evidence-gathering steps, calls typed
backend tools, verifies the answer, and returns structured references for the
frontend.

This branch intentionally does not implement short-term checkpoints, long-term
memory, SQL persistence, log retrieval, metric retrieval, or incident stores.
Those capabilities should be added later as concrete providers and services
behind the same workflow.

Future tools should be wrappers around backend services rather than autonomous
agents per database. Likely additions include:

| Tool | Purpose |
| --- | --- |
| `search_logs` | Read bounded log windows for a system from Loki, OpenSearch, ClickHouse, or another log store |
| `get_metrics` | Read bounded metric windows from Prometheus, VictoriaMetrics, or another metrics backend |
| `retrieve_memories` | Retrieve relevant prior conversations, investigations, or solved-task summaries from Postgres/pgvector |
| `search_runbooks` | Retrieve runbooks or operational docs relevant to the current system or incident |
| `get_related_incidents` | Find prior or active incidents linked to stable system IDs |

Responses should continue returning enough structured references for graph
highlighting now and future evidence panels later, including systems, edges,
logs, metrics, incidents, runbooks, and memory citations when those sources
influence the answer.
