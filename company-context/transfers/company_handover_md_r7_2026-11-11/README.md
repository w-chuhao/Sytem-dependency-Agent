# Company handbook Markdown-only R7 - November 11, 2026

Cumulative replacement for Markdown-only R6, incorporating its 107 destination
files (R4's handbook/supporting docs plus R36 additions and R5 configuration
explanations). Earlier documentation ZIPs are not needed for these paths.

The R6 ZIP passed CRC and all file-link checks against the company snapshot.
Its conversational-retrieval page predated the R37/R38 answer-presentation
changes. This refresh includes that current contract and updates the AI handover
and first-use checks: simple lookups stay concise, non-simple investigations
request AI explanation, outage answers end with supported recovery checks, and
next-step requests put actions directly in answer. Four outdated heading links
in the AI/legacy handover are repaired. V6 remains a future proposal.

## Copy files into remote Coder

Unzip locally into a separate folder outside project checkouts. Keep this
transport README locally; do not copy it over the project's root README.md.
Compare each destination with the live remote NGINe Coder checkout and merge
newer/conflicting edits before copying individual files or their full contents
at the relative paths below. ZIP upload and remote extraction are not needed.

Markdown copying requires no rebuild, restart, migration, backfill, refresh or
re-embedding. This package carries documentation only. It does not install the
R37/R38 runtime behavior or perform the R36 rollback. The documented latest
answer behavior requires evidence R38 (which carries R37) or equivalent merged
runtime changes on the compatible V5 baseline. If V6 remains installed, use the
separate R36 rollback instructions first. R5 non-Markdown environment examples
remain separate; preserve existing private settings and data.

All destination files match the company candidate at packaging time. No code,
SQL, CSV, settings/templates, tests, interview material or private files are
included. Prepared only; sending, installation and live acceptance are unconfirmed.

## Exact destination Markdown files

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
- `structure.md`
