# Backend Roadmap


The backend should own stable APIs for:

- graph queries
- system and service metadata
- health state
- logs and metrics lookup
- alerts and incidents
- the current Telegram chat-ops adapter and future Teams adapter
- AI chat and tool execution
- memory retrieval, memory writes, and audit records
- operational document ingestion and retrieval
- Plan B Postgres/pgvector RAG retrieval over curated evidence summaries when
  OpenSearch is not available
- current OpenSearch evidence retrieval and future index, pipeline, alias, and
  mapping lifecycle management

Near-term changes should continue using the existing FastAPI backend.
Additional workers or services should be introduced only when they provide a
clear benefit for Kubernetes integrations, anomaly detection, or typed AI
orchestration.
