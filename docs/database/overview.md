# Database Overview

This chapter summarizes store ownership. For table-level details, read the focused database chapters instead of this overview.

Current stores:

- Neo4j owns dependency graph truth: `System` nodes and directed `AFFECTS` relationships.
- Postgres owns AI chat sessions, session events, session state, user preferences, long-term memory, memory pipeline jobs, and audit-oriented metadata.

Roadmap stores:

- Postgres plus `pgvector` supports semantic recall over compact long-term memories, investigation summaries, resolution notes, and failure patterns.
- Loki should remain the raw log source when used.
- Prometheus should remain the raw metric/time-series source when used.
- OpenSearch may later store searchable operational evidence and rebuildable search projections, but it should not become the authority for graph, metric, or memory lifecycle truth.

Routing:

- [Neo4j](neo4j.md)
- [Postgres session memory](postgres-session-memory.md)
- [Postgres long-term memory](postgres-long-term-memory.md)
- [Memory pipeline](memory-pipeline.md)
- [Future RAG and OpenSearch](future-rag-opensearch.md)
- [Inspection queries](inspection-queries.md)
