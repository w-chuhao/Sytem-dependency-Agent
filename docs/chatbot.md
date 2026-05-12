# AI Chatbot Flow

This app has two AI-assisted backend paths:

- `POST /api/ai/explain` explains the graph result currently shown in the UI.
- `POST /api/ai/query-graph` powers the Graph Chat panel through a read-only graph tool agent, with the older fixed-intent router retained as a fallback.

The chatbot path is intentionally hybrid. The primary path is a bounded read-only tool agent: Gemini decides which safe backend tool to call, inspects the tool result, and either calls another tool or returns a final answer. The older intent classifier, missing-parameter recovery, and generated read-only Cypher fallback remain in the codebase as a resilience path when the tool agent fails or rate limits.

## Request Flow

1. The user types into `frontend/src/components/ChatPanel.jsx`.
2. `frontend/src/App.jsx` sends `{ question, history }` through `queryGraph()` in `frontend/src/api/aiApi.js`.
3. `backend/routes/ai.js` receives the request at `POST /api/ai/query-graph`.
4. `answerGraphQuery()` in `backend/services/textToCypherService.js` orchestrates the backend flow.
5. The backend first runs `runGraphToolAgent()`.
6. Gemini receives the current question, recent conversation, the allowed read-only tools, and the prior tool trace.
7. Gemini either requests one tool call or returns a final answer.
8. The backend executes only approved tools such as `resolveSystemReference()`, `getSystemById()`, `listAffectedSystems()`, or `getFullGraph()`.
9. The tool result is summarized and fed back into the next agent step. The loop is capped at a small step limit.
10. If the agent cannot complete safely, the backend falls back to the older classifier path.
11. The fallback path can still use intent classification, missing-parameter recovery, fixed query dispatch, and validated read-only generated Cypher.

## How Gemini Is Prompted

The main classifier prompt is built in `backend/services/graphChat/GraphChatPromptBuilder.js` from:

- `TEXT_TO_CYPHER_SYSTEM_PROMPT` in `backend/config/textToCypherPrompt.js`
- recent structured conversation history
- the current user question

The classifier prompt tells Gemini:

- classify and extract parameters only
- return JSON only
- use only the supported intent list
- never invent Cypher
- return `needs_clarification` when required parameters are missing
- return `unsupported` for requests outside the supported graph features

Expected classifier shape:

```json
{
  "status": "ok",
  "intent": "listAffectedSystems",
  "params": {
    "systemId": "AUTH-SVC",
    "protocol": null,
    "systemType": null
  },
  "message": "Finding systems affected by AUTH-SVC being down.",
  "confidence": 0.9,
  "reason": "Dependency-impact wording maps to affected systems.",
  "alternatives": ["getDownstreamGraph"]
}
```

If Gemini classification fails because the API key is missing, the SDK throws, or the JSON is invalid, `classifyQuestionHeuristically()` uses local regex rules to produce the same kind of classification object.

## Tool Agent

The tool agent is the primary chat path on this branch. Its goal is to let Gemini use safe read-only graph tools instead of forcing every user question through one intent classifier.

The agent currently exposes these tools:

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

The agent prompt is built by `GraphChatPromptBuilder.buildToolAgentPrompt()`. The backend expects one of two JSON outputs:

```json
{ "type": "tool_call", "tool": "resolveSystemReference", "args": { "rawSystemId": "tide cdn" }, "reason": "..." }
```

or

```json
{ "type": "final_answer", "status": "ok", "message": "...", "answer": "...", "followUpSuggestions": ["..."], "intent": "graphToolAgent" }
```

The backend never lets Gemini execute database work directly. It can only request one of the declared tools, and the tool loop is capped at a small maximum step count.

## Legacy Fallbacks

The older classifier path is still present as a fallback. It exists for resilience when the tool agent is unavailable, rate limited, or returns invalid JSON.

That fallback path can still do:

- Gemini intent classification
- Gemini missing-parameter recovery
- Neo4j-backed closest-name resolution
- fixed query execution
- validated read-only generated Cypher fallback

## Intent To Query Mapping

The classifier returns an intent, not Cypher. `executeIntent()` maps that intent to one backend service function:

| Intent | Service function | Cypher constant |
| --- | --- | --- |
| `getSystemById` | `getSystemById()` | `GET_SYSTEM_BY_ID_QUERY` |
| `listSystems` | `listSystems()` | `GET_SYSTEMS_QUERY` |
| `countSystems` | `listSystems()` then count | `GET_SYSTEMS_QUERY` |
| `listSystemTypes` | `listSystemTypes()` | `GET_SYSTEM_TYPES_QUERY` |
| `getEdgesByProtocol` | `listEdgesByProtocol()` | `GET_EDGES_BY_PROTOCOL_QUERY` |
| `getSystemsByType` | `listSystemsByType()` | `GET_SYSTEMS_BY_TYPE_QUERY` |
| `getDownstreamGraph` | `getDownstreamGraph()` | `GET_DOWNSTREAM_QUERY` |
| `listAffectedSystems` | `listAffectedSystems()` | `GET_AFFECTED_QUERY` |
| `listRootCauses` | `listRootCauses()` | `GET_ROOT_CAUSES_QUERY` |
| `getFullGraph` | `getFullGraph()` | `GET_FULL_NODES_QUERY`, `GET_FULL_EDGES_QUERY` |
| `listCapabilities` | `getChatbotCapabilities()` | none |
| `explain*` help intents | `getHelpContent()` | none |

This design keeps all database access parameterized and predictable. Adding a new graph capability requires adding a new intent to the prompt, adding a service/query function, and wiring it into `executeIntent()`.

## Generated Cypher Fallback

The generated Cypher fallback exists to handle graph questions that are valid for this app but are not covered by the fixed intent list. It is not the primary query path.

Fallback is attempted in two cases:

- the classifier returns `unsupported` or no intent, and the question still looks like a graph read
- a supported fixed query executes successfully but returns empty data

The fallback flow is:

1. `tryGeneratedCypherFallback()` asks Gemini for JSON with a `cypher` string and a short `reason`.
2. `validateGeneratedCypher()` rejects unsafe or out-of-schema queries.
3. `runReadOnlyCypher()` executes the approved query through Neo4j's read transaction API.
4. `synthesizeAnswer()` turns the returned rows into a grounded answer.

If generation, parsing, validation, or execution fails, the failure is kept as structured backend metadata. The user receives a conversational safe-failure answer instead of the old generic supported-query message.

`looksLikeGraphReadQuestion()` is the lightweight gate before the generated fallback. It is intentionally broad: questions such as "is nimbus profile a node", "does X exist", or "is there a system called X" should be treated as graph reads even when the fixed classifier does not map them to a predefined intent.

Generated Cypher is constrained to the current dependency graph schema:

| Schema item | Allowed values |
| --- | --- |
| Node label | `System` |
| Node properties | `systemId`, `systemType` |
| Relationship type | `AFFECTS` |
| Relationship properties | `protocol`, `protocal`, `propagate`, `label` |

The validator rejects generated Cypher when it:

- is empty or lacks a `RETURN`
- starts with anything other than a read-style clause
- contains multiple statements
- uses write/admin/procedure clauses such as `CREATE`, `MERGE`, `SET`, `DELETE`, `DROP`, `CALL`, `LOAD CSV`, `APOC`, or `FOREACH`
- references labels or relationship types outside `System` and `AFFECTS`
- tries planner/admin-style clauses such as `PROFILE`, `EXPLAIN`, or `UNION`

If Gemini omits `LIMIT`, the backend appends `LIMIT 25`. `runReadOnlyCypher()` also caps returned rows while serializing the result.

## Conversational Product Fallback

Some unsupported questions are not graph read questions and should not receive the generic supported-query answer. For example, "can you delete a node for me" asks for a destructive operation that the chatbot is not allowed to perform.

`detectDisabledWriteRequest()` catches delete/remove/drop-style requests aimed at graph nodes, systems, edges, relationships, or dependencies. Those requests bypass generated Cypher and call `buildDisabledWriteResponse()` instead.

That response path:

- explains that the requested operation is disabled
- does not generate Cypher
- does not call Neo4j
- can use Gemini only to phrase the product answer naturally
- falls back to deterministic wording if Gemini is unavailable

This keeps blocked operations conversational without weakening the database safety boundary.

## Where Each Command Lives

Every supported chat command is represented in several places:

- Intent prompt definition: `backend/config/textToCypherPrompt.js`
- Capability list and example prompts: `backend/services/graphChat/intentContent.js`
- Backend intent dispatch: `executeIntent()` in `backend/services/textToCypherService.js`
- Neo4j service wrapper: `backend/services/graphService.js`
- Cypher query text: `backend/queries/graphQueries.js`

| Chat command / intent | Prompt definition | Dispatch location | Service function | Cypher location |
| --- | --- | --- | --- | --- |
| `listCapabilities` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` in `backend/config/textToCypherPrompt.js` | `executeIntent()` in `backend/services/textToCypherService.js` | `getChatbotCapabilities()` in `backend/services/graphChat/intentContent.js` | No Cypher; static capability content |
| `getSystemById` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `getSystemById()` in `backend/services/graphService.js` | `GET_SYSTEM_BY_ID_QUERY` in `backend/queries/graphQueries.js` |
| `listSystems` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `listSystems()` in `backend/services/graphService.js` | `GET_SYSTEMS_QUERY` in `backend/queries/graphQueries.js` |
| `countSystems` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | Uses `listSystems()` then counts the returned array | `GET_SYSTEMS_QUERY` in `backend/queries/graphQueries.js` |
| `listSystemTypes` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `listSystemTypes()` in `backend/services/graphService.js` | `GET_SYSTEM_TYPES_QUERY` in `backend/queries/graphQueries.js` |
| `getEdgesByProtocol` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `listEdgesByProtocol()` in `backend/services/graphService.js` | `GET_EDGES_BY_PROTOCOL_QUERY` in `backend/queries/graphQueries.js` |
| `getSystemsByType` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `listSystemsByType()` in `backend/services/graphService.js` | `GET_SYSTEMS_BY_TYPE_QUERY` in `backend/queries/graphQueries.js` |
| `getDownstreamGraph` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `getDownstreamGraph()` in `backend/services/graphService.js` | `GET_DOWNSTREAM_QUERY` in `backend/queries/graphQueries.js` |
| `listAffectedSystems` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `listAffectedSystems()` in `backend/services/graphService.js` | `GET_AFFECTED_QUERY` in `backend/queries/graphQueries.js` |
| `listRootCauses` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `listRootCauses()` in `backend/services/graphService.js` | `GET_ROOT_CAUSES_QUERY` in `backend/queries/graphQueries.js` |
| `getFullGraph` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `getFullGraph()` in `backend/services/graphService.js` | `GET_FULL_NODES_QUERY` and `GET_FULL_EDGES_QUERY` in `backend/queries/graphQueries.js` |
| `explainAddNode` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `getHelpContent("explainAddNode")` in `backend/services/graphChat/intentContent.js` | No Cypher; static help content |
| `explainImportCsv` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `getHelpContent("explainImportCsv")` in `backend/services/graphChat/intentContent.js` | No Cypher; static help content |
| `explainImpactAnalysis` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `getHelpContent("explainImpactAnalysis")` in `backend/services/graphChat/intentContent.js` | No Cypher; static help content |
| `explainRootCauseAnalysis` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `getHelpContent("explainRootCauseAnalysis")` in `backend/services/graphChat/intentContent.js` | No Cypher; static help content |
| `explainProtocolFilter` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `getHelpContent("explainProtocolFilter")` in `backend/services/graphChat/intentContent.js` | No Cypher; static help content |
| `explainSystemTypeFilter` | `TEXT_TO_CYPHER_SYSTEM_PROMPT` | `executeIntent()` | `getHelpContent("explainSystemTypeFilter")` in `backend/services/graphChat/intentContent.js` | No Cypher; static help content |

The frontend entry point for all of these commands is `queryGraph()` in `frontend/src/api/aiApi.js`, called by the chat submit flow in `frontend/src/App.jsx`. The request is received by the `/query-graph` route in `backend/routes/ai.js`.

When adding a new command, update these locations in order:

1. Add the intent name and examples to `TEXT_TO_CYPHER_SYSTEM_PROMPT`.
2. Add the intent to `getChatbotCapabilities()` so the UI can show it as supported.
3. If it needs a system id, add it to `SYSTEM_ID_INTENTS`.
4. Add a fixed Cypher constant to `backend/queries/graphQueries.js`.
5. Add a service function in `backend/services/graphService.js`.
6. Import that service function and add a case in `executeIntent()`.
7. Add fallback wording and follow-up suggestions in `intentContent.js`.

## Entity Resolution

For system-based intents such as `listAffectedSystems` or `listRootCauses`, Gemini may extract an approximate node name. The backend then checks that name against actual graph nodes:

1. `listSystemCandidates()` uses `GET_SYSTEM_CANDIDATES_QUERY` to shortlist matching system IDs in Neo4j.
2. `scoreSystemCandidate()` adds local fuzzy scoring based on exact matches, normalized text matches, partial overlap, and token overlap.
3. `rankCandidatesWithGemini()` optionally asks Gemini to rank only the shortlisted IDs.
4. A strong match is used automatically.
5. Ambiguous matches are returned to the frontend as candidate buttons with prebuilt suggested follow-up questions.

Gemini is never allowed to invent a system id during reranking; the prompt says to use only the candidate IDs provided.

## Conversation History

The frontend sends recent chat history back with each question. `normalizeConversationHistory()` keeps only a small structured window and extracts:

- `role`
- `message`
- `answer`
- `intent`
- `params`

`applyConversationFallback()` reuses prior parameters only when the new question looks like a follow-up, such as "what about root causes?" or "now show its downstream graph". This lets the user ask follow-up questions without repeating the system id.

## Answer Generation

After the fixed query runs, `synthesizeAnswer()` prompts Gemini with:

- the current question
- recent conversation history
- the matched intent
- resolved parameters
- the structured query result

The answer prompt explicitly tells Gemini to use only the provided data and not invent nodes, properties, counts, or causal claims. If Gemini cannot answer, `buildFallbackAnswer()` creates deterministic text from the intent and result.

## Safety Boundaries

- The primary chat path is a read-only tool agent, not direct Cypher generation.
- Gemini can only invoke tools declared by the backend; no write/delete tool exists.
- Fixed intents remain the preferred path and use Cypher stored in `backend/queries/graphQueries.js`.
- Gemini-generated Cypher is fallback-only and must pass `validateGeneratedCypher()` before execution.
- Query inputs are passed as Neo4j parameters, not string-concatenated into Cypher.
- Low-confidence classifications are converted to clarification responses before any query runs.
- Unsupported requests receive a scoped general answer if the generated read-only fallback is unavailable or rejected.
- Generated Cypher is executed through `runReadOnlyCypher()` using Neo4j's read transaction API.
- Write access remains limited to the existing manual graph creation and CSV import flows.
- Destructive chat requests such as deleting nodes or edges are answered as disabled product capabilities and never reach the generated-Cypher path.
