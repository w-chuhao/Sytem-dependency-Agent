# AI Chatbot Flow

This app has two AI-assisted backend paths:

- `POST /api/ai/explain` explains the graph result currently shown in the UI.
- `POST /api/ai/query-graph` powers the Graph Chat panel through a bounded read-only graph tool agent.

The chatbot no longer runs a second full intent-classifier fallback stack. The runtime path is now:

1. The frontend sends `{ question, history }` to `POST /api/ai/query-graph`.
2. `answerGraphQuery()` in `backend/services/textToCypherService.js` checks for blocked write requests such as deleting a node.
3. If the request is allowed, `runGraphToolAgent()` starts a short Gemini tool loop.
4. Gemini receives the question, recent conversation, the allowed read-only tools, and the prior tool trace.
5. Gemini either asks for one tool call or returns a final answer.
6. The backend executes only approved tools and feeds a summarized result back into the next step.
7. If the tool agent cannot complete safely, the backend returns one minimal conversational fallback answer.

## Tool Agent

The tool agent is the primary chat path on this branch. Its goal is to let Gemini use safe backend tools instead of forcing every question through a one-shot intent classifier.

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

The agent prompt is built by `GraphChatPromptBuilder.buildToolAgentPrompt()`. Gemini must return JSON in one of two shapes:

```json
{ "type": "tool_call", "tool": "resolveSystemReference", "args": { "rawSystemId": "tide cdn" }, "reason": "..." }
```

or

```json
{ "type": "final_answer", "status": "ok", "message": "...", "answer": "...", "followUpSuggestions": ["..."], "intent": "graphToolAgent" }
```

The backend never lets Gemini execute database work directly. It can only request one of the declared tools, and the loop is capped at a small maximum step count.

## Entity Resolution

Approximate names are still grounded against real graph nodes before a system-specific read runs.

`resolveSystemReference()` in `backend/services/textToCypherService.js`:

1. Uses `listSystemCandidates()` to get a shortlist from Neo4j.
2. Applies local fuzzy scoring for exact matches, normalized matches, and token overlap.
3. Optionally asks Gemini to rerank only the shortlisted real system IDs.
4. Returns either a resolved `systemId`, an ambiguous candidate list, or `new_node`.

This keeps system-name handling flexible without letting Gemini invent node IDs.

## Minimal Fallback

If the agent cannot complete safely because of invalid JSON, rate limiting, or another runtime failure, the backend does not switch to a second classifier/router pipeline. It returns a concise product-safe answer through `synthesizeSafeQueryFailureAnswer()`.

Blocked destructive requests such as deleting a node are handled separately by `detectDisabledWriteRequest()` and `buildDisabledWriteResponse()`.

## Safety Boundaries

- The primary chat path is a read-only tool agent.
- Gemini can only invoke tools declared by the backend; no write/delete tool exists.
- Database reads still go through `graphService.js`, which uses the fixed Cypher in `backend/queries/graphQueries.js`.
- CSV import and manual graph creation remain separate flows and are not part of the chat agent.
