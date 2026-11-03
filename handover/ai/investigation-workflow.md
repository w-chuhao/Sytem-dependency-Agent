# AI investigation and tool workflow

[Back to handbook](../README.md)

## Current design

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

## Model roles in the company

| Role | Setting | Responsibility |
| --- | --- | --- |
| Tool agent | `AI_AGENT`, with its API key/base URL | Select registered tools and prepare a structured evidence-grounded draft |
| Answer writer | `AI_MODEL_NAME`, main client configuration | Write the final answer without tools |
| Verifier | `AI_VERIFIER_MODEL` | Check material claims, omissions, evidence and historical wording |
| Embeddings | `AI_EMBEDDING_MODEL`, `AI_EMBEDDING_DIMENSIONS` | Encode stored/query text through backend services |

The last documented live text assignments were DeepSeek main and Qwen verifier. They are dated observations, not permission to overwrite today's settings. The agent route had a spelling discrepancy in historical logs; confirm the approved gateway model ID. Preserve the live `.env`, internal endpoints and TLS.

Company clients must use provider-neutral `AITextClient`, `AIEmbeddingClient` and the OpenAI-compatible path. Local Gemini clients/defaults must not be copied to Coder. The client and settings class must agree on every field. JSON-mode support, fenced-JSON handling, repair retries and gateway output limits are operational compatibility concerns, not reasons to rename model roles in domain code.

## Approved tool families

Graph tools resolve system references, fetch systems, count/list/group systems, traverse impact/upstream paths and return graph data. Evidence tools search uploaded content and expand retrieved passages. Memory tools recall history or submit advisory proposals. Shared knowledge search combines original documents and active memory. Operational tools describe capabilities and perform validated record/aggregate queries.

`describeDataCapabilities` is discovery metadata, not factual evidence. `queryOperationalData` covers `evidence_sources`, `ingestion_jobs`, uploaded `events`, and uploaded `metrics`. These datasets are not a connection to live monitoring. Filters and aggregations use a fixed field/operator catalogue and repository-owned SQL. Unknown fields, raw queries, scope overrides and unsupported operations are rejected.

Operational queries have bounded pagination and timeouts. Aggregation operates across matching records before pagination; a page length must not be reported as a total count. Metric aggregates require compatible metric names and units. Keep these rules in deterministic code and test them independently from prompts.

## Execution safety

The execution guard rejects unknown tools, missing metadata, invalid arguments, blank IDs, unsupported domains and prohibited modes before execution. Real system references must resolve to actual IDs; ambiguous resolution should ask for clarification rather than guess.

Tools do not accept executable SQL, Cypher, OpenSearch DSL, PromQL or log queries from the model. The browser and models receive neither database credentials nor an unrestricted execution client. Session/long-term memory proposals are advisory objects subject to write guards, not model-owned persistence.

Current budgets allow at most ten tool executions and three reasoning/verifier passes. Malformed output, exhausted budgets, or model failures can use a deterministic direct graph-tool fallback when that path can safely answer. This is not a substitute for arbitrary missing evidence. Preserve unsupported and clarification outcomes.

## Routing and evidence completeness

Confident model classification owns normal routing. Deterministic checks retain destructive-write blocking and low-confidence/failure fallback. Agent R6 supports capability-aware composition and verifier requests for missing evidence. R23 further requires shared knowledge lookup for documented/historical questions; graph-only questions retain graph tools. Confirm the deployed overlay before diagnosing a trace against local behavior.

Do not infer which store ran from the question wording. Inspect the trace: `recallLongTermMemory` is not `searchUploadedEvidence`, and neither is a graph traversal. A verifier that requests another lookup must remain within the existing budget and preserve explicit source failures.

## Output and audit

The report-v22 offline relevance judge is a separate evaluation workflow even
when configured with `AI_VERIFIER_MODEL`. It labels returned document passages;
it does not verify the live answer, run tools or replay LangGraph. R29 improves
the evidence reaching tools and R30 refreshes stored documents through an
operator CLI; neither changes chat's read-only boundary. See [evaluation](../quality/verification-and-evaluation.md).

The response includes narrative `answer`, structured `data`, `aiExplanation`, references, memory references, tool trace, suggestions and verification metadata. The UI needs stable IDs for selection and highlight. Keep prose separate from authoritative structured results.

Tool traces should preserve tool name, summarized arguments, status, duration, selection reason and result/error summary. Model diagnostics can record role/model, attempt, finish reason, output size and error class/status without full prompts, answers or secrets. A `finish_reason=stop` response can still be invalid JSON or schema-invalid.

The verifier checks current claims against successful tool evidence, and historical claims against directly supporting recalled records. Relevance verification is not truth verification. A hypothesis should stay a hypothesis unless the required evidence supports confirmation.

Sources: [AI architecture router](../../docs/ai-agent-architecture.md), [current graph chat](../../docs/ai/current-graph-chat.md), [tool safety](../../docs/ai/tool-safety.md), [company provider rules](../../company-context/environment/ai-provider-and-models.md).
