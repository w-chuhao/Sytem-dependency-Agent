# Project handover: start here

The platform combines an interactive dependency graph, controlled CSV import,
AI-assisted investigation, uploaded-document retrieval, and reviewed operational
memory. This handbook explains the application, its operation, and what to build next.

For takeover, company access is assumed. Open the shared company repository in
Coder and follow the [setup guide](setup-instructions/README.md): check storage,
keep working configuration and data, fill missing inputs, then start and verify
services in order. Existing certificate trust is reused.

[Shortcut commands](shortcut-command.md): rebuild, RAG refresh, detailed/compact retrieval evaluation and Docling restart.

## What the application does today

- Explore dependencies, inspect systems, and highlight upstream/downstream relationships.
- Preview CSV rows, correct validation issues, and explicitly apply the intended batch.
- Investigate graph, document, and historical questions through approved AI tools,
  with citations, verification, saved chats, and bounded session context.
- Convert documents with Docling, review source-backed proposals, and index
  searchable passages with parent context and precise citations.
- Search documents and active memories through OpenSearch, with Postgres
  validation and fallback. Retain memory lifecycle and review in Postgres.
- Refresh stored documents without uploading again, repair search projections,
  and measure retrieval quality with the document evaluator.

Graph relationships describe potential dependency impact. Metrics, logs,
traces, discovery, and incident detection are the next platform additions.

## How the application fits together

```text
React / Vite / Cytoscape -> FastAPI -> services and repositories
                                      |-- Neo4j: dependency graph
                                      |-- Postgres + pgvector: durable state
                                      |-- OpenSearch: search projections
                                      |-- Company AI gateway: models/embeddings
Evidence worker -> Docling -> shared upload storage and evidence indexing
Memory worker -> memory lifecycle jobs and search projection
```

Backend services own query construction and model access. Postgres owns sessions,
sources, memories, review, jobs, and audit; OpenSearch indexes are rebuildable.

## Find the guide for your task

| Guide | Purpose |
| --- | --- |
| [Setup instructions](setup-instructions/README.md) | Ordered company setup, local development, and first-use checks |
| [Initial setup checklist](initial-setup.md) | Databases, converter startup, and search population |
| [Apply code changes and recover the application](code-changes.md) | Builds, processing changes, search repair, and recovery |
| [Company configuration templates](environment-examples/README.md) | Configuration templates and private destinations |
| [Application features and workflows](architecture/features-and-user-workflows.md) | Features and user journeys |
| [How the components work together](architecture/system-design.md) | Data ownership, components, and request flows |
| [Change frontend code](development/frontend.md) / [Change backend code](development/backend.md) | Source layout and extension points |
| [Dependency graph in Neo4j](data/neo4j.md) / [Application data in Postgres](data/postgres.md) | Graph semantics and durable data |
| [CSV import guide and sample](csv-import/README.md) | File format, name resolution, validation, preview/apply behavior, and a sample dependency CSV |
| [Document processing and search](data/document-processing-and-search.md) | Conversion, retrieval, citations, and refresh |
| [AI chat workflow](ai/investigation-workflow.md) / [Conversation history and long-term memory](ai/memory-and-review.md) | Orchestration, context, review, and evidence rules |
| [Company services and storage](company/environment.md) / [Troubleshooting and operations](company/operations.md) | Coder, Podman, TLS, storage, diagnostics, and maintenance |
| [Source code and update process](company/source-code-and-update-process.md) | Local/company boundaries and future updates |
| [Testing and search evaluation](quality/testing-and-search-evaluation.md) | Functional checks and retrieval metrics |
| [Document retrieval evaluator](quality/document-retrieval-evaluator.md) | Case preparation, comprehensive/compact reports, search/context flow, metrics and troubleshooting |
| [Planned platform features](roadmap/future-platform.md) | Next capabilities and completion criteria |
| [Authentication and authorization](roadmap/future-platform.md#production-prerequisite-authentication-and-authorization) | Future trusted identity, backend permissions, role ownership and access tests |
| [Project terms and documentation links](reference/glossary-and-source-map.md) | Terminology and focused references |

## What to build next

For whole-document updates, see the [document versioning plan](roadmap/document-versioning.md):
explicit replacement, automatic processing/search updates, and a proposed default
of two historical versions with citation-protected exceptions. This is future work.

1. Establish authentication and backend authorization before wider multi-user or production use.
2. Extend evaluation with semantic fact coverage, citation checks, and full chat workflows.
3. Add bounded integrations for live metrics, logs, events, and traces.
4. Discover Kubernetes resources deterministically and link them to stable system IDs.
5. Detect abnormalities and create evidence-backed incident candidates.
6. Coordinate investigations through a bounded LangGraph supervisor.
7. Add timelines, incident views, controlled notifications, and reviewed remediation proposals.

The [future plan](roadmap/future-platform.md) explains the delivery sequence.
Use the [project README](../README.md) for local startup and the
[documentation index](../docs/index.md) for technical chapters.
