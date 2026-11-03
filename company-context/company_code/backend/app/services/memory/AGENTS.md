# Memory service map

`long_term/` holds durable memory ingestion, review, retrieval and search
projection; nearby modules handle session and short-term context. Start from
the API/worker caller, then open the specific memory stage and its repository
(`../../repositories/long_term_memory_repository.py` or
`../../repositories/postgres_session_repository.py`).

Postgres owns memory status and lifecycle; OpenSearch is a rebuildable index.
Use `../../../../docs/ai/current-memory.md` for behavior and
`../../../../docs/database/postgres-long-term-memory.md` for storage rules.
