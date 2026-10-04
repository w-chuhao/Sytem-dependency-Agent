# Interview Preparation

The interview material is consolidated into five topic guides. Read them in
this order for the overall story, then use each guide's contents to jump to a
specific interview question.

| Order | Guide | What it contains |
| --- | --- | --- |
| 1 | [Backend and frontend](backend-and-frontend.md) | Product mental model, React/TypeScript/Vite/Cytoscape choices, FastAPI layering, modular monolith trade-offs, Neo4j/Postgres ownership, user workflows, and project narrative |
| 2 | [API design and request flows](api-design-and-request-flows.md) | Typed contracts, frontend-to-backend request tracing, Neo4j driver and Postgres SQL calls, all four API groups, CRUD scenarios, actual code and model calls |
| 3 | [Agent design](agent-design.md) | LangGraph, Kimi routing, ReAct, tool choice, bounded autonomy, evidence sufficiency, reasoning/verifier handoffs, and interview answers |
| 4 | [RAG design](rag-design.md) | Ingestion, Bronze/Silver/Gold, extraction and Docling, enrichment, source-aware chunking, embeddings, lexical/vector/metadata indexes, hybrid retrieval, citations, memory, evaluation, and the complete operational pipeline |
| 5 | [Reliability and day-2 operations](reliability-and-day-2-operations.md) | API versioning, compatibility, feature flags, release strategy, migrations, retries, degradation, SLOs, telemetry, rollback, recovery, and checklists |

## Where the previous material went

The original agent-and-RAG study guide and the newer resume/system-design guide
have been merged by topic, not replaced with short summaries. Shared sections
appear once; distinct explanations, examples, code excerpts, interview answers,
and detailed architecture explanations are retained. The original agent and RAG chapters now live
in **Agent design** and **RAG design**. System-design and application material
lives in **Backend and frontend**, and the newer endpoint/code walkthroughs
live in **API design and request flows**.

The guides explain one complete platform: asynchronous ingestion, Docling and
native-parser fallback, Bronze/Silver/Gold lineage, parent-child chunking,
OpenSearch hybrid evidence retrieval, Postgres/pgvector memory and fallback
retrieval, Prometheus/Loki/Kubernetes observability, and day-2 controls.

An overview, a detailed explanation, and a short interview answer may discuss
the same concept in different ways. Those are retained where they provide
distinct context rather than being identical copies. API versioning is kept
with reliability because its explanation depends on compatibility and rollback;
the API guide links directly to it.

## Narrative scope

These are interview study guides written as a completed-architecture scenario,
as requested, not a verification of deployed repository capabilities or a
record of personal implementation achievements. Repository code excerpts stay
authentic and illustrate individual boundaries; do not treat them as proof
that every integration in this scenario exists in the source tree. Operational
and source-of-truth documentation elsewhere in `docs` remains unchanged.
