# Interview Preparation

Updated **27 October 2026** against current local source, the company reference,
and prepared transfers through evidence R30. Read the implementation checkpoints
in each guide before using its broader architecture examples in an interview.

The interview material is consolidated into six topic guides. Read them in
this order for the overall story, then use each guide's contents to jump to a
specific interview question.

| Order | Guide | What it contains |
| --- | --- | --- |
| 1 | [Backend and frontend](backend-and-frontend.md) | Product mental model, React/TypeScript/Vite/Cytoscape choices, FastAPI layering, modular monolith trade-offs, Neo4j/Postgres ownership, user workflows, and project narrative |
| 2 | [API design and request flows](api-design-and-request-flows.md) | Typed contracts, frontend-to-backend request tracing, Neo4j driver and Postgres SQL calls, all four API groups, CRUD scenarios, actual code and model calls |
| 3 | [Agent design](agent-design.md) | LangGraph, configurable tool-agent routing, ReAct, shared document/memory search, bounded autonomy, and writer/verifier roles |
| 4 | [RAG design](rag-design.md) | Ingestion, Bronze/Silver/Gold, extraction and Docling, enrichment, source-aware chunking, embeddings, lexical/vector/metadata indexes, hybrid retrieval, citations, memory, evaluation, and the complete operational pipeline |
| 5 | [RAG evaluator](rag-evaluator.md) | How report v22 searches once, scores literal answer coverage/rank, separates human and AI precision, caches judgments, and reports failures |
| 6 | [Reliability and day-2 operations](reliability-and-day-2-operations.md) | Deployment versus document refresh, projection repair, retries, recovery, and broader production reliability design |

## Where the previous material went

The original agent-and-RAG study guide and the newer resume/system-design guide
have been merged by topic, not replaced with short summaries. Shared sections
appear once; distinct explanations, examples, code excerpts, interview answers,
and detailed architecture explanations are retained. The original agent and RAG chapters now live
in **Agent design** and **RAG design**. System-design and application material
lives in **Backend and frontend**, and the newer endpoint/code walkthroughs
live in **API design and request flows**.

The current implementation includes asynchronous ingestion, Docling conversion
with an explicitly selected native alternative, parent/child passages, OpenSearch
hybrid document/active-memory search, authoritative Postgres records and fallback,
and a document-retrieval evaluator. R29 adds chunk/result quality controls; R30
adds a company operator command to refresh stored documents without uploading
again. Both are prepared candidates with offline checks, not confirmed live
company rollouts. Prometheus/Loki/Kubernetes and several production controls
remain extended design material.

An overview, a detailed explanation, and a short interview answer may discuss
the same concept in different ways. Those are retained where they provide
distinct context rather than being identical copies. API versioning is kept
with reliability because its explanation depends on compatibility and rollback;
the API guide links directly to it.

## Narrative scope

These guides retain detailed completed-architecture scenarios for study, but
separate them from implemented code and company deployment evidence. Do not
claim a scenario feature or personal achievement merely because it appears in
a diagram. In particular, dedicated exact-identifier indexing, cross-encoder
reranking, generalized extraction-run lineage, live telemetry/discovery, API
version routing, canaries and full readiness/SLO tooling are not established by
the present implementation.

Company observations have dates: October 20 demonstrated one OpenSearch-backed
document-plus-memory search; October 22 demonstrated one R28 evaluator smoke
success, followed by a separate full-run judge/cache failure. Neither proves
corpus completeness or overall semantic accuracy. See the [company status](../../company-context/archive/sessions/README.md)
and [handover](../../handover/README.md) for deployment and operator context.
