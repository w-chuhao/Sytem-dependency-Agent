# Current Graph Chat

This document is the detailed AI, tool-use, and memory reference for the
system dependency platform. Use it when changing graph chat, LangGraph workflow
behavior, tool safety, structured evidence, verifier behavior, or memory.

For the current end-to-end request flow, see `structure.md`. For current
OpenSearch evidence architecture and its future expansion, see
`docs/architecture/opensearch-evidence.md`. If OpenSearch is unavailable, use
`docs/rag-plan-b-without-opensearch.md` for the Postgres/pgvector, Loki, and
Prometheus fallback design. For durable repo rules, see `AGENTS.md`.

## Current AI Graph Chat

The current graph chat is a bounded investigation workflow backed by separate
AI agent, reasoning, and verifier model roles,
LangGraph, LangChain `StructuredTool` wrappers, Neo4j graph services, Postgres
session and shared long-term memory, answer verification, and frontend-ready structured
references.

The tool-using agent selects evidence sources per request. OpenSearch is entered
through `searchUploadedEvidence`; `recallLongTermMemory` remains a separate
Postgres/pgvector path, and graph resolution remains in Neo4j. A successful
chat response or memory-recall log is not evidence that OpenSearch ran.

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
`aiExplanation` interprets the findings and their practical implications. Verifier status remains
backend metadata and is not displayed in the browser chat. `AI_AGENT` improves tool selection
and prepares a complete evidence brief; it does not redefine the final voice
or layout. The writer receives selected graph evidence and historical-memory
records through the bounded context assembler described below. Report claims retain returned citations; recalled
memories are named and explicitly labeled as historical advisory context. The
verifier checks both the summary and explanation and may revise either.

The agent brief, writer, fallback explainer and verifier share
`ANSWER_EXPLANATION_RULES`. The Overview answers the question; AI explanation
adds supported interpretation of relationships, consequences, useful historical
comparisons and material uncertainty. Inline citations carry provenance. Source
inventories, tool/index names, memory types, match reasons and search scores stay
out of ordinary answers unless the user asks about retrieval or a specific
retrieval failure materially affects the answer. Retrieved incident documents
count as historical evidence even when no separate long-term-memory record is
returned. A generic document is not automatically incident history, and a report
without a confirmed resolution does not imply that no incident was found.
The verifier checks both prose fields together and can revise only an erroneous
explanation while preserving a supported Overview. These are prompt contracts;
scripted regression tests check source delivery and correction plumbing, not
live-model compliance or semantic accuracy.

The route classifier model owns confident normal routing decisions. Backend
pattern matching remains as a fallback for low-confidence or failed
classification, while destructive-write blocking, memory semantics, session
resolution follow-ups, tool validation, and query construction remain
backend-controlled safety boundaries.
The agent chooses sources according to the facts requested and the tools'
capabilities. Document retrieval, memory recall and graph traversal are not
inserted automatically based on question keywords. The verifier receives the
available tool schemas and successful evidence, and can request another lookup
when an answer is incomplete or concludes too broadly that information is absent.

The workflow permits at most ten tool executions and three reasoning/verifier
passes. Agent, reasoning, verifier, malformed-output, or budget failures use
the deterministic direct graph-tool fallback when it can answer safely.

The browser and models do not run database queries directly. The frontend calls
FastAPI, `AI_AGENT` chooses from approved tools, and backend services own query
construction and execution.

## Bounded context assembly

`backend/app/services/ai_context/` assembles a new prompt before every agent,
answer-writing, final-verification and chat fallback generation call. Routing,
memory curation, ingestion and retrieval judges keep their existing behavior.
The separate graph-explanation endpoint is outside this chat-context policy.
The company semantic session-context selector still decides whether prior
conversation is needed before the coordinator loads it. Assembly budgets only
the context made available by that decision; it does not force history loading.
Company JSON parsing, model clients/retries and unavailable-response behavior
remain in place.

The following positive integer settings cap the complete rendered prompt in
UTF-8 bytes, including instructions, schemas, JSON and coverage markers:

| Setting | Default bytes |
| --- | ---: |
| `AI_CONTEXT_AGENT_MAX_BYTES` | 65536 |
| `AI_CONTEXT_WRITER_MAX_BYTES` | 98304 |
| `AI_CONTEXT_VERIFIER_MAX_BYTES` | 131072 |
| `AI_CONTEXT_FALLBACK_MAX_BYTES` | 65536 |

These are application caps, not model context-window sizes. Token estimates
use UTF-8 bytes divided by four and are explicitly approximate; they do not
guarantee token fit or predict billing. Leave headroom for provider formatting
and output, and validate limits against the deployed models before tuning.

Instructions, the current question, required tool schemas, evidence-coverage
guidance and the verifier's complete candidate answer/explanation remain intact.
If mandatory content cannot fit, the call is skipped with a typed
`context_budget_exceeded` error; investigation uses the existing safe fallback,
which obeys its own cap. Verifier overflow produces an unverified result.

Selection is deterministic and makes no extra model calls. Recent conversation
and session hints each have an 8 KiB cap, historical memory a 16 KiB cap, and
combined failure/audit details an 8 KiB cap. While selecting these optional
sections, reserve up to half the discretionary space for current evidence;
evidence can then use all remaining space. Explicitly referenced source/system
IDs and verifier requests take precedence within evidence groups, followed by
existing retrieval/tool order. Recent turns are selected newest-first and
rendered chronologically. Existing upstream history limits still apply.

Source/chunk IDs, memory IDs and tool steps identify canonical records. Audit
entries reference them instead of repeating source text. Conversation/session
hints, historical memory, current successful evidence and failed lookups have
separate trust labels. Selection does not change retrieval eligibility or
initiate new searches. Stored state and frontend graph results remain intact.

Oversized graph/table results are reduced by complete records with returned,
included and omitted counts; existing pagination metadata is preserved. Reduced
graphs exclude edges whose endpoints were omitted. Document excerpts remain
verbatim prefixes with citation metadata and truncation markers. Memory details
remain atomic: keep the full record or omit it. The writer must disclose relevant
coverage gaps. The verifier receives the writer's evidence manifest and coverage;
it cannot approve when it lacks the writer's exact evidence view or its full
original. This deterministic coverage check complements model-based claim checks.

`test_ai_context.py` covers byte limits, provenance, reduction, verification,
fallback and session diagnostics with stubbed models. Live answer quality and
deployed-model token fit require a separate fixed-case comparison; passing these
tests does not establish either.

## Structured data capabilities

`describeDataCapabilities` exposes approved dataset fields, types, filter
operators and source limitations. Its operational field descriptions come from
the same catalog used to validate queries. Discovery metadata is kept in the
tool trace but is not factual evidence or the primary UI result.

`queryOperationalData` supports `evidence_sources`, `ingestion_jobs`, `events`
and `metrics`. These are uploaded evidence metadata, ingestion jobs, extracted
events and uploaded metric samples; they are not live monitoring integrations.
The agent may choose this tool directly and combine its results with graph,
document or memory tools using returned stable identifiers.

Example arguments for counting all failed jobs by stage:

```json
{
  "dataset": "ingestion_jobs",
  "filters": [{"field": "status", "operator": "equals", "value": "failed"}],
  "aggregation": {"operation": "count", "groupBy": ["stage"]},
  "orderBy": [{"field": "value", "direction": "desc"}],
  "limit": 25
}
```

Filters are ANDed; `in` matches any supplied value. Supported operators depend
on field type: `equals`, `in`, literal `contains`, `gte`, `lte` and `is_null`.
Record queries accept `select`, `orderBy`, `limit` and `offset`. Aggregation
supports record counts and numeric sum/average/min/max, with up to three grouping
fields. Numeric metric aggregates require grouping or equality constraints on
both metric name and unit, preventing accidental combinations of unlike measures.

Backend validation rejects unknown fields, raw query text, scope overrides and
unsupported operations. Repositories own SQL expressions and bind filter values.
Reads use a read-only transaction, a five-second statement timeout and UTC for
timestamps without explicit offsets. Deleted sources are excluded; event/metric
content requires an active source. Aggregation runs over all matches before
pagination. Results include applied arguments, scope, columns, `hasMore` and
`nextOffset`; page counts must not be presented as total counts. Limits are 100
rows per page and offset 10,000. Pages reflect current data, not a shared snapshot.

`getEvidenceContext` expands a chunk already retrieved in the current run with
up to two neighboring chunks on each side. The repository rechecks team scope
and active source status and keeps the window within one source. Each passage
retains its chunk/source IDs and citation; text over 8,000 characters is explicitly
marked truncated. No matching passage and an execution failure remain distinct.

Unsupported query fields return a validation error that the agent may correct
within the existing tool budget. Unknown tools and prohibited execution modes
remain blocked. The model cannot add datasets, arbitrary joins, query expressions
or new ingestion sources at runtime. Missing capabilities should be reported as
such, without claiming that the underlying databases contain no answer.

Offline regression cases cover document-only and graph-only answers, capability
discovery plus aggregation, graph IDs feeding event queries, and verifier-driven
recovery from a premature graph-only conclusion. These use scripted models;
live model selection quality must be evaluated separately.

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


## Reviewed memory and independent document evidence

Ingestion offers a temporary AI overview and no memory promotion. Reusable
learning requires distinct incident sources or an attributed undocumented user
outcome and explicit human approval. Legacy memories remain stored but excluded
from recall until re-curated. Document search is independent; at most two
approved memories supplement a query. Conditional original-source lookup uses
`getMemorySourceEvidence` for current-run memory IDs, bounded to two calls/six
passage anchors within the normal tool budget. Missing originals permit
attributed summary-level history only. Writer/verifier receive source outcomes
and coverage omissions. See [current memory policy](current-memory.md).
