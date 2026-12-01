# Agent design: LangGraph, tools, ReAct, reasoning, and verification

[Interview index](README.md)

This guide consolidates the original agent study material and the newer interview explanations. The detailed model/database call trace is in the [Graph Chat API scenario](api-design-and-request-flows.md#path-2-graph-chat-session-and-memory-api); this guide explains the concepts, choices, authority boundaries, and workflow.

## Application design

The current workflow has one bounded tool agent with separate writing and
verification roles. `AI_AGENT` chooses tools, `AI_MODEL_NAME` writes without
tools, and `AI_VERIFIER_MODEL` verifies. The named model is configuration: Kimi
is a historical/example tool-agent assignment, not an architectural dependency.
Company models use provider-neutral OpenAI-compatible clients; local provider
code must not be copied into the company checkout.

Documented/historical knowledge questions use the shared `searchKnowledge`
contract over documents and eligible active memories. Direct
`searchUploadedEvidence` remains document-only; `recallLongTermMemory` retains
its governed Postgres/pgvector path. `getEvidenceContext` can expand a retrieved
child from Postgres. The LangGraph/backend guards own required evidence tools,
scope, argument validation and budgets, so tool choice is not unrestricted.

OpenSearch returns candidates, Postgres validates current evidence/citations,
and the model reasons over those results. Content processing changes passage quality and the operator refresh command updates stored sources; neither grants chat write
authority. The offline [RAG evaluator](rag-evaluator.md) tests document retrieval,
not this agent loop or its final answer. Its optional AI judge is separate from
the live answer verifier even when both use the verifier model role.

Supervisor/specialist subgraphs and live telemetry/discovery remain future work.
The detailed extended scenarios below should be explained with that distinction.

## How follow-up retrieval and evidence coverage work today

Two decisions must stay separate. The company [session-context selector](../../company-context/company_code/backend/app/services/graph_chat/follow_up.py)
uses a model to decide whether to load bounded prior conversation before routing.
The local [retrieval helper](../../backend/app/services/ai_agent/conversation_retrieval.py)
uses already supplied history to prepare search hints. The latter is deterministic;
it is not a general model-powered question rewriter or a substitute for the selector.

For an explicit follow-up such as "How was it resolved?", the helper looks at
at most six recent turns, selects the nearest earlier user question, and adds
up to five last-result system hints. Prior assistant assertions do not become
query facts. Explicit topic-change wording keeps the new question independent.
The final retrieval query is bounded to 2,000 characters. No previous scope,
source, lifecycle, or date filter is silently copied.

Request preparation places this in `retrievalContext` while keeping `question`
authoritative for writing, system-reference guards, and verification. Required
`searchKnowledge` uses the derived query. A document/shared search that repeats
the original question receives the same substitution; a different query explicitly
chosen by the agent is preserved. Actual arguments are recorded in `toolTrace`.

The draft may also contain an `evidenceSufficiency` object:

```json
{
  "sufficient": false,
  "answeredParts": [
    {"part": "Documented recovery steps", "source": "document", "evidenceSteps": [1]}
  ],
  "missingParts": ["Current downstream impact"],
  "nextTools": [
    {"tool": "listAffectedSystems", "args": {"systemId": "PAYMENT-API"},
     "reason": "Check the current dependency graph"}
  ]
}
```

This object is a proposed assessment, not proof. [Backend validation](../../backend/app/services/ai_agent/evidence_sufficiency.py)
checks that cited step numbers succeeded and used the claimed source category.
Shared search must actually contain document or memory hits for that category.
An empty document search, failed lookup, capability description, or system
resolution alone cannot establish the requested factual coverage. Rejected parts
become missing parts; execution failures remain separate from successful empty results.

At most one follow-up lookup is proposed per assessment and two are scheduled
per run. They must be registered read-only tools, pass normal argument and
scope guards, avoid an identical earlier call, and leave room under the global
ten-tool-step budget. The writer receives remaining gaps; the verifier retains
its three-pass limit and may still reject unsupported answers. Coverage checks
validate provenance, not semantic entailment or guaranteed question completeness.
Omitted assessments are marked `not_provided`, not sufficient; malformed ones
are incomplete. Claim-level grounding remains future work.

This recovery is implemented inside the existing nodes, without a new supervisor
or parallel specialist graph. Inspect `orchestrationTrace` for coverage decisions,
`toolTrace` for actual lookups, and the [scripted regression tests](../../backend/tests/test_conversational_retrieval.py)
for guards. The [retrieval evaluator](rag-evaluator.md#testing-conversational-retrieval-and-coverage-separately)
does not execute this loop; live follow-up quality needs separate acceptance.

## Repository code walkthrough: tools, state, and graph edges

These examples come from the current local repository. They illustrate the implementation behind the concepts; the broader completed-architecture interview scenario continues below. Each block retains the original code, with surrounding setup omitted where indicated.

### 1. Define a typed tool and connect it to a backend service

A tool has an input contract, an implementation, and a public name/description that tells the model when to use it.

Source: [backend/app/services/ai_agent/tools/dependency_graph_schemas.py](../../backend/app/services/ai_agent/tools/dependency_graph_schemas.py). Excerpt from the surrounding class or function.

```python
class SystemIdArgs(BaseModel):
    """Encapsulates system id args behavior."""
    systemId: str
```

Source: [backend/app/services/ai_agent/tools/dependency_graph.py](../../backend/app/services/ai_agent/tools/dependency_graph.py). Excerpt from the surrounding class or function.

```python
def get_system_by_id(systemId: str) -> dict[str, Any] | None:
    """Return system by id."""
    context = get_context()
    return context.graph_service.get_system_by_id(systemId.strip())
```

Source: [backend/app/services/ai_agent/tools/dependency_graph.py](../../backend/app/services/ai_agent/tools/dependency_graph.py). Excerpt from the surrounding class or function.

```python
make_tool(
    get_system_by_id,
    name="getSystemById",
    description="Get system identity by resolved systemId: canonical name and systemType. Does not expose ownership, procedures or live health. For facts outside these fields, consider documents or other registered sources.",
    args_schema=SystemIdArgs,
),
```

Source: [backend/app/services/ai_agent/tools/tool_provider_base.py](../../backend/app/services/ai_agent/tools/tool_provider_base.py). Excerpt from the surrounding class or function.

```python
kwargs = {"name": name, "description": description}
if args_schema is not None:
    kwargs["args_schema"] = args_schema
return StructuredTool.from_function(function, **kwargs)
```

`SystemIdArgs` is the Pydantic input schema: the caller supplies a `systemId` string. The nested function obtains the active investigation context and delegates to `graph_service`. Registration gives that function the model-facing name `getSystemById`, a description, and its schema. The provider's `make_tool` helper calls `make_structured_tool`, which creates the LangChain `StructuredTool` shown above.

The model selects a capability and its arguments. Services and repositories own the database operation. A typed schema checks input shape; the execution guard and domain services enforce which operations and values are permitted.

### Shared state, Pydantic validation, and routing: three different jobs

Think of the investigation as several workers updating the same investigation
folder. The folder contains the question, collected evidence, source references,
tool history, draft answer, reviewer feedback, and remaining execution budget.
Each node reads what it needs and returns updates for the next stage.

In the current implementation, these responsibilities are separate:

| Mechanism | Intuitive role | Implementation responsibility |
| --- | --- | --- |
| Python `TypedDict` | Describes how the shared folder is organised | `AgentState` declares the expected state fields and types for static checking; it does not validate values at runtime. |
| Pydantic `BaseModel` | Checks forms submitted at defined boundaries | API request models, tool argument schemas, and `AgentFinalAnswer` validate data when it is parsed or instantiated through those models. |
| Conditional routing functions | Decide who works on the folder next | Read state values and execution limits, then select a transition registered in LangGraph. |

The shared state itself is **not a Pydantic model**. Both `AgentState` and
`AgentFinalAnswer` are defined in
[workflow_state.py](../../backend/app/services/ai_agent/workflow_state.py),
but only the latter inherits from Pydantic's `BaseModel`.
The workflow is constructed with `StateGraph(AgentState)`.

Pydantic is primarily a data modelling and runtime validation library here.
For example, the document-search tool declares the following fields in
[SearchEvidenceArgs](../../backend/app/services/ai_agent/tools/evidence_search.py)
(other fields omitted):

```python
class SearchEvidenceArgs(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    systemIds: list[str] = Field(default_factory=list)
    limit: int = Field(default=5, ge=1, le=10)
```

This requires a nonempty query, declares a list of string system IDs, and
restricts the result limit to 1-10. Depending on the field and configuration,
Pydantic can also convert compatible inputs, such as `"5"` into integer `5`.
It checks structure and declared constraints, not factual correctness: a
well-formed system ID can still be unknown, and a valid query can still be
irrelevant. Backend guards and services enforce domain rules and scope;
evidence checks assess whether results support the answer. A schema also does
not automatically validate every dictionary passed between nodes.

#### Why keep TypedDict for workflow state?

`AgentState` uses `total=False`, so its fields may be absent while different
nodes build up the investigation. Dictionary-shaped partial updates fit this
workflow. `TypedDict` supports static checking but does not enforce field types
or required values at runtime. Several current fields are `dict[str, Any]`, so
even static checking has limited visibility into their contents.

A Pydantic state model could add runtime validation, defaults, and constraints,
but would require careful treatment of partial state and existing dictionary
access. Validation also has a runtime cost. Replacing the outer state model
alone would not meaningfully validate the contents of fields still typed as
`Any`. For this project, keep `TypedDict` for orchestration and strengthen
nested types and boundary validation where failures matter. If state-shape
errors become frequent, prototype a Pydantic state against the installed
LangGraph version and test node updates, routing, and fallback behavior.

#### What does Pydantic do beyond type checking?

Pydantic validates data when a model is constructed or explicitly validated;
an annotation by itself does not validate every subsequent assignment. Depending
on configuration, it can parse compatible values (such as `"5"` to `5`),
apply defaults, validate nested structures and declared constraints, generate
JSON Schema for tool contracts, and serialize models to dictionaries or JSON.
Strict configuration can reject coercion.

For example, `AgentFinalAnswer` defines defaults for its answer fields, and
tool argument models describe inputs for structured tools. A field description
is documentation, not a constraint: `AgentFinalAnswer.status` is a `str`, so
the description listing `ok`, `needs_clarification`, and `unsupported` does
not enforce those values. A `Literal` or validator would be needed to do that.
Pydantic validation does not replace backend authorization, domain checks, or
verification that evidence supports a claim.

Routing is a separate step. The model proposes an action, node code updates the
state, and Python routing functions inspect it. For example:

```text
agent status = tool_call
    -> tools validate and execute the requested operation
    -> return to the agent to assess the observation, if limits permit

agent status = answer_draft
    -> reasoning writes the answer
    -> verifier checks eligible answers

verifier requests more evidence, with execution and review budget remaining
    -> return to the agent

approved or revised answer
    -> completion path
```

These are simplified transitions; guards and grounding checks can finish or
reject a run through other registered paths. Neither the state schema nor
Pydantic independently chooses the next node. The actual transitions are in
[edges.py](../../backend/app/services/ai_agent/langgraph_workflow/edges.py).

Interview-ready explanation:

> The nodes share an investigation state containing the question, evidence,
> tool history, draft answer, and review results. Each node updates that state,
> and conditional routing functions inspect it to decide the next step. I use
> TypedDict to describe the shared state and Pydantic to define and validate
> structured API payloads, tool arguments, and the final-answer model. For
> example, Pydantic checks that a document-search request has a nonempty query
> and a result limit within the allowed range, while backend services enforce
> domain rules. The shared state carries the context, validation checks the
> submitted data, and routing controls the workflow.

### 2. Create nodes and connect the investigation workflow

Source: [backend/app/services/ai_agent/langgraph_workflow/workflow.py](../../backend/app/services/ai_agent/langgraph_workflow/workflow.py). Excerpt from the surrounding class or function.

```python
workflow = StateGraph(AgentState)
# LangGraph owns the agent/tools loop; backend services own validation and response shape.
workflow.add_node("prepare_request", self._prepare_request_node)
workflow.add_node("ai_agent", self._ai_agent_node)
workflow.add_node("tools", self._tools_node)
workflow.add_node("reasoning", self._reasoning_node)
workflow.add_node("verifier", self._verifier_node)
workflow.add_node("normalize_evidence", self._normalize_evidence_node)
workflow.add_node("finalize", self._finalize_node)
workflow.add_node("unsupported", self._unsupported_node)
workflow.set_entry_point("prepare_request")
workflow.add_conditional_edges("prepare_request", self._should_start_with_evidence,
                               {"tools": "tools", "ai_agent": "ai_agent"})
workflow.add_conditional_edges(
    "ai_agent",
    self._should_continue_after_ai_agent,
    {
        "tools": "tools",
        "reasoning": "reasoning",
        "finalize": "normalize_evidence",
        "unsupported": "unsupported",
    },
)
workflow.add_conditional_edges(
    "tools",
    self._should_continue_after_tools,
    {
        "ai_agent": "ai_agent",
        "finalize": "normalize_evidence",
        "unsupported": "unsupported",
    },
)
workflow.add_conditional_edges(
    "reasoning",
    self._should_continue_after_reasoning,
    {"verifier": "verifier", "finalize": "normalize_evidence", "unsupported": "unsupported"},
)
workflow.add_conditional_edges(
    "verifier",
    self._should_continue_after_verifier,
    {"ai_agent": "ai_agent", "finalize": "normalize_evidence", "unsupported": "unsupported"},
)
workflow.add_edge("normalize_evidence", "finalize")
workflow.add_edge("finalize", END)
workflow.add_edge("unsupported", END)
return workflow.compile()
```

`StateGraph(AgentState)` defines the shared state contract. `add_node` registers a named Python handler; `set_entry_point` picks the first handler. A node performs work and returns updated state. A fixed `add_edge` always selects the same next node; `add_conditional_edges` calls a routing function and maps its returned label to a node.

The agent can request `tools`, pass an answer draft to `reasoning`, or stop safely. Tools normally loop back to the agent so it can observe results and choose the next action. The reasoning node writes the answer; the verifier can request another evidence pass. The routing label `finalize` first maps to `normalize_evidence`, which prepares evidence before the actual `finalize` node. `END` terminates execution, and `compile()` produces the runnable workflow.

These edges represent **workflow transitions**, separate from the Neo4j `AFFECTS` relationships that represent service dependencies.

### How the AI agent, structured output, conditional edges, and loops fit together

**The AI agent is itself a node.** More precisely, `ai_agent` is a Python
handler that calls the configured `AI_AGENT` model, such as Kimi. A node is a
unit of work, not necessarily a model: `tools` executes backend functions,
while `reasoning` and `verifier` call their separately configured model roles.

The agent receives the question, investigation context, evidence, and available
tool descriptions and argument schemas. It returns structured output using an
expected action format. The format defines the structure; the model chooses
the action and values. For example, after resolving the system reference:

```json
{
  "type": "tool_call",
  "tool": "listAffectedSystems",
  "args": {"systemId": "SYS-A"},
  "reason": "Find the systems potentially affected by this failure."
}
```

The [agent node](../../backend/app/services/ai_agent/langgraph_workflow/nodes.py)
parses the model response, stores it in `nextAction`, and sets
`status = "tool_call"`. It then returns. The conditional-edge function reads
that status and returns `"tools"`. For an accepted answer draft, the node sets
`status = "answer_draft"`, and the edge routes to `reasoning`. Backend
evidence-sufficiency checks can schedule another lookup before allowing that
draft to reach the writer. Malformed or unsupported output is not permission
to execute an arbitrary action.

**The conditional edge does not call Kimi in this implementation.** The model
makes the semantic decision inside the node; the edge maps the resulting state
to an allowed next node. AI therefore influences the path, while Python owns
the permitted transitions, tool validation, and stopping limits. A model could
be called inside a routing function, but that would be a different design.
Here, asking another model to choose `tools` versus `reasoning` would usually
repeat the decision already expressed by the agent's structured output. A
separate model-powered routing node can be useful when another semantic
classification is needed, while keeping its call visible in the workflow.

The `tools` node looks up the requested name in `tool_map`, applies execution
guards, and invokes the registered LangChain `StructuredTool` with
`tool.invoke(args)`. The tool validates its argument schema and delegates to
backend services and repositories. The model requests the operation; backend
code executes it and records the result. See the tool execution walkthrough
below for the implementation.

**The investigation loop runs between nodes, not inside one long-running
agent node.** Each node completes and returns state before LangGraph follows
the next edge:

```text
ai_agent -> tools -> ai_agent -> tools -> ai_agent
                                            |
                                  accepted draft ready
                                            v
                                        reasoning
                                            |
                                            v
                                         verifier
                         more evidence /           \ approved or revised
                                     v             v
                                  ai_agent    normalize_evidence
                                                   |
                                                   v
                                                finalize -> END
```

At the phase level, the workflow keeps investigating before moving on to
answer writing. Technically, it takes edges throughout that phase, and each
return to `ai_agent` calls the model again with accumulated context. If the
verifier returns `needs_more_evidence`, it stores the evidence requests and
routes back to the agent only when the tool and review budgets permit another
round. This continues the same investigation rather than restarting with an
empty state. The agent's pre-writing sufficiency check can also request the
bounded additional lookups described above. Missing evidence does not guarantee
another successful lookup or an eventual complete answer; exhausted or unsafe
paths terminate through `unsupported` and applicable fallback handling.

**Interview answer:** "My AI agent is a LangGraph node that returns a structured
action. Python converts that output into state, and conditional edges select
the next allowed node. Tool requests go through a guarded execution node and
then back to the agent with results. Once a draft is ready, the workflow moves
to writing and verification; the verifier can reopen evidence gathering within
fixed budgets."

### 3. Route using explicit state and bound the tool loop

Source: [backend/app/services/ai_agent/langgraph_workflow/edges.py](../../backend/app/services/ai_agent/langgraph_workflow/edges.py). Excerpt from the surrounding class or function.

```python
def _should_continue_after_ai_agent(self, state: AgentState) -> str:
    """Route an AI agent action to tools, reasoning, or a safe terminal state."""
    status = state.get("status")
    if status == "tool_call":
        return "tools"
    if status == "answer_draft":
        return "reasoning"
    if status == "final_answer":
        return "finalize"
    return "unsupported"
```

Source: [backend/app/services/ai_agent/langgraph_workflow/edges.py](../../backend/app/services/ai_agent/langgraph_workflow/edges.py). Excerpt from the surrounding class or function.

```python
def _should_continue_after_tools(self, state: AgentState) -> str:
    """Internal helper for should continue after tools."""
    if state.get("status") == "unsupported":
        return "unsupported"
    if state.get("status") == "final_answer":
        return "finalize"
    if int(state.get("stepCount") or 0) >= int(state.get("maxSteps") or AGENT_MAX_STEPS):
        return "unsupported"
    return "ai_agent"
```

The agent writes a structured `status`; Python code decides what that status permits next. `tool_call` routes to execution, `answer_draft` routes to the writer, and an unrecognized status routes to `unsupported`. After a tool runs, `stepCount` and `maxSteps` prevent an endless loop. The verifier has a separate review-cycle limit.

`AgentState` also carries `question`, `retrievalContext`, `evidenceSufficiency`,
`sufficiencyLookupCount`, `evidence`, `references`, `toolTrace`, `nextAction`, and `verification` (see [workflow_state.py](../../backend/app/services/ai_agent/workflow_state.py)). This lets a multi-step investigation use earlier observations and retain an audit trail.

### 4. Validate a requested action before invoking its tool

Source: [backend/app/services/ai_agent/langgraph_workflow/nodes.py](../../backend/app/services/ai_agent/langgraph_workflow/nodes.py). Excerpt from the surrounding class or function.

```python
action = state.get("nextAction") or {}
tool_name = str(action.get("tool") or "").strip()
tool = self.tool_map.get(tool_name)
args = action.get("args") if isinstance(action.get("args"), dict) else {}
args = retrieval_tool_args(tool_name, args, str(state.get("question") or ""), state.get("retrievalContext") or {})
args = self._ground_incident_system_reference(context, tool_name, args)
reason = str(action.get("reason") or "Selected by LangGraph tool loop.").strip()

decision = self.execution_guard.validate(tool_name, tool, args)
source = self._tool_trace_source(tool_name, decision.metadata)
```

The tool node looks up the requested name in the registered `tool_map`, extracts structured arguments, grounds the system reference, and asks the execution guard whether the action is allowed. The omitted rejection branch records an error and returns an unsupported state. Later checks reject stale system IDs and avoid repeating successful graph calls; only then does the node run `tool.invoke(args)` and record the result.

**How to explain it in an interview:** "I define typed backend tools, register them with LangChain, and use LangGraph nodes and conditional edges to coordinate selection, execution, writing, and verification. The model proposes the next action; backend code validates it, records evidence, and enforces stopping limits."

## Contents

- [Application design](#application-design)

- [How follow-up retrieval and evidence coverage work today](#how-follow-up-retrieval-and-evidence-coverage-work-today)
- [Repository code walkthrough: tools, state, and graph edges](#repository-code-walkthrough-tools-state-and-graph-edges)
- [Interview lens: explain the design before the implementation](#interview-lens-explain-the-design-before-the-implementation)
- [What “agentic workflow” means here](#what-agentic-workflow-means-here)
- [Why LangGraph](#why-langgraph)
- [ReAct: reason, act, observe, repeat](#react-reason-act-observe-repeat)
- [Why tool use is better than generated queries](#why-tool-use-is-better-than-generated-queries)
- [Why the agent has graph tools, evidence-RAG tools, and memory tools](#why-the-agent-has-graph-tools-evidence-rag-tools-and-memory-tools)
- [Why use separate routing-agent, reasoning, and verifier roles](#why-use-separate-routing-agent-reasoning-and-verifier-roles)
- [Why this workflow fits a dependency platform](#why-this-workflow-fits-a-dependency-platform)
- [Interview-ready explanations and glossary](#interview-ready-explanations-and-glossary)
- [Continue reading](#continue-reading)

## Interview lens: explain the design before the implementation

When an interviewer asks about an agent, lead with the problem it solves rather than a framework name:

> An agentic workflow is a controlled way for an AI system to turn a question into an evidence-gathering process. Instead of guessing from one prompt, it can choose a small number of safe, typed tools, observe their results, and answer only after it has enough evidence.

That definition communicates four important ideas:

1. **Autonomy is bounded.** The model chooses the next approved action; it does not receive unrestricted database, infrastructure, or command access.
2. **Tools create grounding.** A good answer is assembled from authoritative observations, not merely generated from model memory.
3. **State makes investigations coherent.** The workflow remembers what has already been resolved, retrieved, and verified so it does not start over at every step.
4. **Stopping is a decision too.** The agent must know when it has enough evidence, when to ask a clarifying question, and when to say that the evidence is insufficient.

This is a useful distinction in interviews: an *LLM application* may generate text; an *agentic system* manages a bounded cycle of deciding, acting, observing, and validating.

## What “agentic workflow” means here

An agentic workflow does not mean giving a model unrestricted access to systems. It means the model can decide which approved step to take next in order to answer a question.

A basic chat completion receives a prompt and returns text. That works for general explanation, but it is weak for operational questions because the answer may require several observations: identify the system, traverse the graph, search evidence, check memory, and explain gaps.

An agent instead follows a controlled loop:

```text
understand question
-> decide what evidence is needed
-> call an approved tool
-> observe the structured result
-> decide whether another tool is necessary
-> produce an answer only when evidence is sufficient
```

The model chooses from a small menu. Backend code defines what every tool can do, validates its input, and executes the real query. The model never writes arbitrary Cypher, SQL, PromQL, search queries, or commands.

## Why LangGraph

LangGraph is a framework for modeling multi-step AI work as a stateful graph. Each node has a clear responsibility, and edges decide what happens next.

This is useful here because an investigation is not a fixed linear script. A simple question may need only one graph lookup. An ambiguous question may need system resolution first. A question about an uploaded report may need evidence search. A verifier may discover that the answer lacks support and request one additional evidence step.

LangGraph provides three useful qualities:

1. **State**: the workflow carries the question, resolved system IDs, tool outputs, citations, session context, answer draft, and verification result in one visible investigation state.
2. **Controlled branching**: the workflow can route to a tool, reasoning, clarification, or safe fallback based on structured conditions.
3. **Bounded loops**: an agent can use tools iteratively without running forever or repeatedly calling expensive services.

The conceptual workflow is:

```text
prepare request
-> agent chooses a tool or proposes an evidence-grounded draft
-> tool execution
-> agent decides whether more evidence is needed
-> reasoning model writes the operator answer
-> verifier approves, revises, or asks for one more bounded evidence pass
-> final answer with evidence and limitations
```

### The AI_AGENT routing agent: how the loop is coordinated

It is useful to describe AI_AGENT as the
**routing and evidence-planning agent**, not as an unrestricted fourth agent
with its own database access. The graph, RAG, and memory capabilities are
approved tool families inside one LangGraph workflow; AI_AGENT decides which of
those tools should be requested next.

AI_AGENT receives the user question together with the current workflow state: the
available tool schemas, evidence already collected, tool trace, session
context, unresolved gaps, and any additional-evidence request from the
verifier. It must return one structured action rather than arbitrary control
flow:

```text
tool call
  -> name one approved tool and provide typed arguments

answer draft
  -> propose coverage and an answer brief; backend checks coverage before writing

clarification or unsupported result
  -> stop safely when the request cannot be answered with permitted evidence
```

The complete routed flow is:

```text
user question
-> LangGraph prepares state and applies any deterministic evidence-first rule
-> AI_AGENT routing agent reads the question, available tools, and current evidence
-> AI_AGENT requests the smallest useful next tool
-> backend guard validates the tool name and structured arguments
-> backend service executes the database or retrieval operation
-> structured observation and tool trace are added to state
-> LangGraph routes back to AI_AGENT
-> AI_AGENT sees what has already been tried and chooses:
   - another approved tool for a remaining evidence gap;
   - an evidence-grounded answer draft;
   - clarification or a safe unsupported result
-> backend-required checks prevent premature completion when a system still
   needs resolution, current graph evidence is missing, or required evidence
   and memory retrieval have not happened
-> bounded sufficiency recovery can request a missing source, or preserve explicit gaps
-> reasoning model turns the supported evidence and remaining gaps into operator-facing text
-> verifier compares the claims with authoritative tool results
-> if approved or safely revised: normalize evidence and finalize
-> if specific evidence is missing: route the request back to AI_AGENT for one
   bounded repair loop, then reason and verify again
-> if the tool or review budget is exhausted: return a safe fallback
```

AI_AGENT improves the agent loop in several ways:

1. **Adaptive routing:** a graph-only question does not have to follow the same
   fixed sequence as a runbook, memory, or combined incident question.
2. **Feedback-aware planning:** every tool result returns to the router, so the
   next choice is based on actual observations rather than the original prompt
   alone.
3. **Less unnecessary fan-out:** the router can choose the smallest tool that
   closes the next evidence gap instead of querying every source.
4. **Separation of responsibilities:** AI_AGENT concentrates on tool selection and
   evidence coverage; the reasoning model concentrates on clear writing; the
   verifier concentrates on grounding.
5. **Targeted repair:** when verification finds one unsupported claim, AI_AGENT
   receives that precise evidence request instead of restarting the entire
   investigation.
6. **Bounded safety and auditability:** AI_AGENT may propose actions, but backend
   code validates and executes them. Step limits, review limits, tool traces,
   and safe terminal states keep the loop controlled.

For interview accuracy, do not describe this as four independent autonomous
agents. The graph-chat workflow has three text-model roles: the AI_AGENT
routing/evidence-planning role, the answer-writing reasoning role, and the
verifier role. Embeddings and graph, RAG, or memory tools are supporting
capabilities, not additional decision-making agents.

## ReAct: reason, act, observe, repeat

ReAct is short for “Reason and Act.” In practical terms, the model alternates between deciding what it needs and observing the result of an approved action.

For example:

```text
User: “Checkout is failing. What is affected, what should I check, and have we seen this pattern before?”

Agent reasoning: “I need the exact checkout system first.”
Action: graph tool resolves the system reference.
Observation: system ID is CHECKOUT-SVC.

Agent reasoning: “Now I need its downstream impact.”
Action: graph tool retrieves the downstream graph.
Observation: payment gateway and order service are downstream.

Agent reasoning: “The graph tells me what may be affected, but not the operating procedure or cause.”
Action: evidence-RAG database tool searches runbooks, uploaded reports, and incident evidence for CHECKOUT-SVC and the failure symptom.
Observation: a cited runbook section recommends checking Payment API timeout rate and the checkout connection-pool setting.

Agent reasoning: “The user also asked whether this happened before. I need reviewed historical context.”
Action: long-term-memory database tool retrieves approved failure patterns related to CHECKOUT-SVC and Payment API timeouts.
Observation: a previous incident describes a similar timeout pattern after a deployment, but it is historical evidence only.

Agent reasoning: “I now have graph facts, cited procedure evidence, and a relevant historical lesson.”
Action: build an evidence brief for the reasoning model.
Observation: the brief keeps current graph impact, document evidence, and historical memory in separate fields.

Reasoning model: “Write a clear answer that labels the downstream impact as graph-derived, cites the runbook, and presents the old incident as a pattern to investigate rather than a confirmed current cause.”
Action: generate the answer draft.

Verifier: “Check that every impact claim comes from the graph, every procedural claim has a citation, and the historical memory is not stated as the current root cause.”
Action: approve, revise, request one more bounded lookup, or return an evidence gap.
```

The purpose of this loop is not to expose private chain-of-thought. The purpose is to make the *actions* inspectable: which graph or database tool was selected, what type of evidence it returned, and why the final answer can distinguish current impact, documented procedure, and historical context.

### The decision policy behind a useful agent loop

ReAct is not valuable merely because it repeats. It is valuable because every cycle reduces a specific uncertainty.

| If the question is missing... | The agent should seek... | Example tool family | What it should not infer |
| --- | --- | --- | --- |
| Entity identity | The canonical system, document, or incident | Resolution / graph tool | That a loosely matching name is definitely the intended system |
| Structural impact | Upstream or downstream relationships | Graph traversal tool | That a related document proves a live dependency path |
| Procedure or explanation | Source-backed operational knowledge | Evidence-RAG tool | That the runbook proves the current root cause |
| Historical context | Reviewed prior lessons | Long-term-memory tool | That a prior incident is happening again now |
| Live state | A bounded time-windowed signal | Telemetry tool | That static documentation describes the current condition |

An interview-quality way to describe this is: **the agent plans for missing evidence, not for more text.** It chooses the tool whose output can close the most important gap in the answer.

### Bounded autonomy, evidence sufficiency, and graceful stopping

An agent needs explicit stopping rules. Without them, it can repeatedly retrieve similar material, grow latency and cost, and still become no more certain. A robust workflow sets a maximum number of tool rounds, a time or cost budget, and a clear evidence-sufficiency check. The current implementation enforces tool
and review counts plus the coverage recovery described above; a uniform end-to-end
time/cost budget is a production improvement, not established by those counts.

For example, the workflow can stop when it has a resolved entity, a graph result for impact, and cited evidence for any procedural claim. It can make one extra retrieval pass when the verifier identifies a specific gap. If the gap remains, it should return the useful partial result plus an explicit limitation: *“The dependency path is confirmed, but the available evidence does not establish the cause.”*

This is safer than treating every question as something the model must answer completely. In operational systems, a transparent no-answer or partial answer is often the correct outcome.

## Why tool use is better than generated queries

Natural language is flexible; database queries are powerful. Allowing a model to translate one directly into the other creates a risky and hard-to-audit execution path.

The platform instead defines tools such as:

- resolve a system reference;
- retrieve downstream impact;
- retrieve upstream root-cause candidates;
- search uploaded evidence;
- recall reviewed long-term memory.

Each tool accepts structured parameters. The backend checks the parameters, constructs the database query, applies limits, and returns a bounded result. This supports safety, predictable costs, stable tests, and authorization rules.

## Why the agent has graph tools, evidence-RAG tools, and memory tools

The assistant needs several kinds of tools because no one database can answer every part of an operational question correctly. Giving it only graph tools would make it good at topology but unable to explain a runbook or prior incident. Giving it only document retrieval would make it good at finding text but unable to calculate current blast radius. Giving it only memory would make it prone to treating old lessons as current facts.

The tools complement one another.

| Tool family | What the agent asks for | Why it improves the answer | Authority boundary |
| --- | --- | --- | --- |
| Graph tools | System resolution, downstream impact, upstream candidates, relationships | Grounds the answer in the current dependency topology and turns a vague service name into stable IDs | Graph results are authoritative for current dependency structure |
| Evidence-RAG tools | Relevant runbook sections, uploaded reports, incident evidence, deployment notes, and bounded operational summaries | Adds the explanation that topology alone cannot provide: procedures, symptoms, known changes, and cited source material | Evidence supports document and historical claims; it does not prove live health by itself |
| Long-term-memory tools | Reviewed failure patterns, prior resolutions, and reusable investigation summaries | Lets the agent recognize useful historical context without forcing the user to rediscover past lessons | Memory is advisory historical knowledge, never proof of current state |
| Session-context tools | Recent question context, selected systems, user preferences, and prior tool results | Makes follow-up questions coherent without repeatedly asking the user to restate the investigation | Session context is convenience state, not operational evidence |
| Observability tools (roadmap) | Bounded log, metric, alert, incident, and deployment evidence | Adds direct evidence about what is happening now through Prometheus, Loki, and related systems | Current telemetry is authoritative for the observed time window, with source status and limits shown |

Think of the agent as an investigator assembling an evidence packet. The graph gives it a map. RAG gives it the documents. Long-term memory gives it past lessons. Live telemetry gives it present symptoms. The reasoning model then turns that packet into an explanation, while the verifier makes sure the final answer did not confuse one type of evidence with another.

### How the AI_AGENT routing agent chooses the right tool

AI_AGENT should request the smallest number of tools needed to answer the question safely. It does not search every database for every prompt, and the list below is a routing policy rather than a fixed pipeline. After every structured observation, LangGraph returns the updated state to AI_AGENT so it can reassess the remaining evidence gap.

```text
Question about current impact?
-> AI_AGENT checks whether the system is resolved
-> request system resolution if needed
-> request graph traversal

Question about what a runbook or uploaded report says?
-> backend-required shared searchKnowledge gathers document and active-memory evidence
-> return a citation

Question about a similar earlier incident or previous fix?
-> AI_AGENT uses shared searchKnowledge or direct governed recall where appropriate
-> label it as historical context

Question that combines these ideas?
-> AI_AGENT chooses the next tool from the most important remaining gap
-> observe the result and route back to AI_AGENT
-> repeat only while another evidence type is necessary
-> keep their roles separate in the final answer
```

For example, consider: “Payment API has timeouts. What may be affected, and have we seen this before?”

```text
1. AI_AGENT inspects the question and state.
   Decision: Payment API must be resolved before impact can be checked.

2. System-resolution tool executes through the backend.
   Observation: returns the stable system ID for Payment API.

3. LangGraph routes the updated state back to AI_AGENT.
   Decision: request downstream graph traversal for the resolved system.

4. Graph tool executes through the backend.
   Observation: identifies the services that may be affected according to the
   current dependency topology.

5. LangGraph routes back to AI_AGENT.
   Decision: the user also asked about previous occurrences, so request a
   focused evidence-RAG search next rather than stopping.

6. Evidence-RAG tool searches incident reports or runbooks for Payment API
   timeouts.
   Observation: returns cited procedures, deployment notes, or incident facts.

7. LangGraph routes back to AI_AGENT.
   Decision: current topology and cited evidence are present, but the requested
   historical comparison still needs reviewed memory.

8. Long-term-memory tool retrieves approved failure patterns involving the same
   system or symptom.
   Observation: returns a reviewed historical lesson, such as a prior resolution.

9. LangGraph routes the combined observations back to AI_AGENT.
   Decision: the important evidence requirements are covered, so produce a
   structured evidence-grounded draft and route to the reasoning model.

10. Reasoning model writes one operator-facing answer that says:
   - which systems the current graph identifies as potentially affected;
   - what the cited evidence recommends checking;
   - which past pattern is relevant but still unproven for this incident;
   - what evidence is missing.

11. Verifier checks that historical memory was not presented as the current root
    cause and that graph claims match the traversal result.
    - If grounded, approve or safely revise and finalize.
    - If one fact is missing, send a precise evidence request back to AI_AGENT for a
      bounded repair loop.
    - If the limits are reached, return a transparent partial answer or fallback.
```

This combination improves answer quality in four ways:

1. **Coverage**: the answer can include structure, procedure, and history instead of only one view.
2. **Grounding**: every claim can point to the evidence type that supports it.
3. **Precision**: graph scope narrows document and memory search, reducing irrelevant retrieval.
4. **Honesty**: the assistant can say “the graph shows possible impact” and “the memory suggests a previous pattern” without pretending either proves the live cause.

### Why graph scoping should happen early

In a large platform, a broad search for “timeout” can return thousands of unrelated documents. Resolving a system and using the graph early narrows the search to the affected service, its neighborhood, relevant owner domain, and relevant evidence sources. This improves retrieval quality and avoids expensive blind fan-out across logs, documents, and memory.

The workflow applies the same graph-scoping rule to observability:

```text
resolve system and graph scope
-> collect only the relevant log, metric, incident, and document evidence
-> normalize partial results
-> reason and verify
```

This is why graph tools are not just a feature next to RAG. They are the structural context that makes RAG and telemetry retrieval more precise and useful.

## Why use separate routing-agent, reasoning, and verifier roles

The workflow separates three cognitive jobs so that one model is not asked to plan, investigate, write, and judge its own answer all at once. The work begins as an **agent-and-tool loop**. AI_AGENT, configured through `AI_AGENT`, repeatedly examines the current evidence, routes to the next approved tool when needed, and updates the evidence brief. The reasoning model is called once the routing agent judges that it has a ready answer; it is called again only if a verifier-requested evidence pass changes the brief.

The complete interaction is therefore a short feedback loop, not three unrelated steps:

```text
user question
-> agent identifies the most important missing evidence
-> approved tool call and structured observation
-> agent decides: gather another fact, ask for clarification, or draft an answer
-> repeat the agent-and-tool loop only while a meaningful evidence gap remains
-> ready evidence brief: graph facts, retrieved documents, memory, and gaps
-> reasoning model writes a useful, evidence-labelled draft
-> verifier compares draft claims with the evidence brief
-> approve final answer
   OR send one specific missing-evidence request back to the agent
   -> agent gathers the requested evidence, reasoning creates a revised draft, verifier checks again
   OR return a transparent partial / insufficient-evidence answer
```

The handoffs are intentional. The agent passes **evidence, not an answer** to the reasoning model. The reasoning model passes a **draft plus claim-to-evidence links** to the verifier. The verifier does not freely redo the investigation; it either accepts the draft or identifies a narrow, actionable gap for one bounded additional pass.

### The AI_AGENT agent model: router and evidence planner

The AI_AGENT agent decides which approved tool to use next. Its job is routing and coverage: make sure the workflow has the facts needed to answer. It begins with the question and the current workflow state, then asks: *What important evidence is still missing, and which permitted tool can close that gap most directly?*

For example, it may resolve a system first, traverse its dependencies next, and only then search the evidence corpus using that graph scope. It produces a structured evidence brief containing tool results, citations, source status, and unresolved questions. It should not be responsible for beautiful prose or unconstrained execution.

### How the agent decides that the evidence loop can end

The loop should end when the question’s important evidence requirements have been met, not simply because a tool has returned something. For a dependency investigation, that may mean the system reference is resolved, the relevant graph relationship has been checked, and any procedural or historical claim has a source-backed result. The agent can then form a ready evidence brief and hand it to the reasoning model.

The loop should also end safely when more retrieval is unlikely to help. Examples are an unresolved or ambiguous system name, no permitted evidence matching the question, a repeated result, or the configured tool-step/time budget being reached. In those cases, the correct outcome is a clarification request or a partial answer that states the evidence gap. This prevents the agent from retrieving indefinitely just to produce a more confident-sounding answer.

### The reasoning model: operator-facing communicator

The reasoning model receives the ready evidence brief rather than raw unrestricted tool access. Its job is to turn that packet into a clear answer: distinguish facts from hypotheses, state uncertainty, recommend sensible next checks, and attach the right citations or evidence labels. It does not decide which database query to run; it communicates from the evidence the agent gathered.

This separation is useful because it gives answer writing a deliberate boundary. The reasoning model cannot quietly gather unrelated information while writing, and it cannot turn a historical memory into current proof without that distinction being visible in the brief.

### The verifier model: grounding and quality control

The verifier compares the draft with the authoritative evidence and the workflow rules. It checks questions such as:

- Did the answer claim an affected system that the graph did not return?
- Did it state a previous incident as if it proves the current cause?
- Did it cite the uploaded document accurately?
- Is a key claim unsupported or missing a limitation?

If the draft is grounded, the verifier approves it for delivery. If not, it sends the agent a specific request such as “retrieve the parent runbook section for this procedure” or “confirm whether this claimed system is in the graph result.” The agent performs at most a bounded additional evidence pass, the reasoning model creates a revised draft from the updated brief, and the verifier checks that revised draft.

If the workflow cannot complete safely within its limits, it returns a concise fallback instead of inventing certainty. This creates a practical control loop: the agent gathers, the reasoning model explains, and the verifier ensures the explanation stays within what was actually found.

## Why this workflow fits a dependency platform

An operational assistant must balance flexibility with safety. A fully scripted workflow becomes brittle because questions vary. A fully autonomous agent becomes hard to trust because it can take too many actions or mix evidence sources carelessly.

LangGraph plus typed tools sits between those extremes. The model can adapt its next step, but the product still controls the data sources, query construction, limits, output contract, and audit trail.

## Interview-ready explanations and glossary

### Why did you use LangGraph?

> An investigation may require several steps and conditional routing. LangGraph lets me model that work as explicit state and nodes: prepare the request, gather evidence through approved tools, reason over the results, verify the answer, and safely stop. It gives me flexibility without allowing uncontrolled agent behavior.

### Why use a ReAct-style loop?

> A single model answer is unreliable when the question requires several observations. The ReAct pattern lets the agent decide what it needs, call a narrow tool, observe structured evidence, and decide whether another step is necessary. The product records actions and limits the loop, so it stays auditable and bounded.

### What does the AI_AGENT routing agent do?

> AI_AGENT is the separately configured `AI_AGENT` model that coordinates the evidence-gathering loop. It reads the question, approved tool schemas, evidence already collected, tool trace, and any gap reported by the verifier. It then returns a structured decision: request one approved tool, declare the evidence brief ready, ask for clarification, or stop safely. After each tool result, LangGraph routes back to AI_AGENT so the next action reflects the new observation. This makes the loop adaptive and avoids blindly calling every data source. AI_AGENT proposes the route, but backend guards validate the arguments and backend services execute the real queries. The reasoning model writes the answer and the verifier checks it, so routing, communication, and quality control remain separate.

### Why separate the agent, reasoning model, and verifier?

> Each role has a different job. The AI_AGENT routing agent plans evidence gathering, the reasoning model communicates clearly from a bounded evidence brief, and the verifier checks whether the answer overclaims. Separation reduces role confusion and prevents the answer-writing model from gaining tool authority.

### How does an agent decide between graph, RAG, and memory tools?

> I treat them as different evidence authorities. The graph answers structural questions such as upstream and downstream impact. RAG retrieves source-backed procedures and reports. Long-term memory provides reviewed historical patterns. The agent chooses the tool that closes the current evidence gap, then labels the result according to what it can and cannot prove.

### Why not let the model write database queries?

> Generated queries are difficult to validate, authorize, test, and audit. Instead, the model selects from typed tools with structured arguments. Backend code owns query construction and execution. That keeps operational access predictable and prevents a language model from becoming an unrestricted database client.

## Continue reading

Read [RAG design](rag-design.md) for source preparation, embeddings, indexes, retrieval, citations, and durable learning. See [reliability and day-2 operations](reliability-and-day-2-operations.md) for runtime controls, dependency failures, recovery, and operational measurements.
