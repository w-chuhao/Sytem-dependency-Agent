# Project terms and links to detailed documentation

[Back to handbook](../README.md)

## Understand the project terms

| Term | Meaning in this project |
| --- | --- |
| System | A stable-ID dependency node, currently internal or external |
| `AFFECTS` | Directed potential failure-impact relationship |
| `propagate` | Whether impact traversal continues beyond that hop |
| Stable ID | Durable identity used across API, UI, graph, evidence and memory |
| RAG | Retrieve bounded stored evidence before generating an answer |
| Embedding | Backend-generated numerical text representation used for similarity |
| pgvector / halfvec | Postgres vector extension and the selected half-precision storage type |
| BM25 | Lexical text ranking used for exact terms/names |
| RRF | Reciprocal rank fusion; combines candidate ranking positions |
| Reranker | Optional bounded HTTP question/passage scoring adapter; disabled by default; approved endpoint/model remains to be qualified |
| Document review | Subtype and source-backed proposal decisions retained in source metadata |
| Session context selector | Company session context model decision to load bounded prior context only when required |
| Bounded reachability | Edge-snapshot traversal with timeout/size safeguards, replacing path enumeration |
| Child chunk | Small embedded, searchable, citeable evidence unit |
| Parent passage | Bounded surrounding text for context; not a separate search hit |
| Projection | Rebuildable search copy of authoritative records |
| Backfill | Populate/repair derived records from existing authoritative data |
| Reingestion | Rerun source processing when extraction/chunks/embeddings must change |
| Stored-document refresh | Operator command that processes retained originals/caches without another upload; guards citations and checkpoints projection |
| Retrieval evaluator | [Document-only report benchmark](../quality/document-retrieval-evaluator.md); separate initial-search and expanded cited-child scores, distinct from live chat answer verification |
| Answer MRR | Mean reciprocal first prefix rank covering all reviewed literal expected phrases |
| Scope | Team/workspace visibility association; requires trusted authorization for production use |
| Session memory | Compact state and history for one conversation |
| Long-term memory | Governed shared knowledge with lifecycle, provenance and review |
| Tool trace | Structured record of selected tool executions and outcomes |
| LangGraph | Explicit stateful workflow orchestration |
| LangChain | Typed tools and integrations inside workflows |
| Docling | Backend-owned document converter; company runtime is temporary host-side |
| Coder | Company Linux development/runtime workspace |
| Podman Compose | Company implementation behind the `docker compose` wrapper |
| Nexus | Approved company artifact/package/image infrastructure |
| MELT | Metrics, events, logs and traces; broad live integration remains roadmap |

## Find setup and current application documentation

- [Step-by-step setup](../setup-instructions/README.md): CA trust, company containers/databases, temporary Docling, OpenSearch, testing, recovery, personal local development, and feature setup checklists.
- [Project README](../../README.md): local setup, current capabilities and prerequisites.
- [Documentation index](../../docs/index.md) and [source-flow router](../../structure.md): navigation.
- [Frontend flow](../../docs/app/frontend-flow.md), [backend graph flow](../../docs/app/backend-graph-flow.md), [CSV flow](../../docs/app/csv-import-flow.md).
- [Graph chat flow](../../docs/app/graph-chat-flow.md) and [memory flow](../../docs/app/memory-flow.md).
- [Graph schema](../../docs/graph-schema.md) and [database router](../../docs/database.md).
- [Docling guide](../../docs/app/docling-trial.md), [parent/child guide](../../docs/app/parent-child-chunks.md), [OpenSearch/backfill runbook](../../docs/app/opensearch-trial.md). The historical `trial` filenames do not imply these implementations are absent.

## Find AI, memory, and document search documentation

- [AI architecture router](../../docs/ai-agent-architecture.md).
- [Current workflow](../../docs/ai/current-graph-chat.md), [tool safety](../../docs/ai/tool-safety.md), [current memory](../../docs/ai/current-memory.md).
- [Agent roadmap](../../docs/ai/agent-roadmap.md), [bounded evidence](../../docs/ai/bounded-evidence-gathering.md), [retrieval evaluation](../../docs/ai/retrieval-evaluation.md).
- [Future RAG improvements](../../docs/future-rag-improvements.md) and [Postgres fallback design](../../docs/rag/plan-b/overview.md).
- [Company report evaluator contract](../../company-context/company_code/backend/app/evaluation_test/evidence_rag/README.md), [interview evaluator walkthrough](../../docs/interview/rag-evaluator.md), and [dedicated evaluator guide](../quality/document-retrieval-evaluator.md).
- [Stored-document refresh commands](../code-changes.md#reprocess-existing-documents-after-processing-or-review-changes) and [refresh safeguards](../company/operations.md#understand-stored-document-refresh-and-handle-failures).

## Find company operations and development guides

- [Company environment](../company/environment.md): Coder, Podman, Nexus, TLS, and storage.
- [Source code and update process](../company/source-code-and-update-process.md): source boundaries and future updates.
- [Operations](../company/operations.md): startup, diagnostics, refresh, and repair.
- [Backend](../development/backend.md), [Neo4j](../data/neo4j.md),
  [AI workflow](../ai/investigation-workflow.md), and
  [local setup](../setup-instructions/08-local-development.md): implementation details.

## Find planned architecture and feature work

- [Roadmap router](../../docs/future-architecture.md), [target shape](../../docs/architecture/target-shape.md), [current versus future](../../docs/architecture/current-vs-future.md).
- [Observability](../../docs/architecture/observability.md), [discovery](../../docs/architecture/kubernetes-discovery.md), [detection/incidents](../../docs/architecture/detection-incidents.md).
- [Frontend roadmap](../../docs/architecture/frontend-roadmap.md), [backend roadmap](../../docs/architecture/backend-roadmap.md), [chat-ops](../../docs/architecture/chat-ops.md).
- [Reliability follow-ups](../../docs/interview/reliability-and-day-2-operations.md).

If sources disagree, inspect current code and dated company evidence before changing a claim. Report uncertainty explicitly, preserve company safeguards, and update the focused owner document alongside this onboarding guide when a future implementation changes behavior.
