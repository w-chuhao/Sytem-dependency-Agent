# Plan B RAG Architecture Without OpenSearch

This is a routing index for the fallback Postgres/pgvector, Loki, and Prometheus RAG design when OpenSearch is unavailable or not worth operating yet. Read only the chapter that matches the task.

Do not store raw logs or raw metric samples in Postgres. Loki remains the raw log store, Prometheus remains the raw metric store, and Postgres stores compact summaries, metadata, embeddings, and evidence references.

| Topic | Read |
| --- | --- |
| Overview | [docs/rag/plan-b/overview.md](rag/plan-b/overview.md) |
| Store Responsibilities | [docs/rag/plan-b/store-responsibilities.md](rag/plan-b/store-responsibilities.md) |
| Continuous Monitoring | [docs/rag/plan-b/continuous-monitoring.md](rag/plan-b/continuous-monitoring.md) |
| Gemini Human Review | [docs/rag/plan-b/gemini-human-review.md](rag/plan-b/gemini-human-review.md) |
| Postgres Search Schema | [docs/rag/plan-b/postgres-search-schema.md](rag/plan-b/postgres-search-schema.md) |
| Ingestion | [docs/rag/plan-b/ingestion.md](rag/plan-b/ingestion.md) |
| Query Flow | [docs/rag/plan-b/query-flow.md](rag/plan-b/query-flow.md) |
| Hybrid Retrieval | [docs/rag/plan-b/hybrid-retrieval.md](rag/plan-b/hybrid-retrieval.md) |
| Agent Tool Boundary | [docs/rag/plan-b/agent-tool-boundary.md](rag/plan-b/agent-tool-boundary.md) |
| Evaluation | [docs/rag/plan-b/evaluation.md](rag/plan-b/evaluation.md) |
| Migration To OpenSearch | [docs/rag/plan-b/migration-to-opensearch.md](rag/plan-b/migration-to-opensearch.md) |
| Implementation Sequence | [docs/rag/plan-b/implementation-sequence.md](rag/plan-b/implementation-sequence.md) |
