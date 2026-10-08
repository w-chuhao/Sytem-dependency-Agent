# Implementation Sequence

## Current document-RAG progress

As of 2026-10-05, uploaded evidence already has asynchronous ingestion,
backend extraction/chunking/embedding, Postgres full-text plus pgvector
retrieval, scoped citations, and the approved `searchUploadedEvidence` tool.
The evidence-RAG baseline test harness is implemented, including Rank-1
document-only answer evaluation and top-K source retrieval diagnostics.
Document-type, lifecycle-status, and source-date filters exist against JSON
metadata; reviewed metadata capture and version lifecycle enforcement remain
incomplete.

Reviewed source metadata capture and version lifecycle filtering are deferred
for now. Preserve existing filters. The next priority is baseline-guided ranking
improvement on existing chunks, which does not require re-ingestion. Prioritize
document-aware chunking instead when misses show absent or fragmented answers.
See [RAG progress and delivery roadmap](../../future-rag-improvements.md) for
V1-V6 status and acceptance checks. The platform sequence below remains a
roadmap; it does not imply that telemetry tools or all named future tools exist.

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
