# Implementation Sequence

## Recommended Implementation Sequence

1. Keep current Postgres plus `pgvector` long-term memory working.
2. Add `failure_pattern` memory writes for useful root-cause learnings.
3. Add a small retrieval evaluation fixture set for memory and future RAG
   questions before using retrieved evidence for incident claims.
4. Add typed Loki and Prometheus backend tools when those systems are available.
5. Add a simple detection worker that polls a small configured set of systems,
   runs deterministic abnormality checks, and returns normalized signal
   packets.
6. Use abnormal signal packets to recall similar long-term memories before
   creating alert candidates.
7. Add human review or confirmation before marking suspected causes as
   confirmed root causes or resolution notes.
8. Add Postgres `rag_sources`, `rag_chunks`, and `ingestion_jobs` only when
   real runbooks or incident reports need ingestion.
9. Implement backend chunking and embedding services.
10. Add hybrid Postgres retrieval: metadata filters, full-text search, and
   vector similarity.
11. Add LangGraph tools for `searchRagChunks` and `fetchRagSource`.
12. Add tenant, workspace, or visibility filters before indexing shared
   operational documents for multiple users or teams.
13. Add OpenSearch later only if scale, search quality, or company requirements
   justify operating it.
