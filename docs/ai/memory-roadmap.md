# Memory Roadmap

## Roadmap Memory Direction

Future memory should make investigations resumable and useful across sessions
without weakening graph safety.

Roadmap items:

- Expand richer completed-investigation summaries and lifecycle management.
- Continue storing root-cause learnings as `failure_pattern` memories in the
  near term. In the future, the project may add a dedicated
  `root_cause_cases` table if structured case tracking, confirmed-vs-suspected
  status, prediction evaluation, or root-cause analytics become important.
- Continue hardening long-term memory records with type, source metadata,
  confidence, timestamps, stable system links, correction, deletion, and
  supersession flows.
- Continue using Postgres plus `pgvector` for semantic memory retrieval.
  Embedding generation is owned by backend services that call the chosen
  embedding model provider and write vectors to Postgres; `pgai` is not part of
  the project direction.
- Add OpenSearch as the large-scale operational evidence search backend when
  the product starts ingesting runbooks, incidents, tickets, logs, alert
  records, and investigation documents that need hybrid keyword/vector search
  and filtering.
- If OpenSearch is not available, use the Plan B retrieval path: store compact
  runbook, incident, investigation, Loki finding, and Prometheus finding
  summaries in Postgres; index them with Postgres full-text search and
  `pgvector`; keep raw logs in Loki and raw metrics in Prometheus.
- Keep the existing Postgres plus `pgvector` long-term memory retrieval path as
  the near-term memory implementation. OpenSearch should be added first for
  operational evidence such as runbooks, incident notes, reports, alerts, logs,
  and log summaries.
- If unified search across operational evidence and long-term memory becomes
  useful later, index selected long-term memories as a rebuildable
  `memory_chunks` search projection keyed back to Postgres memory IDs. Do not
  make OpenSearch the authoritative memory store.
- Add a memory retrieval node to the LangGraph workflow before answer generation
  or deeper investigation.
- Return memory citations for prior sessions, incidents, runbooks, documents,
  or solved tasks when used.

RAG is the retrieval pattern, not the memory source of truth. Raw session events,
tool traces, durable memory records, and OpenSearch evidence records should
remain auditable and citeable.

Use Postgres and `pgvector` for durable memory summaries, team-scoped memory,
investigation summaries, and metadata-rich records that belong to the app.
The backend should generate and update memory embeddings through an explicit
embedding service rather than a database-side `pgai` vectorizer.
Use OpenSearch for high-volume or text-heavy operational evidence such as
runbook chunks, incident documents, tickets, log events or log summaries, and
searchable investigation artifacts. OpenSearch may also hold a derived
search/vector copy of selected long-term memory records later, but that
projection should not be part of the first OpenSearch slice while the current
Postgres/pgvector memory retrieval works well. Neo4j remains the source of
truth for dependency relationships.

The durable memory split should be:

```text
Postgres owns memory:
  identity, team/workspace scope, user attribution, confidence, source session/tool run, status,
  expiry, deletion, supersession, and audit metadata

OpenSearch finds memory:
  searchable text, tags, system IDs, optional embedding, score, and sourceId
  pointing back to the Postgres memory record
```

This gives the AI strong retrieval without weakening governance. If a user
corrects, deletes, or supersedes a memory, update Postgres first and then
delete or reindex the OpenSearch projection. If OpenSearch is unavailable, the
memory still exists and can be reindexed later.

Vectorize compact long-term summaries and failure patterns, not short-term
session state, raw logs, or raw metric samples. The backend embedding service
should build the compact embedding text, call the configured embedding model,
store the resulting vector in `pgvector`, and record the provider/model used.
This keeps embedding behavior testable and replaceable without requiring
database-side AI extensions such as `pgai`.
