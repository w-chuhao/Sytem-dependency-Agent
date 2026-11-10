# Database Overview

This chapter summarizes store ownership. For table-level details, read the focused database chapters instead of this overview.

Current stores:

- Neo4j owns dependency graph truth: `System` nodes and directed `AFFECTS` relationships.
- Postgres owns AI chat sessions, session events, session state, user preferences, long-term memory, memory pipeline jobs, and audit-oriented metadata.
- Postgres also owns evidence sources, jobs, active child chunks, bounded parent
  passages, embeddings, access scope, lifecycle, and current citation text.
- OpenSearch holds separate rebuildable indexes for active evidence children
  and active long-term memory chunks. Search results are rechecked in Postgres.
- Postgres plus `pgvector` also supports direct semantic recall of long-term
  memories, investigation summaries, resolution notes, and failure patterns.

Roadmap stores:

- Loki should remain the raw log source when used.
- Prometheus should remain the raw metric/time-series source when used.
- OpenSearch may later add incidents, tickets, logs, and operational summaries,
  but it must not become graph, metric, evidence-lifecycle, or memory-lifecycle
  authority.

Routing:

- [Neo4j](neo4j.md)
- [Postgres session memory](postgres-session-memory.md)
- [Postgres long-term memory](postgres-long-term-memory.md)
- [Memory pipeline](memory-pipeline.md)
- [Evidence RAG and OpenSearch](future-rag-opensearch.md)
- [Inspection queries](inspection-queries.md)
