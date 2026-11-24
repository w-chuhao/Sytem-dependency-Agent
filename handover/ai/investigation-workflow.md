# How AI chat routes questions, uses tools, and checks answers

[Back to handbook](../README.md)

## Follow the current LangGraph investigation workflow

The app uses **one bounded tool-using investigation agent with separate answer-writing and verification roles**. It is a staged multi-model workflow, not the planned supervisor with autonomous specialist subgraphs. LangGraph owns state and control flow; LangChain supplies typed tool wrappers and integrations. Backend services remain responsible for data semantics and execution.

```mermaid
flowchart TD
    Request[Request and policy checks] --> Prepare[prepare_request]
    Prepare --> Agent[ai_agent]
    Prepare --> Tools[approved tools]
    Agent --> Tools
    Tools --> Agent
    Agent --> Reason[reasoning]
    Reason --> Verify[verifier]
    Verify -->|specific missing evidence within budget| Agent
    Verify --> Normalize[normalize_evidence]
    Normalize --> Final[finalize]
    Prepare --> Unsupported[unsupported / safe fallback]
```

The source is [workflow.py](../../backend/app/services/ai_agent/langgraph_workflow/workflow.py), with behavior in [nodes.py](../../backend/app/services/ai_agent/langgraph_workflow/nodes.py) and [edges.py](../../backend/app/services/ai_agent/langgraph_workflow/edges.py). Compare the trio when diagnosing orchestration. Older mismatched workflow/edge transfers caused runtime method-contract failures.

## Decide when a question needs earlier conversation context

Session context selection adds `graph_chat/follow_up.py`. The model decides from the
current message whether earlier same-session context is required, without first
receiving the stored conversation. The coordinator then loads bounded state and
history when requested. Standalone questions/topic changes open the session for
attribution but leave prior context out of routing and reasoning. A selector
failure requests bounded context as fallback; it does not force a route.

Inspect `routeDecision.sessionContext`, stored history and normalized assistant
answers when a follow-up loses its subject. This behavior is company-specific; compare the local backend
rather than assuming its session flow matches. Durable-memory recall is a
separate tool decision, not a side effect of session-context selection.

## How model context is supplied

The backend builds a bounded context package before each investigation-agent,
answer-writer, final-verifier and chat-fallback generation call. It keeps current
tool evidence, historical memory, session hints, conversation and failed lookups
separate, preserving citations and explicitly marking omitted or shortened data.
The company session-context selector still controls whether prior context is loaded.

Limits and optional `AI_CONTEXT_*_MAX_BYTES` settings are documented in
[bounded context assembly](../../docs/ai/current-graph-chat.md#bounded-context-assembly).
Content-free selection diagnostics appear as `ai_context_assembly` JSON lines in
backend logs and as metadata on saved assistant events, outside displayed history.
An over-budget mandatory input skips the model call; missing writer evidence
prevents verifier approval. Inspect the stage, byte counts and omission reasons
when an answer lacks context. Keep private model/output-budget settings unchanged.

## Tool agent, answer writer, verifier, and embedding roles

| Role | Setting | Responsibility |
| --- | --- | --- |
| Tool agent | `AI_AGENT`, with its API key/base URL | Select registered tools and prepare a structured evidence-grounded draft |
| Answer writer | `AI_MODEL_NAME`, main client configuration | Write the final answer without tools |
| Verifier | `AI_VERIFIER_MODEL` | Check material claims, omissions, evidence and historical wording |
| Embeddings | `AI_EMBEDDING_MODEL`, `AI_EMBEDDING_DIMENSIONS` | Encode stored/query text through backend services |

Use the [company AI configuration](../setup-instructions/02-configuration.md#4-configure-company-backend-inputs)
for gateway/model assignments and the [local/company client distinction](../setup-instructions/08-local-development.md#6-match-local-ai-clients-models-and-embedding-dimensions)
before changing clients. JSON-mode support, fenced-JSON handling, repair retries,
and gateway output limits are compatibility concerns, not reasons to rename model
roles in domain code. Keep clients and settings compatible.

## Data the approved tools can retrieve

Graph tools resolve system references, fetch systems, count/list/group systems, traverse impact/upstream paths and return graph data. Evidence tools search uploaded content and expand retrieved passages. Memory tools recall history or submit advisory proposals. Shared knowledge search combines original documents and active memory. Operational tools describe capabilities and perform validated record/aggregate queries.

`describeDataCapabilities` is discovery metadata, not factual evidence. `queryOperationalData` covers `evidence_sources`, `ingestion_jobs`, uploaded `events`, and uploaded `metrics`. These datasets are not a connection to live monitoring. Filters and aggregations use a fixed field/operator catalogue and repository-owned SQL. Unknown fields, raw queries, scope overrides and unsupported operations are rejected.

Operational queries have bounded pagination and timeouts. Aggregation operates across matching records before pagination; a page length must not be reported as a total count. Metric aggregates require compatible metric names and units. Keep these rules in deterministic code and test them independently from prompts.

## How tool validation and execution limits work

The execution guard rejects unknown tools, missing metadata, invalid arguments, blank IDs, unsupported domains and prohibited modes before execution. Real system references must resolve to actual IDs; ambiguous resolution should ask for clarification rather than guess.

Tools do not accept executable SQL, Cypher, OpenSearch DSL, PromQL or log queries from the model. The browser and models receive neither database credentials nor an unrestricted execution client. Session/long-term memory proposals are advisory objects subject to write guards, not model-owned persistence.

Current budgets allow at most ten tool executions and three reasoning/verifier passes. Malformed output, exhausted budgets, or model failures can use a deterministic direct graph-tool fallback when that path can safely answer. This is not a substitute for arbitrary missing evidence. Preserve unsupported and clarification outcomes.

## Route questions and request missing evidence

Confident model classification owns normal routing. Deterministic checks retain destructive-write blocking and low-confidence/failure fallback. The agent workflow supports capability-aware composition and verifier requests for missing evidence. The workflow uses shared knowledge lookup for documented/historical questions; graph-only questions retain graph tools. Inspect the selected tools and returned diagnostics when troubleshooting.

Do not infer which store ran from the question wording. Inspect the trace: `recallLongTermMemory` is not `searchUploadedEvidence`, and neither is a graph traversal. A verifier that requests another lookup must remain within the existing budget and preserve explicit source failures.

The current company candidate also retains the original question alongside
bounded follow-up retrieval context in `retrievalContext`. Structured
`evidenceSufficiency` records answered parts, missing parts and source failures.
It can schedule at most two extra validated read-only lookups, preserving graph
authority for current dependencies. Inspect the executed queries and coverage
entries in the trace when verifying a copied update; an omitted assessment is
`not_provided`, not sufficient. Confirm the live source supports these fields
before relying on them. See the [behavior guide](../../company-context/company_code/docs/ai/conversational-retrieval.md).

## Understand answer fields, tool traces, and verification

The offline relevance judge is a separate evaluation workflow even
when configured with `AI_VERIFIER_MODEL`. It labels returned document passages;
it does not verify the live answer, run tools or replay LangGraph. Content processing improves
the evidence reaching tools and document refresh processes stored sources through an
operator CLI; neither changes chat's read-only boundary. See [evaluation](../quality/testing-and-search-evaluation.md).

The response includes narrative `answer`, structured `data`, `aiExplanation`, references, memory references, tool trace, suggestions and verification metadata. The UI needs stable IDs for selection and highlight. Keep prose separate from authoritative structured results.

The UI labels `aiExplanation` as **AI explanation**. Writer and verifier prompts
request a concise evidence-based explanation for non-simple investigations:
what findings mean, their practical consequences, why relevant prior incidents
help interpret them, and any specific unresolved facts. It should add meaning
rather than paraphrase the Overview or list retrieval sources. Incident reports
count as historical evidence even when the separate long-term memory list is
empty. Inline citations remain; tool/index names, memory types and match scores
belong in diagnostics unless requested or needed to explain a material lookup
failure. The verifier checks consistency across both prose fields. Simple fact/
count/system/direct-dependency lookups leave the explanation empty. This is prompt
guidance; live model compliance still needs verification.

For outage-impact questions, the answer presents potential graph impact, relevant
cited incident history when retrieved, then recovery/check suggestions in the final
paragraph. Next-step or troubleshooting requests lead with actions in `answer`.
Requested actions must remain there even when an AI explanation is also shown.
Missing historical support must be explicit; a past fix does not establish the
current cause or prove that repeating it will work. See the
[answer presentation contract](../../docs/ai/conversational-retrieval.md#question-specific-answer-presentation).

Tool traces should preserve tool name, summarized arguments, status, duration, selection reason and result/error summary. Model diagnostics can record role/model, attempt, finish reason, output size and error class/status without full prompts, answers or secrets. A `finish_reason=stop` response can still be invalid JSON or schema-invalid.

The verifier checks current claims against successful tool evidence, and historical claims against directly supporting recalled records. Relevance verification is not truth verification. A hypothesis should stay a hypothesis unless the required evidence supports confirmation.

Sources: [AI architecture router](../../docs/ai-agent-architecture.md), [current graph chat](../../docs/ai/current-graph-chat.md), [tool safety](../../docs/ai/tool-safety.md), [company provider rules](../../company-context/environment/ai-provider-and-models.md).


## Reviewed memory and independent document evidence

Ingestion offers a temporary AI overview and no memory promotion. Reusable
learning requires distinct incident sources or an attributed undocumented user
outcome and explicit human approval. Legacy memories remain stored but excluded
from recall until re-curated. Document search is independent; at most two
approved memories supplement a query. Conditional original-source lookup uses
`getMemorySourceEvidence` for current-run memory IDs, bounded to two calls/six
passage anchors within the normal tool budget. Missing originals permit
attributed summary-level history only. Writer/verifier receive source outcomes
and coverage omissions. See [current memory policy](../../docs/ai/current-memory.md).
