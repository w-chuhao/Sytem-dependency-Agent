# Target Shape


```text
React frontend
  -> Backend API
      -> Graph data layer
      -> Observability query layer
      -> Detection and incident layer
      -> AI orchestration layer
      -> Memory and audit layer

Kubernetes and other runtime systems
  -> Discovery workers
  -> Graph data layer

Logs, metrics, events, traces
  -> Telemetry collectors
  -> Observability stores
  -> Detection and incident layer

Postgres and pgvector
  -> Session memory, user preferences, long-term memories, audit records
  -> Semantic retrieval over prior investigations and runbooks
  -> Plan B hybrid retrieval over curated operational summaries when
     OpenSearch is unavailable

OpenSearch
  -> Runbook, incident, ticket, log, alert, and investigation-document search
  -> Optional raw log store when the deployment chooses OpenSearch for logs
  -> Optional rebuildable search/vector projections of selected long-term memories
  -> Hybrid keyword/vector retrieval, filtering, and aggregations
```
