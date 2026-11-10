# Bounded Evidence Gathering

## Bounded Parallel Evidence Gathering

Future incident and observability workflows should use bounded parallelism for
independent evidence lookups. After the workflow resolves the relevant systems
and narrows the scope, it can query independent sources concurrently:

```text
resolve systems and graph scope
-> plan evidence needs
-> in parallel, with limits:
   - graph context
   - metrics
   - logs
   - incidents
   - runbooks
   - long-term memory
-> normalize evidence
-> verify
-> finalize
```

Parallelism should be dependency-aware. Resolve system IDs and use the graph to
narrow the candidate blast radius before launching high-fanout log, metric,
Postgres RAG, or OpenSearch queries.

Use semaphores or equivalent concurrency gates at multiple levels:

- global investigation limit
- per-session limit
- per-incident limit
- per-backend limits for OpenSearch, metrics, logs, databases, and model calls

Tool failures should be normalized as partial evidence instead of failing the
entire investigation whenever possible. For example, an answer can use Neo4j
and Prometheus evidence while reporting that OpenSearch log or evidence search
timed out.
