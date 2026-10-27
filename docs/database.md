# Database Overview

This is a routing index for database and storage documentation. Read only the chapter that matches the task.

Neo4j remains the dependency graph source of truth. Postgres owns chat sessions,
session state, durable long-term memory, evidence records and lifecycle, audit
metadata, and embeddings. OpenSearch holds rebuildable uploaded-evidence and
active long-term-memory search projections. Loki and Prometheus remain future
raw observability stores.

| Topic | Read |
| --- | --- |
| Overview | [docs/database/overview.md](database/overview.md) |
| Neo4j | [docs/database/neo4j.md](database/neo4j.md) |
| Postgres Session Memory | [docs/database/postgres-session-memory.md](database/postgres-session-memory.md) |
| Postgres Long-Term Memory | [docs/database/postgres-long-term-memory.md](database/postgres-long-term-memory.md) |
| Memory Pipeline | [docs/database/memory-pipeline.md](database/memory-pipeline.md) |
| Evidence RAG And OpenSearch | [docs/database/future-rag-opensearch.md](database/future-rag-opensearch.md) |
| Inspection Queries | [docs/database/inspection-queries.md](database/inspection-queries.md) |
