# Company handbook Markdown-only R9 - November 11, 2026

Cumulative replacement for R7's full Markdown bundle plus the R8 shortcut file:
108 destination Markdown documents. Includes earlier R1-R6 handbook/CSV-guide
Markdown scope, R36 withdrawal/proposal pages and R5 configuration explanations.
Earlier docs ZIPs are not needed for these paths; non-Markdown examples stay separate.

## Take over the shared company repository

Company Coder, repository, Nexus, model and certificate access is assumed.
Documentation starts from the shared company project root: check storage,
preserve working private configuration and retained data, fill missing settings,
prepare host Docling, then start stores/search/API/workers/frontend in the
specified order. Configure certificate trust only if missing or changed.

The prerequisite chapter, setup index/checklist, handbook entry points,
environment/source guidance, deployment guide and agent guidance follow this
rule. Disk-space checks remain. The shared company's backend/frontend are its
application; the parent Windows development stack is separate. Generic snapshot
Dockerfiles do not reproduce live approved Nexus/CA builds; retain those working
company build files when applying source changes.

## Copy individual files into Coder

Unzip locally into a separate folder outside project checkouts. Compare each
listed destination with the live remote checkout and merge newer/conflicting
edits before copying individual files or their complete contents into Coder.
Keep this transport README locally; do not replace the project's root README.md
with it. ZIP upload and remote extraction are not needed.

This package is Markdown only and needs no rebuild, restart, migration, refresh
or backfill. No application code, SQL, templates/settings, CSV, tests, interview
material, credentials or certificates are shipped. R5 non-Markdown environment
examples remain separate. These docs describe the existing V5 company baseline;
latest answer-presentation behavior requires R38 or equivalent runtime (includes
R37). R36 rollback is separate if V6 was installed. V6 remains a future proposal.

All destination files match the company candidate at packaging time. Prepared
only; sending, Coder installation and live model behavior are unverified.

## Exact destination files

- `backend/migrations/README.md`
- `docs/AGENTS.md`
- `docs/ai-agent-architecture.md`
- `docs/ai/AGENTS.md`
- `docs/ai/agent-roadmap.md`
- `docs/ai/bounded-evidence-gathering.md`
- `docs/ai/claim-grounding.md`
- `docs/ai/conversational-retrieval.md`
- `docs/ai/current-graph-chat.md`
- `docs/ai/current-memory.md`
- `docs/ai/memory-roadmap.md`
- `docs/ai/retrieval-evaluation.md`
- `docs/ai/tool-safety.md`
- `docs/app/AGENTS.md`
- `docs/app/backend-graph-flow.md`
- `docs/app/csv-import-flow.md`
- `docs/app/current-flow.md`
- `docs/app/docling-trial.md`
- `docs/app/document-review.md`
- `docs/app/evidence-content-quality.md`
- `docs/app/frontend-flow.md`
- `docs/app/graph-chat-flow.md`
- `docs/app/memory-flow.md`
- `docs/app/opensearch-trial.md`
- `docs/app/parent-child-chunks.md`
- `docs/app/rag-v4-retrieval.md`
- `docs/architecture/AGENTS.md`
- `docs/architecture/ai-layer.md`
- `docs/architecture/backend-roadmap.md`
- `docs/architecture/chat-ops.md`
- `docs/architecture/current-vs-future.md`
- `docs/architecture/detection-incidents.md`
- `docs/architecture/document-conversion.md`
- `docs/architecture/evidence-references.md`
- `docs/architecture/frontend-roadmap.md`
- `docs/architecture/graph-data-layer.md`
- `docs/architecture/ingestion-enrichment.md`
- `docs/architecture/kubernetes-discovery.md`
- `docs/architecture/long-term-memory.md`
- `docs/architecture/observability.md`
- `docs/architecture/opensearch-evidence.md`
- `docs/architecture/rag-evaluation.md`
- `docs/architecture/target-shape.md`
- `docs/chatbot.md`
- `docs/database.md`
- `docs/database/AGENTS.md`
- `docs/database/future-rag-opensearch.md`
- `docs/database/inspection-queries.md`
- `docs/database/memory-pipeline.md`
- `docs/database/neo4j.md`
- `docs/database/overview.md`
- `docs/database/postgres-long-term-memory.md`
- `docs/database/postgres-session-memory.md`
- `docs/deployment-plan.md`
- `docs/future-architecture.md`
- `docs/future-rag-improvements.md`
- `docs/graph-schema.md`
- `docs/index.md`
- `docs/rag/plan-b/agent-tool-boundary.md`
- `docs/rag/plan-b/ai-human-review.md`
- `docs/rag/plan-b/continuous-monitoring.md`
- `docs/rag/plan-b/evaluation.md`
- `docs/rag/plan-b/hybrid-retrieval.md`
- `docs/rag/plan-b/implementation-sequence.md`
- `docs/rag/plan-b/ingestion.md`
- `docs/rag/plan-b/migration-to-opensearch.md`
- `docs/rag/plan-b/overview.md`
- `docs/rag/plan-b/postgres-search-schema.md`
- `docs/rag/plan-b/query-flow.md`
- `docs/rag/plan-b/store-responsibilities.md`
- `handover/AGENTS.md`
- `handover/README.md`
- `handover/ai/investigation-workflow.md`
- `handover/ai/memory-and-review.md`
- `handover/architecture/features-and-user-workflows.md`
- `handover/architecture/system-design.md`
- `handover/code-changes.md`
- `handover/company/AGENTS.md`
- `handover/company/environment.md`
- `handover/company/operations.md`
- `handover/company/source-code-and-update-process.md`
- `handover/csv-import/README.md`
- `handover/data/AGENTS.md`
- `handover/data/document-processing-and-search.md`
- `handover/data/neo4j.md`
- `handover/data/postgres.md`
- `handover/development/AGENTS.md`
- `handover/development/backend.md`
- `handover/development/frontend.md`
- `handover/environment-examples/README.md`
- `handover/future-changes.md`
- `handover/initial-setup.md`
- `handover/quality/testing-and-search-evaluation.md`
- `handover/reference/glossary-and-source-map.md`
- `handover/roadmap/future-platform.md`
- `handover/setup-instructions/01-prerequisites-and-ca.md`
- `handover/setup-instructions/02-configuration.md`
- `handover/setup-instructions/03-company-containers-and-databases.md`
- `handover/setup-instructions/04-docling-installation-and-recovery.md`
- `handover/setup-instructions/05-opensearch.md`
- `handover/setup-instructions/06-testing-and-first-use.md`
- `handover/setup-instructions/07-recovery-and-maintenance.md`
- `handover/setup-instructions/08-local-development.md`
- `handover/setup-instructions/09-setup-principles-and-feature-checklist.md`
- `handover/setup-instructions/AGENTS.md`
- `handover/setup-instructions/README.md`
- `handover/shortcut-command.md`
- `structure.md`
