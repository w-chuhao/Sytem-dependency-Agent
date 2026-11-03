# Company snapshot refresh — November 3, 2026

Reconciled the company source reference against 101 available transfer package
references and their revision families. The authority is the existing snapshot
plus applicable transferred production files, not a live company export.

The refresh changes or adds 152 source, configuration-example, test, guide and
provenance files. All incoming packages remain unchanged. Exact origins and
before/after hashes are in the [machine-readable report](snapshot-refresh-2026-11-03.json).
A local reversible backup of replaced paths is under `.codex-work/`.

Validation: 615 backend tests passed with 9 skipped, including a fresh run from
the updated snapshot. All 25 frontend tests, TypeScript checking, the Vite build,
Python compilation and R32 installed-source preflight/provider scan passed.
Frontend validation used shared local dependencies outside the snapshot and
Vite's runner config loader for the Windows sandbox.

No data, model/gateway, container or live deployment operations were performed.
Private settings and pre-existing generated directories were preserved. An
existing `frontend/dist/` is outside this source refresh; rebuild from the new
source before using generated assets. Linux wrappers and requirements were
normalized to LF; no dependency lock was regenerated.

Newer snapshot evaluator docs/sample were retained. Three offline unit fixtures
or assertions were reconciled with the combined baseline; three existing search
and ranking suites were added. Production behavior was not changed merely to
make obsolete tests pass. Read the [session handover](../sessions/current-session-2026-11-03.md)
for details and the [snapshot README](../../company_code/README.md) for scope.

## Changed paths

| Path | Selected source |
| --- | --- |
| `.env.example` | `company_handover_env_examples_r2_2026-11-02` |
| `AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `compose.yaml` | `company_shared_knowledge_search_hotfix_r24_2026-10-19` |
| `PREPARE_FRESH_MACHINE.sh` | `company_persistent_database_volumes_auth_r2_2026-09-28` |
| `backend/.env.example` | `company_handover_env_examples_r2_2026-11-02` |
| `backend/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `docs/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `frontend/.env.example` | `company_handover_env_examples_r2_2026-11-02` |
| `frontend/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/future-changes.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/initial-setup.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/README.md` | `company_handover_env_examples_r2_2026-11-02` |
| `scripts/company/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `scripts/company/compose.sh` | `company_handover_env_examples_r2_2026-11-02` |
| `scripts/company/docling-deploy.sh` | `company_handover_env_examples_r2_2026-11-02` |
| `scripts/company/docling-runtime.sh` | `company_handover_env_examples_r2_2026-11-02` |
| `scripts/company/fresh-setup.sh` | `company_handover_env_examples_r2_2026-11-02` |
| `scripts/company/docling_runtime/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `scripts/company/docling_runtime/requirements.txt` | `company_handover_env_examples_r2_2026-11-02` |
| `scripts/company/docling_runtime/runtime.env.example` | `company_handover_env_examples_r2_2026-11-02` |
| `scripts/company/opensearch_runtime/.gitignore` | `company_evidence_opensearch_single_compose_r22_2026-10-16` |
| `infra/neo4j/bootstrap-fresh-volume.sh` | `company_docling_full_latest_r9_2026-10-09` |
| `infra/neo4j/cypher-shell-direct.sh` | `company_docling_full_latest_r9_2026-10-09` |
| `infra/neo4j/neo4j-direct-entrypoint.sh` | `company_docling_full_latest_r9_2026-10-09` |
| `infra/sql/postgres-entrypoint.sh` | `company_docling_postgres18_r10_2026-10-12` |
| `infra/sql/postgres.env.example` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/ai/investigation-workflow.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/ai/memory-and-review.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/architecture/product-and-status.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/architecture/system-design.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/company/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/company/environment.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/company/operations.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/company/source-and-revisions.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/data/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/data/neo4j.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/data/postgres.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/data/rag-and-opensearch.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/development/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/development/backend.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/development/frontend.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/environment-examples/.env.example` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/environment-examples/README.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/quality/verification-and-evaluation.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/reference/glossary-and-source-map.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/roadmap/future-platform.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/setup-instructions/01-prerequisites-and-ca.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/setup-instructions/02-configuration.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/setup-instructions/03-company-containers-and-databases.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/setup-instructions/04-temporary-docling.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/setup-instructions/05-opensearch.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/setup-instructions/06-testing-and-first-use.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/setup-instructions/07-recovery-and-maintenance.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/setup-instructions/08-local-development.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/setup-instructions/09-setup-history.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/setup-instructions/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/setup-instructions/README.md` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/environment-examples/backend/.env.example` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/environment-examples/frontend/.env.example` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/environment-examples/scripts/company/docling_runtime/runtime.env.example` | `company_handover_env_examples_r2_2026-11-02` |
| `handover/environment-examples/infra/sql/postgres.env.example` | `company_handover_env_examples_r2_2026-11-02` |
| `frontend/src/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `frontend/src/api/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `frontend/src/components/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `frontend/src/graph/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `frontend/src/hooks/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `frontend/src/hooks/useGraphChat.ts` | `company_chat_continuity_r1_2026-11-02` |
| `frontend/src/styles/import-preview.css` | `company_csv_import_preview_pagination_r1_2026-10-20` |
| `frontend/src/components/import/ImportPreview.tsx` | `company_csv_import_preview_pagination_r1_2026-10-20` |
| `frontend/src/components/import/importPreviewPagination.ts` | `company_csv_import_preview_pagination_r1_2026-10-20` |
| `docs/ai/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `docs/app/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `docs/architecture/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `docs/company-context/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `docs/database/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `backend/app/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `backend/app/main.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/migrations/20261014_evidence_chunk_parents.sql` | `company_handover_env_examples_r2_2026-11-02` |
| `backend/migrations/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `backend/migrations/README.md` | `company_handover_env_examples_r2_2026-11-02` |
| `backend/tests/test_ai_agent_pipeline.py` | `snapshot test reconciliation` |
| `backend/tests/test_evidence_v4_retrieval.py` | `snapshot test reconciliation` |
| `backend/tests/test_graph_chat_service.py` | `snapshot test reconciliation` |
| `backend/tests/test_ingestion_pipeline.py` | `snapshot test reconciliation` |
| `backend/tests/test_opensearch_evidence_trial.py` | `snapshot test reconciliation` |
| `backend/tests/test_shared_knowledge_search.py` | `snapshot test reconciliation` |
| `backend/app/api/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `backend/app/api/knowledge_routes.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/core/config.py` | `company_evidence_v4_retrieval_r32_2026-11-03` |
| `backend/app/repositories/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `backend/app/repositories/evidence_repository.py` | `company_evidence_document_review_r31_2026-10-29` |
| `backend/app/repositories/long_term_memory_repository.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/repositories/operational_data_repository.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `backend/app/services/ai_agent/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `backend/app/services/ai_agent/knowledge_intent.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/services/ai_agent/run_context.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/ai_agent/tool_execution_guard.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/ai_model/ai_clients.py` | `company_evidence_rag_ai_judge_r27_2026-10-22` |
| `backend/app/services/evidence/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `backend/app/services/evidence/chunk_hierarchy.py` | `company_evidence_opensearch_single_compose_r22_2026-10-16` |
| `backend/app/services/evidence/content_quality.py` | `company_evidence_content_quality_r29_2026-10-22` |
| `backend/app/services/evidence/context.py` | `company_evidence_opensearch_single_compose_r22_2026-10-16` |
| `backend/app/services/evidence/document_processor.py` | `company_evidence_content_quality_r29_2026-10-22` |
| `backend/app/services/evidence/opensearch_backfill.py` | `company_evidence_opensearch_single_compose_r22_2026-10-16` |
| `backend/app/services/evidence/opensearch_trial.py` | `company_evidence_opensearch_single_compose_r22_2026-10-16` |
| `backend/app/services/evidence/parent_backfill.py` | `company_evidence_opensearch_single_compose_r22_2026-10-16` |
| `backend/app/services/evidence/reranking.py` | `company_evidence_v4_retrieval_r32_2026-11-03` |
| `backend/app/services/evidence/retrieval.py` | `company_evidence_v4_retrieval_r32_2026-11-03` |
| `backend/app/services/evidence/retrieval_intent.py` | `company_evidence_v4_retrieval_r32_2026-11-03` |
| `backend/app/services/evidence/service.py` | `company_evidence_document_review_r31_2026-10-29` |
| `backend/app/services/evidence/__init__.py` | `company_shared_knowledge_search_hotfix_r24_2026-10-19` |
| `backend/app/services/graph/graph_chat_support.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/graph_chat/intent_routing.py` | `company_ai_agent_tool_orchestration_r5_2026-10-05` |
| `backend/app/services/knowledge/service.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/services/knowledge/__init__.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/services/memory/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `backend/app/services/memory/coordinator.py` | `company_chat_continuity_r3_2026-11-02` |
| `backend/app/services/memory/tool_trace.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/operational_data/catalog.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/operational_data/schemas.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/operational_data/service.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/operational_data/__init__.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/shared/constants.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/memory/long_term/opensearch_backfill.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/services/memory/long_term/search_projection.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/services/memory/long_term/service.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/services/memory/short_term/session_memory.py` | `company_chat_continuity_r1_2026-11-02` |
| `backend/app/services/graph_chat/chat_service/routing.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/graph_chat/chat_service/service.py` | `company_chat_continuity_r3_2026-11-02` |
| `backend/app/services/evidence/conversion/normalizer.py` | `company_evidence_content_quality_r29_2026-10-22` |
| `backend/app/services/ai_agent/langgraph_workflow/edges.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/services/ai_agent/langgraph_workflow/nodes.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/services/ai_agent/langgraph_workflow/workflow.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/services/ai_agent/tools/dependency_graph.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/ai_agent/tools/evidence_search.py` | `company_evidence_opensearch_single_compose_r22_2026-10-16` |
| `backend/app/services/ai_agent/tools/knowledge_search.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/services/ai_agent/tools/long_term_memory.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/ai_agent/tools/operational_data.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/ai_agent/tools/operational_data_schemas.py` | `company_ai_agent_tool_orchestration_r6_2026-10-13` |
| `backend/app/services/ai_agent/tools/tool_metadata.py` | `company_shared_knowledge_search_r23_2026-10-19` |
| `backend/app/evaluation_test/evidence_rag/cases.py` | `company_evidence_rag_ai_judge_r27_2026-10-22` |
| `backend/app/evaluation_test/evidence_rag/diagnostics.py` | `company_evidence_rag_compact_report_r26_2026-10-21` |
| `backend/app/evaluation_test/evidence_rag/retrieval.py` | `company_evidence_rag_answer_hit_r25_2026-10-20` |
| `backend/app/evaluation_test/evidence_rag/scoring.py` | `company_evidence_rag_ai_judge_r27_2026-10-22` |
| `backend/app/evaluation_test/evidence_rag/relevance/contract.py` | `company_evidence_rag_compact_judge_r28_2026-10-22` |
| `backend/app/evaluation_test/evidence_rag/relevance/runtime.py` | `company_evidence_rag_ai_judge_r27_2026-10-22` |
| `backend/app/evaluation_test/evidence_rag/relevance/service.py` | `company_evidence_rag_compact_judge_r28_2026-10-22` |
| `backend/app/evaluation_test/evidence_rag/relevance/__init__.py` | `company_evidence_rag_ai_judge_r27_2026-10-22` |
| `backend/tests/AGENTS.md` | `company_handover_env_examples_r2_2026-11-02` |
| `README.md` | `November 3 source provenance update` |
