# Documentation Index

Start here when a task needs project documentation. Open the smallest matching routing file or chapter instead of loading every doc.

| Task | Read |
| --- | --- |
| Setup, current features, and API overview | [README.md](../README.md) |
| Current app request flow and source layout | [structure.md](../structure.md) |
| Backend/frontend implementation chapters | [docs/app/current-flow.md](app/current-flow.md) |
| AI workflow, tools, and memory | [docs/ai-agent-architecture.md](ai-agent-architecture.md) |
| Future platform roadmap | [docs/future-architecture.md](future-architecture.md) |
| Interview preparation and reliability follow-ups | [docs/interview/README.md](interview/README.md) |
| Deployment rollout plan | [docs/deployment-plan.md](deployment-plan.md) |
| Database and storage responsibilities | [docs/database.md](database.md) |
| Neo4j graph schema | [docs/graph-schema.md](graph-schema.md) |
| Plan B RAG without OpenSearch | [docs/rag-plan-b-without-opensearch.md](rag-plan-b-without-opensearch.md) |
| Company/Linux Coder context and source snapshot | [docs/company-context/README.md](company-context/README.md) |
| User-facing chatbot behavior | [docs/chatbot.md](chatbot.md) |

## Editing Rules

- Preserve current-vs-roadmap distinctions.
- Keep index files short and route to focused chapters.
- Do not update `docs/rag-architecture.md` or `docs/unused.md` unless their owning guidance changes.
- Keep raw logs in Loki and raw metrics in Prometheus in future observability designs; store only compact summaries and references in memory/RAG stores.
