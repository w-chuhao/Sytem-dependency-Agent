# Glossary and maintained source map

[Back to handbook](../README.md)

## Terminology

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
| Cross-encoder | A proposed question/passage reranker; not currently configured |
| Child chunk | Small embedded, searchable, citeable evidence unit |
| Parent passage | Bounded surrounding text for context; not a separate search hit |
| Projection | Rebuildable search copy of authoritative records |
| Backfill | Populate/repair derived records from existing authoritative data |
| Reingestion | Rerun source processing when extraction/chunks/embeddings must change |
| Stored-document refresh | R30 operator command that processes retained originals/caches without another upload; guards citations and checkpoints projection |
| Retrieval evaluator | Document-only report-v22 benchmark; distinct from live chat answer verification |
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
| R revision | Revision within a specific transfer family, not a global release number |
| MELT | Metrics, events, logs and traces; broad live integration remains roadmap |

## Current application documentation

- [Step-by-step setup](../setup-instructions/README.md): CA trust, company containers/databases, temporary Docling, OpenSearch, testing, recovery, personal local development and setup history.
- [Project README](../../README.md): local setup, current capabilities and prerequisites.
- [Documentation index](../../docs/index.md) and [source-flow router](../../structure.md): navigation.
- [Frontend flow](../../docs/app/frontend-flow.md), [backend graph flow](../../docs/app/backend-graph-flow.md), [CSV flow](../../docs/app/csv-import-flow.md).
- [Graph chat flow](../../docs/app/graph-chat-flow.md) and [memory flow](../../docs/app/memory-flow.md).
- [Graph schema](../../docs/graph-schema.md) and [database router](../../docs/database.md).
- [Docling guide](../../docs/app/docling-trial.md), [parent/child guide](../../docs/app/parent-child-chunks.md), [OpenSearch/backfill runbook](../../docs/app/opensearch-trial.md). The historical `trial` filenames do not imply these implementations are absent.

## AI, memory and retrieval design

- [AI architecture router](../../docs/ai-agent-architecture.md).
- [Current workflow](../../docs/ai/current-graph-chat.md), [tool safety](../../docs/ai/tool-safety.md), [current memory](../../docs/ai/current-memory.md).
- [Agent roadmap](../../docs/ai/agent-roadmap.md), [bounded evidence](../../docs/ai/bounded-evidence-gathering.md), [retrieval evaluation](../../docs/ai/retrieval-evaluation.md).
- [Future RAG improvements](../../docs/future-rag-improvements.md) and [Postgres fallback design](../../docs/rag/plan-b/overview.md).
- [Company report-v22 evaluator contract](../../company-context/company_code/backend/app/evaluation_test/evidence_rag/README.md), [interview evaluator walkthrough](../../docs/interview/rag-evaluator.md), and [handover evaluation runbook](../quality/verification-and-evaluation.md).
- [Stored-document refresh operations](../company/operations.md#stored-document-refresh-r30) and [R30 transfer instructions](../../company-context/transfers/company_evidence_rag_refresh_r30_2026-10-27/README.md).

## Company context

- [Company context index](../../company-context/archive/sessions/README.md): current interpretation and authority order.
- [Snapshot README](../../company-context/company_code/README.md) and [current-company-code notes](../../company-context/references/current-company-code.md): provenance and limits.
- [Coder environment](../../company-context/environment/coder-environment.md), [AI provider rules](../../company-context/environment/ai-provider-and-models.md), [RAG findings](../../company-context/references/rag-and-evaluation.md).
- [Revision ledger](../../company-context/references/transfer-revisions.md) and [transfer archive index](../../company-context/transfers/README.md): dependency selection.
- [October 27 refresh checkpoint](../../company-context/archive/sessions/current-session-2026-10-27.md), [October 22 evaluator/quality evidence](../../company-context/archive/sessions/current-session-2026-10-22.md), and [October 20 successful shared search](../../company-context/archive/sessions/current-session-2026-10-20.md).
- Earlier: [October 19 runtime evidence](../../company-context/archive/sessions/current-session-2026-10-19.md), [October 16 rollout](../../company-context/archive/sessions/current-session-2026-10-16.md), [October 14 diagnosis](../../company-context/archive/sessions/current-session-2026-10-14.md).
- [October 12 PostgreSQL correction](../../company-context/archive/sessions/current-session-2026-10-12.md), [October 9 setup](../../company-context/archive/sessions/current-session-2026-10-09.md), [September 28 persistence/auth](../../company-context/archive/sessions/current-session-2026-09-28.md).

Raw context under `company-context/archive/raw/` is historical preservation, not a current runbook. Newer focused chapters supersede old MXBai, PostgreSQL 16, combined-worker and reset commands where explicitly documented.

## Future architecture

- [Roadmap router](../../docs/future-architecture.md), [target shape](../../docs/architecture/target-shape.md), [current versus future](../../docs/architecture/current-vs-future.md).
- [Observability](../../docs/architecture/observability.md), [discovery](../../docs/architecture/kubernetes-discovery.md), [detection/incidents](../../docs/architecture/detection-incidents.md).
- [Frontend roadmap](../../docs/architecture/frontend-roadmap.md), [backend roadmap](../../docs/architecture/backend-roadmap.md), [chat-ops](../../docs/architecture/chat-ops.md).
- [Reliability follow-ups](../../docs/interview/reliability-and-day-2-operations.md).

If sources disagree, inspect current code and dated company evidence before changing a claim. Report uncertainty explicitly, preserve company safeguards, and update the focused owner document alongside this onboarding guide when a future implementation changes behavior.
