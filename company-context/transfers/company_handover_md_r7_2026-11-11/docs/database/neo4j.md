# Neo4j

This project currently uses two main data stores:

- Neo4j stores the dependency graph that powers system impact and root-cause
  analysis.
- Postgres stores durable AI chat memory, session state, session event history,
  and user preference memory.

The RAG architecture uses Postgres
full-text search and `pgvector` over curated operational summaries and chunks.
That Plan B keeps Postgres authoritative for app-owned source metadata,
ingestion jobs, memory records, lifecycle, and audit, while Loki remains the
raw log store and Prometheus remains the raw metrics store.

Postgres is configured through `POSTGRES_DSN`, for example:

```text
postgresql://htx:your_password@localhost:5432/system
```


Neo4j is the source of truth for dependency graph data.

It stores:

- `System` nodes identified by stable `systemId` values.
- Canonical node properties `systemId`, `name`, `normalizedName`, and
  `systemType` (`Internal` or `External`).
- Directed `AFFECTS` relationships between systems.
- The `propagate` boolean on each relationship.
- Stable IDs and names used by graph selection, dependency lookup, affected
  system lookup, and root-cause lookup.

`AFFECTS` uses failure-impact direction. A relationship from source to target
means the target may be affected when the source is down, degraded, or changed.

The frontend graph visualization, graph filters, CSV dependency import, and
read-only AI graph tools all depend on this data. AI should use approved
backend graph tools instead of generating or executing database queries itself.
