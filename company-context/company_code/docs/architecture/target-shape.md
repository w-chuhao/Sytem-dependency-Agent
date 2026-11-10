# Target Shape


```text
React frontend
  -> Backend API
      -> Graph data layer
      -> Observability query layer
      -> Detection and incident layer
      -> LangGraph AI orchestration layer
           -> incident supervisor
           -> bounded specialist nodes/subgraphs
           -> reasoning and verification
           -> human-approved remediation proposals
      -> Memory and audit layer

Kubernetes and other runtime systems
  -> Discovery workers
  -> Graph data layer

Logs, metrics, events, traces
  -> Telemetry collectors
  -> Observability stores
  -> Deterministic detection and incident layer
  -> LangGraph investigation only for abnormal or requested cases

Uploaded and imported documents
  -> Native parser or backend-owned Docling conversion
  -> Bronze/Silver/Gold ingestion and enrichment
  -> current OpenSearch evidence index with Postgres/pgvector fallback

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

This is a roadmap target. The current application implements uploaded-document
conversion and OpenSearch evidence retrieval, while the multi-agent
investigation, broader operational-source indexing, remote Docling service, and
live MELT data plane remain future work.
