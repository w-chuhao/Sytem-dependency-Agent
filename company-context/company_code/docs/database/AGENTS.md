# Database documentation map

Start at `../database.md` or `overview.md`. `neo4j.md` covers dependency graph
ownership; `postgres-session-memory.md`, `postgres-long-term-memory.md` and
`memory-pipeline.md` cover durable memory and session state;
`inspection-queries.md` contains read-only inspection examples.
`future-rag-opensearch.md` is future design.

Postgres is authoritative for evidence and memory records; Neo4j is the graph
store; OpenSearch holds rebuildable search projections. For actual migrations
and operator commands, use `../../backend/migrations/README.md` and
`../../handover/`, then verify the live company schema.
