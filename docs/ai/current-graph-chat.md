# Current Graph Chat

This document is the detailed AI, tool-use, and memory reference for the
system dependency platform. Use it when changing graph chat, LangGraph workflow
behavior, tool safety, structured evidence, verifier behavior, or memory.

For the current end-to-end request flow, see `structure.md`. For future
OpenSearch evidence architecture, see
`docs/architecture/opensearch-evidence.md`. If OpenSearch is unavailable, use
`docs/rag-plan-b-without-opensearch.md` for the Postgres/pgvector, Loki, and
Prometheus fallback design. For durable repo rules, see `AGENTS.md`.

## Current AI Graph Chat

The current graph chat is a bounded investigation workflow backed by separate
AI agent, reasoning, and verifier model roles,
LangGraph, LangChain `StructuredTool` wrappers, Neo4j graph services, Postgres
session and shared long-term memory, answer verification, and frontend-ready structured
references.

Current implementation:

```text
backend/app/services/graph_chat/chat_service.py
-> backend/app/services/ai_agent/langgraph_workflow/
-> backend/app/services/ai_agent/tools/
-> backend/app/services/ai_model/ai_clients.py
```

The compiled LangGraph workflow uses these staged nodes:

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

`AI_AGENT` is the model-name setting for the OpenAI-compatible tool
orchestrator. It can request only registered tools and produces a structured
answer draft. `AI_MODEL_NAME` receives the draft and collected evidence but no
tools, then writes the final answer. `AI_VERIFIER_MODEL` receives that answer,
the explanation, authoritative tool trace, graph data, and historical memory.
It can approve, revise, or request specific additional evidence.

For successful investigations, the staged pipeline adapts presentation depth
to the request. Simple answers render directly without a forced section heading.
Detailed `answer` content is rendered as Overview, authoritative structured
`data` is rendered as Systems or affected relationships when available, and
`aiExplanation` contains grounded Recommendations. Verifier status remains
backend metadata and is not displayed in the browser chat. `AI_AGENT` improves tool selection
and prepares a complete evidence brief; it does not redefine the final voice
or layout. The writer receives full recalled-memory records and up to ten
representative graph items. Report claims retain returned citations; recalled
memories are named and explicitly labeled as historical advisory context. The
verifier checks both the summary and explanation and may revise either.

The route classifier model owns confident normal routing decisions. Backend
pattern matching remains as a fallback for low-confidence or failed
classification, while destructive-write blocking, memory semantics, session
resolution follow-ups, tool validation, and query construction remain
backend-controlled safety boundaries.
Incident and impact investigations also request a focused uploaded-evidence
search when available, so relevant internal reports can be summarized rather
than silently omitted.

The workflow permits at most ten tool executions and three reasoning/verifier
passes. Agent, reasoning, verifier, malformed-output, or budget failures use
the deterministic direct graph-tool fallback when it can answer safely.

The browser and models do not run database queries directly. The frontend calls
FastAPI, `AI_AGENT` chooses from approved tools, and backend services own query
construction and execution.

## Historical Memory Verification

Higher-risk final answers are checked against the executed graph tools, graph
data, and recalled memory references. Graph tools and graph data remain the
only source of current dependency truth. A recalled, active memory may support
an explicitly historical incident statement only when the retrieved record
directly contains the claimed fact in its title, summary, structured details,
source timestamp, or evidence references. It must not be used to assert the
current state, cause, impact, or graph topology.

The online recall verifier judges relevance, not factual truth. It preserves a
plausible `unknown` or omitted judgment as `unverified` advisory context and
blocks only an explicit `irrelevant` judgment. The final verifier then checks
whether any historical wording is actually supported by the retrieved memory.

Text-to-SQL is not part of the agent architecture. The model must not generate
SQL for execution; structured-data questions should be implemented through
approved typed tools backed by repository-owned parameterized queries. The AI
retrieval roadmap is text-focused and does not include geospatial search,
image/audio embeddings, or schema/database-per-tenant storage. The same rule
applies to text-to-Cypher, OpenSearch DSL, PromQL, and log-query generation in
the normal user workflow: the model may choose approved tools and fill
validated parameters, but backend services own query construction.

LangGraph is the primary orchestration layer because graph chat and future
incident-investigation flows need explicit routing, state, tool guards,
evidence normalization, verification, and persistence. PydanticAI may be
evaluated for narrow helper nodes such as structured answer synthesis or schema
validation, but it should not replace LangGraph unless a future implementation
proves it improves safety, observability, and testability.


## Current Tool Providers

`DependencyGraphToolProvider` exposes read-only dependency graph tools backed by
`GraphService` and Neo4j repositories:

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

These tools use the simplified Neo4j schema. `System` nodes contain `systemId`,
`name`, `normalizedName`, and `systemType`. Directed `AFFECTS` relationships
contain only `propagate`; their direction is failure-impact direction.

`SessionMemoryToolProvider` exposes an advisory same-session memory proposal
tool:

```text
proposeSessionMemoryUpdate
```

This tool does not persist by itself. It appends a proposal to the current
agent context. `GraphChatMemoryCoordinator` and `MemoryWriteGuard` validate
proposals before merging them into `session_state`.
