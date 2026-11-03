# Documentation Index

Start here when a task needs project documentation. Open the smallest matching routing file or chapter instead of loading every doc.

| Task | Read |
| --- | --- |
| Setup, current features, and API overview | [README.md](../README.md) |
| Step-by-step company/local setup, CA, temporary Docling, recovery and tests | [Handover setup instructions](../handover/setup-instructions/README.md) |
| Current app request flow and source layout | [structure.md](../structure.md) |
| OpenSearch evidence/memory workflow and backfills | [docs/app/opensearch-trial.md](app/opensearch-trial.md) |
| Parent/child evidence chunks and migration | [docs/app/parent-child-chunks.md](app/parent-child-chunks.md) |
| Document subtypes, reviewed fields/summaries and company R31 | [Document review](app/document-review.md) |
| Heading noise, grouped document chunks and retrieval filtering | [Evidence content quality](app/evidence-content-quality.md) |
| Backend/frontend implementation chapters | [docs/app/current-flow.md](app/current-flow.md) |
| AI workflow, tools, and memory | [docs/ai-agent-architecture.md](ai-agent-architecture.md) |
| Document-retrieval benchmark, optional AI precision and report settings | [Evaluator guide](../backend/app/evaluation_test/evidence_rag/README.md) |
| Future platform roadmap | [docs/future-architecture.md](future-architecture.md) |
| Interview preparation and reliability follow-ups | [docs/interview/README.md](interview/README.md) |
| How the document RAG evaluator works, scoring examples and judge cache | [Interview evaluator guide](interview/rag-evaluator.md) |
| Company stored-document refresh without another upload | [R30 operations](../handover/company/operations.md#stored-document-refresh-r30) |
| Deployment rollout plan | [docs/deployment-plan.md](deployment-plan.md) |
| Database and storage responsibilities | [docs/database.md](database.md) |
| Neo4j graph schema | [docs/graph-schema.md](graph-schema.md) |
| Postgres fallback when OpenSearch is unavailable | [Postgres fallback design](rag/plan-b/overview.md) |
| Company/Linux Coder context, transfers and source snapshot | [Company context hub](../company-context/README.md) |
| October 28 company Neo4j graph-chat hang and prepared R1 fix | [Graph traversal handover](../company-context/archive/sessions/current-session-2026-10-28.md) |
| Latest company chat-memory decisions, saved-chat chooser fixes, R31 and Docling recovery | [November 2 handover](../company-context/archive/sessions/current-session-2026-11-02.md) |
| October 22 evaluator truncation, R28 smoke and image lifecycle | [Evaluator handover](../company-context/archive/sessions/current-session-2026-10-22.md) |
| User-facing chatbot behavior | [docs/chatbot.md](chatbot.md) |

## Editing Rules

- Preserve current-vs-roadmap distinctions.
- Keep index files short and route to focused chapters.
- Do not update `docs/rag-architecture.md` or `docs/unused.md` unless their owning guidance changes.
- Keep raw logs in Loki and raw metrics in Prometheus in future observability designs; store only compact summaries and references in memory/RAG stores.
