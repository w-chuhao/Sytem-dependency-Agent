# AI Chatbot Flow

This app has two AI-assisted backend paths:

- `POST /api/ai/explain` explains the graph result currently shown in the UI.
- `POST /api/ai/query-graph` powers the Graph Chat panel by mapping a natural-language question onto one of the backend's fixed graph queries.

The chatbot path is intentionally not a free-form text-to-Cypher system. Gemini is used for classification, parameter extraction, optional entity reranking, and final wording. The actual Neo4j reads are still selected from hardcoded, parameterized Cypher queries in `backend/queries/graphQueries.js`.

## Request Flow

1. The user types into `frontend/src/components/ChatPanel.jsx`.
2. `frontend/src/App.jsx` sends `{ question, history }` through `queryGraph()` in `frontend/src/api/aiApi.js`.
3. `backend/routes/ai.js` receives the request at `POST /api/ai/query-graph`.
4. `answerGraphQuery()` in `backend/services/textToCypherService.js` orchestrates the backend flow.
5. The backend asks Gemini to classify the question using `GraphChatPromptBuilder.buildIntentPrompt()`.
6. The returned JSON is normalized and validated by `normalizeIntentClassifierOutput()`.
7. Follow-up questions may reuse the most recent `systemId`, `protocol`, or `systemType` from conversation history.
8. If the intent needs a system id, the backend resolves the free-form reference against real Neo4j nodes.
9. The resolved intent is dispatched to a fixed service function, which runs one predefined Cypher query.
10. Gemini receives the structured query result and writes a concise answer. If Gemini is unavailable, deterministic fallback text is used.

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

- Gemini does not generate executable Cypher.
- All supported Cypher is stored in `backend/queries/graphQueries.js`.
- Query inputs are passed as Neo4j parameters, not string-concatenated into Cypher.
- Low-confidence classifications are converted to clarification responses before any query runs.
- Unsupported requests receive a scoped general answer instead of a database query.
