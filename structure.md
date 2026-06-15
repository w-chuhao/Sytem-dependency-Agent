# System Dependency App Structure

This document explains the current repository structure and end-to-end request
flow: how the React frontend routes pages, how a graph-chat prompt is sent to
FastAPI, how the backend chooses and runs graph tools, how Neo4j is queried,
how memory fits into the system, and how the frontend updates the graph after
the answer returns.

## 1. High-Level Shape

The app is split into these layers:

```text
React route/page
-> React hook state
-> frontend API helper
-> FastAPI route
-> backend service
-> LangGraph investigation agent
-> registered read-only tool
-> GraphService
-> Neo4jGraphRepository
-> Cypher query
-> JSON response
-> React graph action/highlighting
```

The important design rule is that the browser and AI model do not run database
queries directly. The frontend calls backend APIs, and the AI agent can only
choose from registered backend tools.

## 1.1 Repository Guidance And Workflow Pool

Always-on repository guidance lives in:

```text
AGENTS.md
```

Repo-local Codex workflow guidance lives in:

```text
.codex/skills/workflow
```

Current workflow pool:

```text
.codex/skills/workflow
├── SKILL.md
├── agents/openai.yaml
└── references
    ├── explore-codebase-lite.md
    ├── debug-code-lite.md
    ├── code-review-lite.md
    ├── test-engineer-lite.md
    └── code-simplifier-lite.md
```

Use `$workflow` explicitly when a task needs a process guide. The parent skill
routes to one reference workflow instead of loading every workflow at once.

## 1.2 Memory Model

The project direction includes short-term and long-term memory for AI-assisted
dependency intelligence. Memory must stay separate from authoritative graph
state.

```text
short-term memory
-> request/session-local context used during one investigation
-> examples: chat history, selected system, tool trace, last tool result,
   evidence, references, verifier status

long-term memory
-> durable user/project knowledge stored behind backend services
-> examples: accepted investigation notes, recurring dependency insights,
   user preferences, historical incident or runbook context when implemented
```

Current request-local memory appears in the LangGraph agent context:

```text
backend/app/services/ai_agent/context.py
```

Important fields include:

```text
tool_trace
evidence
references
last_tool_data
```

Durable memory direction is documented in:

```text
docs/ai-agent-architecture.md
```

Service code related to memory belongs under:

```text
backend/app/services/memory
```

Memory rules:

- Treat Neo4j graph data as the source of truth for systems and dependencies.
- Treat short-term memory as request/session context, not durable facts.
- Treat long-term memory as advisory context unless verified against current
  graph data or trusted project records.
- Keep graph chat read-only unless a task explicitly adds a controlled write
  path.
- Do not let model-generated database queries enter the execution path.

## 2. Frontend Page Routing

Entry file:

```text
frontend/src/App.jsx
```

Main function:

```js
App()
```

`App()` creates three page-level state hooks:

```js
useGraphWorkspace()
useGraphChat({ onGraphAction: applyChatGraphAction })
useCsvImport({ refreshAll })
```

Then it wires React routes:

```text
/       -> redirects to /graph
/graph  -> GraphWorkspace
/import -> ImportWorkspace
*       -> redirects to /graph
```

The persistent frame is:

```text
frontend/src/components/DashboardShell.jsx
```

Main component:

```js
DashboardShell()
```

It renders the side navigation and top dashboard metrics. The `/graph` route
renders the graph page, and `/import` renders the CSV import page.

## 3. Graph Page Composition

Graph page file:

```text
frontend/src/components/GraphWorkspace.jsx
```

Main component:

```js
GraphWorkspace()
```

It renders three main pieces:

```js
GraphPanel
ResultsPanel
ChatPanel
```

The graph page receives two groups of props:

```text
graphWorkspaceProps from useGraphWorkspace()
chatProps from useGraphChat()
```

So the graph page itself is mostly a layout component. Most behavior lives in
hooks.

## 4. User Sends A Graph Chat Prompt

Chat UI file:

```text
frontend/src/components/chat/ChatPanel.jsx
```

Important functions:

```js
handleSubmit()
handleKeyDown()
```

When the user types a prompt and presses Enter or clicks Send:

```text
ChatPanel.handleSubmit()
-> onSubmit()
```

`onSubmit` is passed from `useGraphChat()` as:

```js
onGraphChat: handleGraphChat
```

## 5. Frontend Chat Hook Builds The Request

Chat state file:

```text
frontend/src/hooks/useGraphChat.js
```

Important functions:

```js
useGraphChat()
runGraphChat(question)
handleGraphChat()
```

`runGraphChat()` trims the prompt, sets loading state, and calls:

```js
queryGraph({
  question: trimmedQuestion,
  history: chatHistory
})
```

Example request payload:

```json
{
  "question": "What systems are affected by PAYMENTS-SVC?",
  "history": []
}
```

After the backend response returns, `runGraphChat()` does three things:

```js
setChatResult(data)
onGraphAction?.(data)
setChatHistory(...)
```

`onGraphAction` points to `useGraphWorkspace().applyChatGraphAction`, so chat
answers can update graph selection and highlighting.

## 6. Frontend AI API Helper

API file:

```text
frontend/src/api/aiApi.js
```

Important function:

```js
queryGraph(payload)
```

It sends:

```http
POST http://localhost:8000/api/ai/query-graph
Content-Type: application/json
```

with this body:

```json
{
  "question": "...",
  "history": [...]
}
```

The base URL comes from:

```text
frontend/src/constants/graphOptions.js
```

Important constants:

```js
API_ROOT
API_BASE
```

The actual fetch wrapper is:

```text
frontend/src/api/fetchJson.js
```

Important function:

```js
fetchJson(url, options)
```

It sends the HTTP request, parses JSON, and throws a frontend `Error` if the
backend returns an error response such as:

```json
{ "error": "question is required." }
```

## 7. FastAPI App Registers The Backend Routes

Backend app file:

```text
backend/app/main.py
```

Important function:

```py
create_app()
```

It creates the FastAPI app, adds CORS, registers exception handlers, and includes
these routers:

```py
app.include_router(graph_router)
app.include_router(graph_ai_router)
app.include_router(import_router)
```

For graph chat, the important router is:

```text
backend/app/api/graph_ai_routes.py
```

## 8. Backend AI Route Receives The Prompt

AI route file:

```text
backend/app/api/graph_ai_routes.py
```

Important classes/functions:

```py
GraphChatRequest
get_graph_chat_service()
query_graph()
```

Route:

```py
@router.post("/query-graph")
```

Router prefix:

```py
router = APIRouter(prefix="/api/ai")
```

Full endpoint:

```text
POST /api/ai/query-graph
```

FastAPI validates the request body into:

```py
class GraphChatRequest(BaseModel):
    question: str = ""
    history: list[dict[str, Any]] = Field(default_factory=list)
```

Then the route calls:

```py
service.answer_graph_query(request.question, request.history)
```

`service` is a cached `GraphChatService` instance from:

```py
get_graph_chat_service()
```

## 9. GraphChatService Coordinates The Backend Prompt Flow

Facade import file:

```text
backend/app/services/graph_chat_service.py
```

It re-exports the real implementation from:

```text
backend/app/services/graph_chat/chat_service.py
```

Main class:

```py
GraphChatService
```

Main function:

```py
answer_graph_query(question, history)
```

This function coordinates the backend prompt workflow:

```text
1. Normalize question and history.
2. Reject empty prompts.
3. Block destructive graph requests.
4. Classify whether the prompt is graph-related.
5. For non-graph prompts, build a fallback response.
6. For graph prompts, run the LangGraph investigation agent.
7. Add AI explanation when relevant.
8. Verify higher-risk graph answers.
9. Return structured JSON to the frontend.
```

Important helper methods:

```py
_normalize_history()
_classify_route()
_build_non_graph_response()
_run_graph_tool_agent()
_run_direct_graph_tool()
_synthesize_graph_tool_explanation()
_verify_graph_agent_result()
```

## 10. Destructive Request Blocking

Used by:

```text
backend/app/services/graph_chat/chat_service.py
```

Defined in:

```text
backend/app/services/graph_agent_support.py
```

Important class/function:

```py
DestructiveGraphRequestPolicy.detect()
```

This blocks prompts like:

```text
delete node X
remove edge A -> B
drop system
```

If detected, `GraphChatService` returns a safe unsupported response without
running graph tools.

## 11. Prompt Routing

Routing file:

```text
backend/app/services/graph_chat/intent_routing.py
```

Important classes/functions:

```py
GraphToolRoutingPolicy.has_generic_intent()
GraphToolRoutingPolicy.has_graph_intent()
GraphToolRoutingPolicy.select_direct_tool()
GraphIntentClassifier.classify()
```

Routing first checks deterministic patterns:

```text
generic greetings/help -> generic_chat
graph terms like affected/root cause/protocol/system -> graph_query
simple inventory prompts -> direct tool
```

If deterministic routing is inconclusive, `GraphIntentClassifier.classify()`
uses the configured model to return:

```json
{
  "route": "graph_query|generic_chat|needs_clarification|unsupported",
  "confidence": 0.0,
  "reason": "...",
  "possibleGraphIntent": "..."
}
```

Routing instructions are stored in:

```text
backend/app/services/graph_chat/constants.py
```

Important constants:

```py
GRAPH_INTENT_CLASSIFIER_INSTRUCTIONS
NEEDS_CLARIFICATION_CONTEXT
UNSUPPORTED_CONTEXT
GENERIC_CHAT_CONTEXT
SAFE_QUERY_FAILURE_CONTEXT
```

## 12. Non-Graph Response Building

Response builder file:

```text
backend/app/services/graph_chat/response_builders.py
```

Important classes/functions:

```py
GraphChatResponseFactory.build_non_graph_response()
GraphChatResponseFactory.build_disabled_write_response()
GraphChatResponseFactory.synthesize_safe_query_failure_answer()
GraphChatResponseFactory.synthesize_product_fallback_answer()
GraphChatHistoryNormalizer.normalize()
```

This handles:

```text
generic chat
needs clarification
unsupported requests
blocked write/delete requests
safe fallback when graph execution fails
```

It uses:

```text
backend/app/services/graph_agent_support.py
```

Important class/function:

```py
GraphChatPromptBuilder.build_product_fallback_prompt()
```

Shared prompt text for fallback answers is stored in:

```text
backend/app/services/constants.py
```

Important constant:

```py
PRODUCT_FALLBACK_INSTRUCTIONS
```

## 13. LangGraph Investigation Agent

Agent file:

```text
backend/app/services/ai_agent/runner.py
```

Main class:

```py
LangGraphInvestigationAgentRunner
```

Main function:

```py
run(question, history, graph_service, resolver)
```

This creates a request-local context:

```py
AgentRunContext(
    graph_service=graph_service,
    resolver=resolver,
    question=question,
)
```

Then it invokes the compiled LangGraph workflow.

Important internal functions:

```py
_build_graph()
_prepare_request_node()
_model_call()
_call_tool()
_normalize_evidence_node()
_finalize_node()
_unsupported_node()
_should_continue_after_model()
_should_continue_after_tool()
_build_step_prompt()
_extract_final_answer()
```

The LangGraph workflow is:

```text
prepare_request
-> model_decision
-> execute_tool
-> model_decision
-> normalize_evidence
-> finalize
```

If something is unsafe or unsupported:

```text
... -> unsupported -> END
```

The main agent prompt lives in:

```text
backend/app/services/ai_agent/constants.py
```

Important constants:

```py
INVESTIGATION_AGENT_PROMPT
AGENT_MAX_STEPS
```

The prompt tells the model:

```text
Use only registered backend tools.
Do not generate Cypher/SQL/log queries/metric queries.
Do not claim writes/deletes/remediation happened.
Base answers only on tool results.
Return JSON tool calls or final answers.
```

## 14. Agent State And Tool Trace

Agent context file:

```text
backend/app/services/ai_agent/context.py
```

Important classes/functions:

```py
AgentRunContext
set_current_run_context()
get_current_run_context()
reset_current_run_context()
record_tool_result()
```

`AgentRunContext` stores request-local state:

```py
graph_service
resolver
question
tool_trace
evidence
references
last_tool_data
```

Every tool call is recorded by:

```py
record_tool_result()
```

Example trace item:

```json
{
  "step": 1,
  "tool": "listAffectedSystems",
  "args": {"systemId": "PAYMENTS-SVC"},
  "reason": "Find downstream systems affected if PAYMENTS-SVC is down.",
  "status": "ok",
  "errorType": null,
  "durationMs": 14,
  "result": {
    "kind": "array",
    "count": 3,
    "sample": ["BILLING-SVC", "EMAIL-SVC", "ORDERS-SVC"]
  }
}
```

The full unsummarized tool result is stored in:

```py
context.last_tool_data
```

## 15. Tool Safety Guard

Tool guard file:

```text
backend/app/services/ai_agent/tool_execution_guard.py
```

Important classes/functions:

```py
ToolMetadata
ToolExecutionGuard.validate()
build_tool_error_result()
GRAPH_TOOL_METADATA
```

Before any model-selected tool runs, the guard checks:

```text
Does the tool exist?
Is metadata registered?
Is it read-only?
Are args an object?
Does a system-specific tool have a non-empty systemId?
```

This keeps the model from executing unknown or unsafe operations.

## 16. Registered Graph Tools

Tool provider file:

```text
backend/app/services/ai_agent/tool_providers.py
```

Important classes/functions:

```py
DependencyGraphToolProvider.build_tools()
ToolProvider
```

`build_tools()` creates LangChain `StructuredTool` objects. These are the only
graph tools the model can call:

```text
resolveSystemReference
getSystemById
listSystems
countSystems
listSystemTypes
listProtocols
getEdgesByProtocol
getSystemsByType
getDownstreamGraph
listAffectedSystems
listRootCauses
getFullGraph
```

Example tool function:

```py
def list_affected_systems(systemId: str) -> list[str]:
    context = get_context()
    return context.graph_service.list_affected_systems(systemId.strip())
```

The tool exposes the stable public name:

```py
name="listAffectedSystems"
```

So the model chooses:

```json
{
  "type": "tool_call",
  "tool": "listAffectedSystems",
  "args": {"systemId": "PAYMENTS-SVC"},
  "reason": "..."
}
```

but the actual work is still done by backend service classes.

## 17. System Reference Resolution

Resolver file:

```text
backend/app/services/system_reference_resolver.py
```

Important class/function:

```py
SystemReferenceResolver.resolve()
```

If the user gives an approximate name like:

```text
payments
```

the resolver tries to map it to a canonical graph ID like:

```text
PAYMENTS-SVC
```

It uses:

```py
GraphService.list_system_candidates()
GraphService.list_systems()
```

Possible resolver statuses:

```text
resolved
ambiguous
not_found
```

Candidate reranking instructions are stored in:

```text
backend/app/services/constants.py
```

Important constant:

```py
CANDIDATE_RERANKING_INSTRUCTIONS
```

## 18. GraphService: Backend Operation Layer

Graph service file:

```text
backend/app/services/graph_service.py
```

Main class:

```py
GraphService
```

Important read functions:

```py
get_system_by_id()
list_systems()
list_system_types()
list_protocols()
list_system_candidates()
list_edges_by_protocol()
list_systems_by_type()
get_downstream_graph()
list_affected_systems()
list_root_causes()
get_full_graph()
```

This layer represents app-level graph operations. For example:

```py
def list_affected_systems(self, system_id: str) -> list[str]:
    return self._repository.list_affected_systems(system_id)
```

It delegates database access to the repository. This keeps API routes and AI
tools away from raw Cypher.

## 19. Neo4j Repository: Database Access Layer

Repository file:

```text
backend/app/repositories/neo4j_graph_repository.py
```

Main class:

```py
Neo4jGraphRepository
```

Important helper functions:

```py
_run_records()
_run_scalar_list()
```

Important graph functions:

```py
get_system_by_id()
list_systems()
list_system_candidates()
list_edges_by_protocol()
list_systems_by_type()
get_downstream_graph()
list_affected_systems()
list_root_causes()
get_full_graph()
```

Affected-systems example:

```py
def list_affected_systems(self, system_id: str) -> list[str]:
    return self._run_scalar_list(GET_AFFECTED_QUERY, "systemId", {"id": system_id})
```

This passes parameters to Neo4j:

```py
{"id": "PAYMENTS-SVC"}
```

and extracts the `systemId` column from every result row.

## 20. Cypher Query Definitions

Query file:

```text
backend/app/repositories/graph_queries.py
```

Important constants:

```py
GET_SYSTEM_BY_ID_QUERY
GET_SYSTEMS_QUERY
GET_SYSTEM_CANDIDATES_QUERY
GET_EDGES_BY_PROTOCOL_QUERY
GET_SYSTEMS_BY_TYPE_QUERY
GET_DOWNSTREAM_QUERY
GET_AFFECTED_QUERY
GET_ROOT_CAUSES_QUERY
GET_FULL_NODES_QUERY
GET_FULL_EDGES_QUERY
```

Affected-systems query:

```cypher
MATCH (failed:System)-[r:AFFECTS*1..]->(affected:System)
WHERE toLower(failed.systemId) = toLower($id)
  AND (
    size(r) = 1
    OR all(rel IN r WHERE coalesce(rel.propagate, true) = true)
  )
RETURN DISTINCT affected.systemId AS systemId
ORDER BY systemId
```

Meaning:

```text
Start from the failed/down system.
Follow outgoing AFFECTS relationships.
Return downstream systems.
For multi-hop paths, continue only through propagate=true relationships.
```

## 21. Graph Explanation And Verification

Graph result explanations start from:

```text
backend/app/services/graph_chat/tool_explanations.py
```

Important class/function:

```py
GraphToolExplanationBuilder.synthesize()
GraphToolExplanationBuilder.build_context()
```

It builds context from `toolTrace` and `data`, then calls:

```text
backend/app/services/ai_model_service.py
```

Important class/functions:

```py
GraphExplanationService.explain_tool_result()
GraphExplanationService._build_tool_result_explanation_prompt()
GraphExplanationService.explain_graph_context()
```

Shared explanation instructions live in:

```text
backend/app/services/constants.py
```

Important constants:

```py
GRAPH_EXPLANATION_INSTRUCTIONS
GRAPH_EXPLANATION_TASK_INSTRUCTIONS
TOOL_RESULT_EXPLANATION_INSTRUCTIONS
```

Answer verification is in:

```text
backend/app/services/graph_agent_support.py
```

Important class/functions:

```py
GraphAnswerVerifier.verify()
GraphAnswerVerifier.apply_to_result()
GraphAnswerVerifier._build_prompt()
```

The verification policy is in:

```text
backend/app/services/graph_chat/verification_policy.py
```

Important class/function:

```py
GraphAnswerVerificationPolicy.should_verify()
```

Verifier instructions live in:

```text
backend/app/services/constants.py
```

Important constant:

```py
GRAPH_ANSWER_VERIFIER_INSTRUCTIONS
```

## 22. Backend Returns The Chat JSON

After the agent, explanation, and optional verifier run, FastAPI returns a JSON
object shaped like this:

```json
{
  "status": "ok",
  "intent": "graphToolAgent",
  "message": "Answered via read-only graph agent.",
  "answer": "If PAYMENTS-SVC is down, the affected systems are:\n- BILLING-SVC\n- EMAIL-SVC",
  "data": ["BILLING-SVC", "EMAIL-SVC"],
  "toolTrace": [
    {
      "step": 1,
      "tool": "listAffectedSystems",
      "args": {"systemId": "PAYMENTS-SVC"},
      "status": "ok",
      "result": {"kind": "array", "count": 2, "sample": ["BILLING-SVC", "EMAIL-SVC"]}
    }
  ],
  "evidence": [],
  "references": [],
  "aiExplanation": "...",
  "verification": {"status": "approved"},
  "followUpSuggestions": []
}
```

The exact fields depend on the route and whether explanation/verification ran.

## 23. Frontend Applies The Chat Result To The Graph

After `queryGraph()` returns, this file receives the result:

```text
frontend/src/hooks/useGraphChat.js
```

Then it calls:

```js
onGraphAction?.(data)
```

That points to:

```text
frontend/src/hooks/useGraphWorkspace.js
```

Function:

```js
applyChatGraphAction(result)
```

It calls:

```text
frontend/src/graph/chatGraphAction.js
```

Function:

```js
buildChatGraphAction(result)
```

`buildChatGraphAction()` reads the latest successful tool in `result.toolTrace`
and maps it to a graph UI action:

```text
listAffectedSystems -> impact-analysis
getDownstreamGraph  -> impact-analysis
listRootCauses      -> root-cause-analysis
getSystemById       -> select-system
getSystemsByType    -> systems-by-type
getEdgesByProtocol  -> edges-by-protocol
```

For `listAffectedSystems`, it returns:

```js
{
  type: "impact-analysis",
  selected: "PAYMENTS-SVC",
  fit: "selected"
}
```

Then `applyChatGraphAction()` updates graph state:

```js
setQueryMode("impact-analysis")
setSelected("PAYMENTS-SVC")
setProtocolQuery("")
setSystemTypeQuery("")
inspectNode("PAYMENTS-SVC")
fitGraphAction(action)
```

## 24. Frontend Refreshes Normal Graph Data

Graph data hook:

```text
frontend/src/hooks/useGraphData.js
```

Important class/functions:

```js
GraphDataLoader
useGraphData()
loadGraph()
refreshAll()
loadAffectedSystemsForSelectedNode()
loadRootCausesForSelectedNode()
loadProtocolEdges()
loadSystemsMatchingType()
```

When chat sets:

```js
queryMode = "impact-analysis"
selected = "PAYMENTS-SVC"
```

this effect runs:

```js
loadAffectedSystemsForSelectedNode()
```

That calls:

```text
frontend/src/api/graphApi.js
```

Function:

```js
getAffectedSystems(systemId)
```

HTTP endpoint:

```http
GET /api/graph/affected/PAYMENTS-SVC
```

The backend route is:

```text
backend/app/api/graph_routes.py
```

Function:

```py
list_affected_systems(system_id, service)
```

It returns:

```json
{
  "affected": ["BILLING-SVC", "EMAIL-SVC"]
}
```

This refresh keeps the normal graph result panel and highlighting consistent with
the chat-driven action.

## 25. Graph Rendering And Result Panels

Graph workspace state:

```text
frontend/src/hooks/useGraphWorkspace.js
```

Important functions:

```js
buildGraphHighlightSets()
buildGraphLookups()
buildGraphElements()
buildStylesheet()
inspectNode()
inspectEdge()
fitGraphAction()
```

Supporting files:

```text
frontend/src/graph/viewState.js
frontend/src/graph/elements.js
frontend/src/graph/inspection.js
frontend/src/graph/layout.js
frontend/src/graph/stylesheet.js
frontend/src/graph/theme.js
```

Visual components:

```text
frontend/src/components/GraphPanel.jsx
frontend/src/components/ResultsPanel.jsx
frontend/src/components/chat/ChatPanel.jsx
```

The UI then shows:

```text
GraphPanel      -> Cytoscape graph with selected/highlighted nodes
ResultsPanel    -> selected node/edge telemetry and query result list
ChatPanel       -> assistant answer, tool trace, data, explanation, verifier status, follow-ups
DashboardShell  -> graph totals and selected system in the header
```

## 26. CSV Import Workflow

CSV import route:

```text
/import
```

Frontend files:

```text
frontend/src/components/ImportWorkspace.jsx
frontend/src/hooks/useCsvImport.js
frontend/src/api/graphApi.js
```

Main frontend functions:

```js
useCsvImport()
handleCsvFileChange()
handlePreviewImport()
handleApplyImport()
handleApplyEditedImport()
submitCsvImport()
```

Frontend API function:

```js
importDependenciesCsv(payload)
```

HTTP endpoint:

```http
POST /api/import/csv
```

Backend files:

```text
backend/app/api/import_routes.py
backend/app/services/csv_import_service.py
```

Important backend functions:

```py
import_csv()
_read_import_payload()
CsvImportService.import_dependencies()
CsvImportService.persist_valid_rows()
GraphService.upsert_dependency_row()
Neo4jGraphRepository.upsert_dependency_row()
```

The import flow supports two modes:

```text
apply: false -> preview and validate rows only
apply: true  -> persist valid rows to Neo4j
```

After a successful apply, `useCsvImport()` calls `refreshAll()`, which comes from
`useGraphWorkspace()`, so the graph reloads from Neo4j.

## 27. Instruction Locations

Main instruction files:

```text
backend/app/services/ai_agent/constants.py
backend/app/services/graph_chat/constants.py
backend/app/services/constants.py
```

What they contain:

```text
ai_agent/constants.py
  INVESTIGATION_AGENT_PROMPT
  AGENT_MAX_STEPS

graph_chat/constants.py
  GRAPH_INTENT_CLASSIFIER_INSTRUCTIONS
  DEFAULT_FOLLOW_UPS
  fallback contexts
  verification policy constants

services/constants.py
  graph explanation instructions
  tool-result explanation instructions
  product fallback instructions
  answer verifier instructions
  candidate reranking instructions
```

Prompt builders still live near the code that uses them, but they import static
instruction text from these constants files.

## 28. Complete Prompt Flow Summary

For a prompt such as:

```text
What systems are affected by PAYMENTS-SVC?
```

the sequence is:

```text
frontend/src/App.jsx
-> /graph route renders GraphWorkspace
-> frontend/src/components/chat/ChatPanel.jsx
-> handleSubmit()
-> frontend/src/hooks/useGraphChat.js
-> runGraphChat()
-> frontend/src/api/aiApi.js
-> queryGraph()
-> frontend/src/api/fetchJson.js
-> POST /api/ai/query-graph
-> backend/app/api/graph_ai_routes.py
-> query_graph()
-> backend/app/services/graph_chat_service.py
-> GraphChatService from graph_chat/chat_service.py
-> answer_graph_query()
-> DestructiveGraphRequestPolicy.detect()
-> GraphToolRoutingPolicy.has_graph_intent()
-> LangGraphInvestigationAgentRunner.run()
-> ai_agent/runner.py model/tool loop
-> ai_agent/tool_execution_guard.py validates selected tool
-> ai_agent/tool_providers.py listAffectedSystems tool
-> GraphService.list_affected_systems()
-> Neo4jGraphRepository.list_affected_systems()
-> graph_queries.py GET_AFFECTED_QUERY
-> Neo4j returns rows
-> repository returns list[str]
-> tool trace and evidence are recorded
-> agent returns final answer dict
-> GraphToolExplanationBuilder may add explanation
-> GraphAnswerVerifier may verify answer
-> FastAPI returns JSON
-> useGraphChat stores chat result/history
-> useGraphWorkspace.applyChatGraphAction()
-> buildChatGraphAction()
-> selected/queryMode update
-> useGraphData() triggers GET /api/graph/affected/{systemId}
-> GraphPanel, ResultsPanel, ChatPanel rerender
```
