# Company transfer versions

## Handover R12 - document versioning plan - November 27, 2026

<a id="company_handover_document_versioning_r12_2026-11-27"></a>

- User requested a Markdown implementation plan under handover, related AGENTS.md
  guidance, and a narrow company transfer. Whole-file replacement, automatic
  processing/embeddings/search updates, retryable activation, historical citations,
  memory support review, and one current plus two historical versions with
  reference-protected exceptions are explicitly future work. No runtime change.
- Additive/non-cumulative documentation overlay on R11/R10/R9 or equivalent current
  handbook; R9 incorporates R1-R8. No earlier revision is included cumulatively.
  Runtime evidence R44 and its baseline remain separate; no runtime revision is
  required merely to copy/read these docs. Existing refresh/reindex descriptions
  reflect the saved company candidate; live source/runtime must be checked before
  future implementation. Earlier prepared artifacts are retained unchanged.
- Exact five destination paths, synchronized to local handbook and company snapshot:
  - `handover/roadmap/document-versioning.md`
  - `handover/roadmap/AGENTS.md`
  - `handover/AGENTS.md`
  - `handover/README.md`
  - `handover/roadmap/future-platform.md`
- [ZIP](company_handover_document_versioning_r12_2026-11-27.zip),
  [individual files](company_handover_document_versioning_r12_2026-11-27/),
  [copy instructions](company_handover_document_versioning_r12_2026-11-27/README.md).
  Six members including local-only README, 15514 bytes; SHA-256
  `0b7364f182a14614912f7805ef7546f95c7c27f24f4c5ccf8c2bc6918ea27940`.
  Inventory/CRC, snapshot/staging/member byte equality and changed handbook
  relative-link targets verified. Local docs match except for preserved company
  AGENTS.md wording that does not assume a company-context tree exists in Coder. No runtime tests/builds for Markdown-only edits.
  No tests, JSON, private data/config, manifests, installers or copy-list artifacts
  shipped. No new code commit/tag recorded; documentation candidate is uncommitted.
- Snapshot and relevant retrieval/source references synchronized; dated session
  recorded at `archive/sessions/current-session-2026-11-27.md`. Existing runtime,
  providers, models, settings, databases and indexes untouched. No live operation.
  Prepared only; sending, live comparison/copying and deployment unverified.
  Extract locally outside checkouts, compare/merge the five individual files into
  Coder, and leave transport README/ZIP local. No rebuild/migration needed.
  Latest prepared handbook R12; latest confirmed-sent handbook revision/date
  remains unknown. Next handbook **R13**; next evidence remains **R45**.

## Evidence R44 - reviewed learning and preview-only overviews - November 19, 2026

<a id="company_evidence_reviewed_memory_r44_2026-11-19"></a>

- Additive/non-cumulative runtime/frontend/docs overlay requiring R43 on R42 and
  their recorded restored V5/R33/R36/R38, earlier evidence/agent/continuity and
  compatible Docling baseline, or verified equivalent merged behavior. R38 includes
  R37. Apply R36 first if withdrawn R34/V6 is installed; cancelled R35 is not needed.
  R39-R41 evaluator changes remain independent. Earlier pending packages retained.
- Removes document promotion (HTTP 410 plus service block), keeps explicit temporary
  overviews including company multiple-source selection, adds admitted reusable
  learning and explicit human review. Two distinct incidents for cross-case learning,
  three for conditional patterns, or attributed undocumented user outcomes. No new
  durable preferences/plain report summaries; no auto-activation after evaluation.
- Legacy rows retained but excluded until re-curated. Shared and direct recall,
  SQL/vector fallback, index rechecks/projection/reconciliation require current-policy
  approval. Documents remain independent, with two approved memories per question;
  memory failures retain document results. Scoped original support is conditional,
  bounded to two calls/six anchors per run, with cache reuse and source outcomes
  supplied to writer/verifier. No extra retrieval solely to manufacture learning.
- Handover defines future authentication/authorization ownership and acceptance;
  no runtime identity/permission system is introduced. Existing JSONB/details,
  evidence links and statuses reused: no migration, new dependency or provider change.
- Exact 36 destination paths (30 production plus six owning guides):
  - `backend/app/api/evidence_routes.py`
  - `backend/app/api/graph_ai_routes.py`
  - `backend/app/repositories/evidence_repository.py`
  - `backend/app/repositories/ingestion_pipeline_repository.py`
  - `backend/app/repositories/long_term_memory_repository.py`
  - `backend/app/services/ai_agent/constants.py`
  - `backend/app/services/ai_agent/evidence_sufficiency.py`
  - `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
  - `backend/app/services/ai_agent/run_context.py`
  - `backend/app/services/ai_agent/tools/evidence_search.py`
  - `backend/app/services/ai_agent/tools/knowledge_search.py`
  - `backend/app/services/ai_agent/tools/long_term_memory.py`
  - `backend/app/services/ai_agent/tools/memory_schemas.py`
  - `backend/app/services/ai_agent/tools/tool_metadata.py`
  - `backend/app/services/evidence/service.py`
  - `backend/app/services/knowledge/service.py`
  - `backend/app/services/memory/coordinator.py`
  - `backend/app/services/memory/ingestion/pipeline.py`
  - `backend/app/services/memory/long_term/admission.py`
  - `backend/app/services/memory/long_term/curation.py`
  - `backend/app/services/memory/long_term/retrieval/service.py`
  - `backend/app/services/memory/long_term/service.py`
  - `backend/app/services/memory/long_term/source_evidence.py`
  - `backend/app/services/shared/constants.py`
  - `docs/ai/conversational-retrieval.md`
  - `docs/ai/current-graph-chat.md`
  - `docs/ai/current-memory.md`
  - `frontend/src/api/aiApi.ts`
  - `frontend/src/api/evidenceApi.ts`
  - `frontend/src/components/MemoryReviewWorkspace.tsx`
  - `frontend/src/components/import/EvidenceImportPanel.tsx`
  - `frontend/src/graph/types.ts`
  - `frontend/src/hooks/useEvidenceImport.ts`
  - `handover/ai/investigation-workflow.md`
  - `handover/roadmap/future-platform.md`

- [ZIP](company_evidence_reviewed_memory_r44_2026-11-19.zip), [individual files](company_evidence_reviewed_memory_r44_2026-11-19/),
  [instructions](company_evidence_reviewed_memory_r44_2026-11-19/README.md). 37 members including local-only README;
  126123 bytes; SHA-256 `dd206fcf7ce0df77f193afd3073e883dc2f265749f404a09cdab1bb2811b750e`. CRC/inventory and normalized
  snapshot/staging/member equality verified. No tests, caches, JSON, private config,
  secrets/data, manifests, copy lists or installer/helper included.
- Snapshot tests retained locally: full backend **638 local passed/2 skipped** and
  **732 company passed/9 skipped**; each frontend **26 tests**, typecheck/build passed.
  Company frontend checked in an isolated local copy with installed local dependencies.
  Existing notices: LangGraph deprecation and Vite bundle size. Offline contract,
  provenance/bounds and lifecycle tests do not establish semantic novelty, improved
  answers or live model compliance. No private production data/logs used.
- Snapshot synchronized, preserving provider/JSON parser/semantic selector and
  R42/R43 behavior. Reference HEAD `3281914fbbf67b26addc9bc09e274ca26d2b91e1`;
  exact candidate uncommitted, no identifying commit/tag. Prepared; sending,
  live comparison/copy, private registry/container builds, deployment and real-model
  acceptance unverified. No live model/database call, migration or backfill ran.
  Deploy individual files after local extraction/comparison; rebuild shared backend
  and frontend, recreate backend/memory-worker/evidence-worker/frontend separately.
  Optional existing memory-index reconciliation changes only the search projection.
  Next evidence **R45**; handbook remains next **R12** (coupled notes ship in R44).

## Evidence R43 - interpret answers and reconcile historical evidence - November 19, 2026

<a id="company_evidence_answer_explanation_r43_2026-11-19"></a>

- Narrow additive/non-cumulative follow-up requiring R42 and its restored V5/R33/
  R36, R38 (incorporates R37), and earlier company prerequisites or verified
  equivalent merged source. R39-R41 evaluator updates stay independent. No
  earlier runtime files carried forward; R42 must already exist or be copied
  first. Original R42 ZIP/staging retained unchanged. No withdrawn R34 or
  cancelled R35 required. Earlier revision histories remain authoritative.
- Shared explanation guidance across agent brief, writer, graph fallback and
  verifier: interpret findings/consequences/history, preserve inline citations,
  avoid retrieval inventories/internal metadata unless relevant to the request.
  Incident-document history remains valid with zero dedicated memory records.
  Distinguish unknown incident facts from absent history. Verifier checks both
  prose fields and may correct an explanation while preserving a valid Overview.
  Removes the contradictory recommendations-only fallback rule. Prompt guidance,
  not deterministic semantic enforcement or a new claim-grounding validator.
- Exact five destination paths:
  - `backend/app/services/ai_agent/constants.py`
  - `backend/app/services/shared/constants.py`
  - `docs/ai/current-graph-chat.md`
  - `docs/ai/conversational-retrieval.md`
  - `handover/ai/investigation-workflow.md`
- Snapshot runtime/docs plus new `backend/tests/test_answer_explanations.py`
  synchronized. **176 local tests, 188 company tests passed**, using doubles.
  Document-only and mixed-memory cases exercise source delivery, shared-role
  guidance and explanation-only verifier corrections. Tests remain outside ZIP.
  Syntax/provider, CRC/inventory and snapshot/staging/member equality checked.
  No extra model call, schema, UI/API, config, provider, retrieval, ranking,
  embedding or memory-write change. No private logs or live service calls used.
- [ZIP](company_evidence_answer_explanation_r43_2026-11-19.zip),
  [individual files](company_evidence_answer_explanation_r43_2026-11-19/),
  [instructions](company_evidence_answer_explanation_r43_2026-11-19/README.md).
  Six members including local-only README; 30930 bytes; SHA-256
  `ba0055c917312de6c0c677cda38fc9924c0155275b5ade9b0c438da5af4f146e`.
  No tests, JSON, helpers, manifests, private configuration, credentials or data.
- Source: targeted local delta merged into company candidate, preserving semantic
  session instructions and provider/parser/retry behavior. Reference HEAD
  `3281914fbbf67b26addc9bc09e274ca26d2b91e1`; exact candidate uncommitted,
  no identifying commit/tag. Prepared; sending, live comparison/rebuild/deployment
  and model compliance unverified. Copy individual files into Coder after local
  extraction/comparison; rebuild shared backend and recreate all three consumers.
  R42 and R43 files can be applied before one rebuild. Next evidence R44; handbook R12.

## Evidence R42 - bounded chat context assembly - November 19, 2026

<a id="company_evidence_context_assembly_r42_2026-11-19"></a>

- Additive/non-cumulative runtime/docs overlay from the reconciled company
  snapshot. Requires restored V5/R33 and R38 (incorporates R37), with Evidence
  R5-R19, R22 (R20/R21), R23/R24, R29-R32, AI-agent R1-R6, chat-continuity R1/R3
  and compatible Docling R9-R11, or verified equivalent merged behavior. Apply
  R36 first if withdrawn R34/V6 is installed; cancelled R35 is not required.
  Retain evaluator R25-R28; R39-R41 remain independent, neither required nor
  repackaged. Earlier behavior is retained in the listed whole-file replacements;
  missing prerequisite paths are not supplied by this narrow overlay.
- Canonical context assembly enforces complete-prompt UTF-8 caps of 65536 agent,
  98304 writer, 131072 verifier and 65536 fallback bytes. Preserves provenance,
  historical labels and structured omission coverage; writer manifests prevent
  verifier approval without supporting context. Content-free diagnostics are
  logged and saved beside assistant display payloads, not replayed as history.
  Optional settings have defaults. No extra model call, dependency, API/frontend,
  schema, private env, model/output-budget, embedding, data or index change.
- Exact nineteen destination paths (sixteen Python files and three guides):
  - `backend/app/core/config.py`
  - `backend/app/services/ai_context/__init__.py`
  - `backend/app/services/ai_context/assembler.py`
  - `backend/app/services/ai_context/diagnostics.py`
  - `backend/app/services/ai_context/policy.py`
  - `backend/app/services/ai_context/records.py`
  - `backend/app/services/ai_context/rendering.py`
  - `backend/app/services/ai_context/selection.py`
  - `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
  - `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
  - `backend/app/services/ai_agent/workflow_state.py`
  - `backend/app/services/ai_model/ai_clients.py`
  - `backend/app/services/graph/graph_chat_support.py`
  - `backend/app/services/graph_chat/chat_service/service.py`
  - `backend/app/services/graph_chat/tool_explanations.py`
  - `backend/app/services/memory/coordinator.py`
  - `docs/ai/current-graph-chat.md`
  - `docs/ai/current-memory.md`
  - `handover/ai/investigation-workflow.md`
- Snapshot production, four new/affected test files and owning docs are synced.
  Company **185 focused tests passed**, including semantic follow-ups. Provider
  classes/unrelated explanation methods and parser ASTs are unchanged; semantic
  selector/prompt constants retained. Seven context modules match local source.
  Active provider scan, syntax, exact ZIP inventory/CRC and LF-normalized
  snapshot/staging/member equality passed. No live model/database/deployment calls.
- [ZIP](company_evidence_context_assembly_r42_2026-11-19.zip),
  [individual files](company_evidence_context_assembly_r42_2026-11-19/),
  [instructions](company_evidence_context_assembly_r42_2026-11-19/README.md).
  Twenty members including local-only README; 55773 bytes; SHA-256
  `4c41325927b8abdeb2b7e73d7bc686531635d09d37ba9518d77de4945cf87a04`.
  Tests, JSON files, helpers/manifests/checksums, secrets and data excluded.
- Source: reconciled company candidate plus targeted local context-assembly delta.
  Verified reference HEAD `3281914fbbf67b26addc9bc09e274ca26d2b91e1`;
  exact candidate changes uncommitted, no identifying candidate commit/tag.
  Prepared; sending/live source comparison/rebuild/deployment/token fit/quality
  unverified. Older pending archives retained; no confirmed-sent ZIP displaced.
  Unzip locally, compare/merge and copy individual files into remote Coder, then
  rebuild the shared backend image and recreate backend, memory-worker and
  evidence-worker separately. Next evidence R43; handbook remains next R12.

## Evidence R41 - clean retrieval reports and reviewed reference metrics - November 17, 2026

- Additive/non-cumulative on R39 and R40 or verified equivalents, retaining their
  R25-R28/R32 evaluator/application prerequisites. Incorporates the R40 runner
  streaming behavior and replaces only the files listed below. Company adapters
  remain unchanged; coupled handbook pages update R11/R40, not a full handbook.
- Full and compact share the compact overall summary. Full cases show flat
  per-cutoff scores before minimal initial passages and deduplicated additional
  cited children. Schema identifier 24; no verbose parent/step payloads in output.
  Original search metrics and separate expansion scoring are preserved.
- Optional boolean relevanceJudgmentsComplete defaults false. Reviewed complete
  positive references plus explicit prefix labels enable Recall and binary NDCG;
  otherwise null with reasons. No AI-derived labels or generated-answer metrics.
- Exact seven destination files:
  - `backend/app/evaluation_test/evidence_rag/runner.py`
  - `backend/app/evaluation_test/evidence_rag/metrics.py`
  - `backend/app/evaluation_test/evidence_rag/presentation.py`
  - `backend/app/evaluation_test/evidence_rag/README.md`
  - `backend/app/evaluation_test/evidence_rag/context-evaluation.md`
  - `handover/shortcut-command.md`
  - `handover/quality/document-retrieval-evaluator.md`

- Verification: local **173 passed, 2 skipped**; company **179 passed, 2 skipped**.
  Evaluator and V4 regression suites include no-text-client/clean-stdout tests.
  18 links and 20 shell blocks validated; active company app/provider scan clean.
  Source/staging/ZIP bytes, inventory and CRC verified. Tests kept in snapshot,
  excluded from ZIP along with private data and JSON files.
- Artifact `company_evidence_rag_clean_report_r41_2026-11-17.zip`, 24341 bytes, SHA-256 `64952ed564466a15d9b5129b5996fee2acb56786a02ca0ef660b1dcf34f3ef8d`.
  Loose directory `company_evidence_rag_clean_report_r41_2026-11-17/`; eight members including local-only root README.
- Source: reconciled company snapshot; reference HEAD
  `6872b5a1242c92ed8cc843924d20f5a9babbf843`. Candidate changes uncommitted;
  no exact candidate commit/tag recorded. Prepared, not confirmed sent/deployed.
  Earlier pending packages retained unchanged. No live calls or deployment.
  Backend rebuild required after copy; no data/configuration/index changes.
  Next evidence revision R42; next handbook remains R12.


## Evidence R40 - stream evaluator JSON to the Coder workspace - November 17, 2026

<a id="company_evidence_rag_workspace_output_r40_2026-11-17"></a>

- User clarified that reports must appear directly in the Coder checkout, not
  be stored in Docker and copied out. The selected screenshot folder is
  `backend/app/data/evaluation-reports/`. Added REPORT=- for clean JSON stdout;
  shell redirection creates the host file in the same mkdir && exec command.
  Diagnostic prints go to stderr; streaming skips the container report writer.
  AI_JUDGE=1 is rejected before clients/retrieval to avoid sidecar/cache artifacts.
- Additive/non-cumulative on R39/equivalent evaluator and its R25-R28/R32 baseline.
  Only runner behavior changes; earlier helper/metrics/provider code remains.
  Included docs replace corresponding R11/equivalent pages, not the full bundle.
  Added private workspace output to local/company .gitignore. No Compose/volume,
  provider, schema, frontend or model setting change. Source requires shared
  backend rebuild/recreation; no refresh/reindex/migration.
- Exact seven destination paths:
  - `.gitignore`
  - `backend/app/evaluation_test/evidence_rag/runner.py`
  - `backend/app/evaluation_test/evidence_rag/README.md`
  - `backend/app/evaluation_test/evidence_rag/context-evaluation.md`
  - `handover/shortcut-command.md`
  - `handover/quality/document-retrieval-evaluator.md`
  - `handover/quality/testing-and-search-evaluation.md`

- Verification: local 155 passed/2 skipped; company 161 passed/2 skipped; private/
  live skips. Tests verify clean JSON with noisy clients, full/summary behavior,
  error exits, no container writer and no judge artifacts. Source/ZIP CRC,
  inventory, normalized byte equality, provider exclusions, 40 links and 24 shell
  blocks checked. Tests stay in snapshot; no tests/private cases/reports/JSON shipped.
- Artifact `company_evidence_rag_workspace_output_r40_2026-11-17.zip`, 24854 bytes, SHA-256
  `b58d5a3d5d32a910653990fa310e43440dbca5d2408356bad2f017be76b9c2b6`. Eight members: seven destinations plus root handoff README.
  Reconciled company candidate; exact changes uncommitted, no identifying commit/
  tag recorded (reference HEAD remains 6872b5a1242c92ed8cc843924d20f5a9babbf843).
- Prepared only; sending/live installation/acceptance unverified. No live commands
  or model/database calls. Earlier pending archives retained. Next evidence R41;
  handbook remains next R12 (these coupled guide changes ship with R40).

## Handover R11 - concise current-system docs and report location - November 17, 2026

<a id="company_handover_current_docs_r11_2026-11-17"></a>

- User requested full versus summarised print commands, report paths under
  `/app/data/evaluation-reports/`, shorter operating instructions/variable tables,
  and removal of feature-release/change narratives from handed-over documentation.
  Updated local/company maintained guides; actual API/model/index/image identifiers
  and frozen context/archive/ledger records are retained. Stale company-only
  handover entry points route to their current chapters. Ranking uses a neutral
  page name, with the former path retained as a link page (no deletion required).
- Markdown-only additive/non-cumulative overlay on R10/R9/equivalent handbook.
  R9 incorporates R1-R8; commands use separate R39/equivalent evaluator and its
  R25-R28/R32 baseline. No runtime files, mounts or provider settings changed.
  The requested path is writable under the inspected image's owned /app/data,
  but is outside the upload volume: documents explain exporting before recreation.
- Exact 28 destination paths:
  - `backend/app/evaluation_test/evidence_rag/README.md`
  - `backend/app/evaluation_test/evidence_rag/context-evaluation.md`
  - `docs/ai-agent-architecture.md`
  - `docs/ai/claim-grounding.md`
  - `docs/ai/conversational-retrieval.md`
  - `docs/ai/retrieval-evaluation.md`
  - `docs/app/document-review.md`
  - `docs/app/opensearch-trial.md`
  - `docs/app/parent-child-chunks.md`
  - `docs/app/rag-v4-retrieval.md`
  - `docs/app/retrieval-ranking.md`
  - `docs/future-rag-improvements.md`
  - `docs/index.md`
  - `docs/rag/plan-b/implementation-sequence.md`
  - `handover/ai/investigation-workflow.md`
  - `handover/architecture/product-and-status.md`
  - `handover/code-changes.md`
  - `handover/company/source-and-revisions.md`
  - `handover/data/rag-and-opensearch.md`
  - `handover/development/backend.md`
  - `handover/quality/document-retrieval-evaluator.md`
  - `handover/quality/testing-and-search-evaluation.md`
  - `handover/quality/verification-and-evaluation.md`
  - `handover/reference/glossary-and-source-map.md`
  - `handover/setup-instructions/04-temporary-docling.md`
  - `handover/setup-instructions/06-testing-and-first-use.md`
  - `handover/setup-instructions/09-setup-history.md`
  - `handover/shortcut-command.md`

- Verification: 55 changed local/company pages, 521 relative links, 65 shell
  syntax blocks and real full/summary formatter behavior using offline doubles.
  Exact inventory, normalized snapshot/staging/archive equality and ZIP CRC
  passed. No app tests/builds rerun for docs; no live commands/model/database calls.
- Artifact `company_handover_current_docs_r11_2026-11-17.zip`; 67188 bytes;
  SHA-256 `9eeed124ff27e494a30cfb9540a44b3e1fd924dc5490c37171a0c1db062a5291`. 29 Markdown members including root local-only README.
  No tests, private cases/reports, JSON files, credentials, code or helpers shipped.
  Loose pending directory `company_handover_current_docs_r11_2026-11-17/`. Existing reference HEAD `6872b5a1242c92ed8cc843924d20f5a9babbf843`
  verified; exact documentation candidate uncommitted, no identifying commit/tag.
- Prepared; sending/live copy/acceptance unverified. No rebuild/data operation
  for docs. Earlier R9/R10/R39 packages retained. Next handbook **R12**;
  next evidence remains **R40**.

## Handover R10 - evaluator operations guide and shortcuts - November 17, 2026

<a id="company_handover_evaluator_docs_r10_2026-11-17"></a>

- User requested a dedicated handover evaluator guide, explained comprehensive/
  compact commands and a ZIP of changed/affected files only. Narrow additive,
  non-cumulative docs overlay on R9/equivalent handbook; R8 shortcuts retained
  and extended. R9 incorporates R7/R8 and prior R1-R6 Markdown scope. No unchanged
  earlier chapters are carried forward. Runtime commands require evidence R39
  or verified equivalent v23 source with its documented R25-R28/R32 baseline;
  R39 code is separate, not installed by copying these Markdown files.
- Exact five destination paths:
  - `handover/README.md`
  - `handover/shortcut-command.md`
  - `handover/quality/document-retrieval-evaluator.md`
  - `handover/quality/testing-and-search-evaluation.md`
  - `handover/reference/glossary-and-source-map.md`

- New owning guide covers cases, detailed/compact output versus context policy,
  flow, fields, metrics, private report handling, errors and acceptance limits.
  Shortcuts add explanations, both report modes, baseline and report reading.
  Affected navigation/glossary/testing chapters point to the dedicated guide.
  Local/company docs are synchronized, preserving company-specific existing links.
- [ZIP](company_handover_evaluator_docs_r10_2026-11-17.zip),
  [individual files](company_handover_evaluator_docs_r10_2026-11-17/),
  [copy instructions](company_handover_evaluator_docs_r10_2026-11-17/README.md).
  Six Markdown members (five destinations plus root transport README);
  23891 bytes; SHA-256 `c7f87bd8bcf3f069acd62358bd5c832564d1ff658e46faf43304741147b12a00`.
- Verification: 186 local/company relative file/heading links, 38 bash syntax
  blocks, parsed illustrative JSON, exact inventory/CRC and normalized
  snapshot/staging/archive agreement. No code, tests, JSON, private cases/reports,
  settings/templates or helper tooling included. App tests/builds not rerun for
  docs; no live commands or model/database calls were made.
- Source provenance: current reconciled company snapshot plus this documentation
  update. Existing repository HEAD `6872b5a1242c92ed8cc843924d20f5a9babbf843` verified; exact docs candidate
  is uncommitted, no identifying commit/tag recorded. No new runtime revision.
- Status: prepared, sending/live copying/acceptance unverified. Copy individual
  files after local extraction and live comparison. No rebuild/restart/data
  operation for docs. Earlier pending/unknown R9 and R39 artifacts retained.
  Next handbook revision **R11**; next evidence revision remains **R40**.

## Evidence R39 - retrieval evaluator v23 context expansion - November 17, 2026

<a id="company_evidence_rag_context_evaluator_r39_2026-11-17"></a>

- Narrow additive, non-cumulative evaluator overlay after evidence R38. Requires
  evaluator R25/R26/R27/R28 plus R32 and its evidence R5-R19, R22 (R20/R21),
  R23/R24, R29/R30/R31, AI-agent R1-R6 and Docling R9/R10 baseline or verified
  merged equivalents. Existing R33/R36/R37/R38 chat/prompt work is preserved,
  not required or bundled. Earlier app changes are not incorporated.
- Five Python destinations: runner.py, cases.py, expansion.py, report_context.py,
  retrieval.py, all under `backend/app/evaluation_test/evidence_rag/`. Two owning
  docs at that same directory: README.md and context-evaluation.md. The unchanged
  retrieval.py is carried forward only because the runner requires its company
  lightweight factory/filtered-backend adapter. All seven destination files
  match the company snapshot after LF normalization; root README is handoff-only.
- Report v23 defaults detailed; one search then three distinct anchors/window=1.
  Initial metrics stay separate from cited-child expansion scores; parent text
  is diagnostic. AI_JUDGE=0 invokes no generative workflow/judge. Embeddings and
  configured retrieval reranking remain permitted. Context errors retain initial
  scores, exclude partial expanded averages and return nonzero.
- Exact production paths:
  - `backend/app/evaluation_test/evidence_rag/runner.py`
  - `backend/app/evaluation_test/evidence_rag/cases.py`
  - `backend/app/evaluation_test/evidence_rag/expansion.py`
  - `backend/app/evaluation_test/evidence_rag/report_context.py`
  - `backend/app/evaluation_test/evidence_rag/retrieval.py`
  - `backend/app/evaluation_test/evidence_rag/README.md`
  - `backend/app/evaluation_test/evidence_rag/context-evaluation.md`

- Verification: company focused evaluator/V4 suites **157 passed, 2 skipped**;
  private/live skips. Syntax, normalized snapshot/staging/archive agreement,
  CRC and no tests/private cases/reports/JSON/provider-specific code verified.
  Existing tests remain in the company snapshot, excluded from this transfer.
- Artifact: `company_evidence_rag_context_evaluator_r39_2026-11-17.zip`; 24031 bytes;
  SHA-256 `aa91815ff17d9142acb56c6bde0ee8058aa54fa6f0c4bd5db50095a13fe3e6e5`. Loose pending staging: `company_evidence_rag_context_evaluator_r39_2026-11-17/`.
  Candidate source: reconciled `company-context/company_code/` November 17
  evaluator implementation. Reference repository HEAD verified as
  `6872b5a1242c92ed8cc843924d20f5a9babbf843`; candidate edits are uncommitted,
  so no commit/tag identifying this exact revision is recorded.
- Status: prepared, not confirmed sent or deployed. No live model/database call,
  source copy, image rebuild, migration, refresh, index or volume change performed.
  Retain prior sent/unknown and pending archives. Next evidence revision **R40**.

## Handover Markdown-only R9 - takeover rule across maintained docs - November 11, 2026

<a id="company_handover_md_r9_2026-11-11"></a>

- User requested checking all docs for the access-already-arranged takeover rule
  and a new ZIP. Audited maintained local/company handbook and docs; preserved
  historical/raw records and personal local-development prerequisites.
- Cumulative replacement for R7's 107 Markdown destinations plus R8 shortcut file:
  108 destination files, incorporating R1-R6 handbook/CSV-guide Markdown scope,
  R36 proposal/withdrawal pages and R5 configuration explanations. Earlier docs
  ZIPs not needed for these paths. Exact inventory in transport README.
- Prerequisites/setup router/checklist and folder guidance were already updated
  earlier this session. Rule now also covers handbook README/AGENTS, company
  environment/source guide, docs index/AGENTS and deployment guide. Company source
  guide correctly identifies its own backend/frontend as the company app.
  Access assumed; focus on shared repository, capacity, retained configuration/
  data and ordered setup; CA setup conditional. Generic snapshot build-file
  limitations retained. Local/company owning docs and context synchronized.
- [ZIP](company_handover_md_r9_2026-11-11.zip),
  [individual files](company_handover_md_r9_2026-11-11/),
  [copy instructions and exact paths](company_handover_md_r9_2026-11-11/README.md).
  109 Markdown members: 108 destinations plus transport README; 237700 bytes;
  SHA-256 `d5743b4719e53fbe4d404e6aedfa3674b31e44eb148619777b2e3b2144f52d2f`.
- CRC, exact scope/inventory, source/staging/member byte equality and all
  destination file/heading links passed; diff whitespace checked. No app tests/
  builds rerun for docs. No code, SQL, settings/templates, CSV, tests, interview,
  private material or unrelated source shipped. Existing HEAD 7455002 plus current
  documentation edits; no new commit/tag or live checkout access.
- No runtime prerequisite added: existing compatible V5 company baseline remains.
  R38/equivalent required for latest described answer UI/prompts (includes R37);
  R36 rollback if V6 installed and R5 non-Markdown examples remain separate.
- Prepared; sending/installation unconfirmed. Extract locally, compare/merge and
  copy individual files into remote Coder at their preserved paths. No rebuild,
  restart, migration, backfill or refresh for docs. Older artifacts retained;
  R9 supersedes R7/R8 for full Markdown delivery. Next handbook R10; evidence R39.


## Handover R8 - single-file operator shortcuts - November 11, 2026

<a id="company_handover_shortcuts_r8_2026-11-11"></a>

- User requested only a Markdown shortcut file for whole-workspace rebuild,
  RAG refresh and Docling restart, with local/company context updated. Additive
  supplement to R7, not a cumulative replacement; earlier R1-R7 files unchanged.
- Exact delivery/destination: [handover/shortcut-command.md](../../handover/shortcut-command.md).
  Local handbook and company snapshot copies match. No ZIP or transport README
  requested/created; send this file and preserve its handbook-relative path.
  1922 bytes; SHA-256 `d4c60ee410a2a12ec989617eadc150bc09c8ad1c25569544226ecbfb3424dc19`.
- Requires the configured company Compose baseline with backend, frontend,
  memory-worker, evidence-worker, postgres, neo4j and opensearch; host Docling
  R9/R10/R11/equivalent and R30/equivalent app.rag_refresh must already exist.
  These prerequisites are preserved by the R7 documented V5 company baseline;
  no runtime update or earlier docs delivery is installed by this file.
- Rebuild retains stores/volumes and recreates image consumers separately for
  Podman Compose 1.0.6. Refresh targets eligible active default-team documents
  (scope override documented); Docling uses stop/start/status/smoke.
- Verified command names/services against current company Compose, refresh CLI
  and runtime-manager source, local/snapshot byte equality, Markdown scope and
  handbook links. Application tests/builds not rerun for docs. No live commands
  executed. Existing HEAD 9166299 plus current documentation edits; no new commit.
- Local/company handbook indexes, environment/source reference, snapshot status
  and dated session synchronized. Prepared only; sending/live execution unknown.
  R7 ZIP remains unchanged as the full docs bundle. Next handbook R9; evidence R39.


## Handover Markdown-only R7 - refreshed November 11, 2026

<a id="company_handover_md_r7_2026-11-11"></a>

- User requested a docs ZIP audit/update before porting. Reviewed R6, the full
  recorded handbook family R1-R6, current company candidate and evidence R37/R38.
  R6 CRC passed; its 107 destination file links resolved against the snapshot.
  One packaged page was stale: docs/ai/conversational-retrieval.md lacked the
  later answer-layout/explanation contract. Local/company differences remain
  intentional company portability/provider adaptations.
- R7 is cumulative for the same 107 Markdown destinations as R6; incorporates
  R4/R1-R3 and CSV guide R1 Markdown scope, R36 proposal/withdrawal docs and R5
  configuration explanations. No prior docs ZIP is needed for these paths.
  Exact destination inventory is in the transport README and is identical to
  the R6 inventory below. No application revision created.
- Updated three owning pages in local and company documentation:
  docs/ai/conversational-retrieval.md, handover/ai/investigation-workflow.md and
  handover/setup-instructions/06-testing-and-first-use.md. They explain AI
  explanation for non-simple answers, concise lookups, outage/recovery placement
  and live acceptance examples. Four outdated heading links in the AI/legacy
  handover are repaired, also changing company handover/future-changes.md.
  V6 remains suggestion-only. No runtime change.
- [ZIP](company_handover_md_r7_2026-11-11.zip),
  [individual Markdown files](company_handover_md_r7_2026-11-11/),
  [instructions and exact paths](company_handover_md_r7_2026-11-11/README.md).
  108 members: 107 destination Markdown files plus local README; 235725 bytes;
  SHA-256 `b6c68ff00faa6f87c70b36d1703e7bdc32a00b4664001e288ae3a5551fb41911`.
- CRC, exact inventory, Markdown-only scope, source/staging/member equality and
  destination file/heading links checked. Existing company-specific content
  preserved; no code, SQL, settings/templates, CSV, tests, interview or private
  files shipped. Documentation-only work; application tests/builds not rerun.
  Source baseline: existing Git HEAD 9166299 plus this documented Markdown edit;
  no new commit/tag created. No live checkout or running service was accessed.
- Prepared; sending/installation unconfirmed. Unzip locally outside checkouts,
  compare/merge and copy individual files into remote Coder. No rebuild/data
  operation for docs. Evidence R38 or equivalent runtime is needed for the
  latest described prompt/UI behavior; it includes R37. R36 rollback, if needed,
  and R5 non-Markdown examples remain separate. R7 supersedes R6 for docs delivery;
  older artifacts retained. Next handbook R8; next evidence R39.


## Evidence R38 — AI explanation for non-simple answers — November 6, 2026

<a id="company_evidence_ai_explanation_r38_2026-11-06"></a>

- User requested explanation except simple lookup. Writer/verifier now request
  evidence-based rationale/context/implications/limitations for every non-simple
  investigation/explanatory answer; requested outage/next-step actions stay in
  answer. Simple lookups keep explanation empty. UI heading is AI explanation.
- Narrow additive V5 update incorporating R37's coupled prompts, not a cumulative
  app release. Requires V5/R33/R36 or equivalent merged R32/R31/R30/R29, R23/R24,
  R22 (R20/R21), evidence R5-R19, AI-agent R1-R6, chat-continuity R1/R3 and compatible
  Docling/evaluator R25-R28. Complete R36 first if V6 remains installed. R35 not
  required. Earlier incident prompt amendment and company semantic-context/JSON/
  provider adaptations retained. No V6/schema/validator/tool-loop/config changes.
- Production paths: backend/app/services/ai_agent/constants.py;
  backend/app/services/shared/constants.py;
  frontend/src/components/chat/ChatToolExplanation.tsx.
- Local/company prompt edits and V5 docs synchronized. Company adaptations remain
  intentionally different from local source; only UI component equality is asserted.
  No tests added/run per user instruction. AST/provider, local TypeScript and ZIP
  CRC/inventory/source-staging equality passed; live model compliance unverified.
- [ZIP](company_evidence_ai_explanation_r38_2026-11-06.zip), [individual files](company_evidence_ai_explanation_r38_2026-11-06/),
  [instructions](company_evidence_ai_explanation_r38_2026-11-06/README.md). 4 members, 15325 bytes;
  SHA-256 `de44ce8a24e27c947723d888bed60a1f41a0eb691e4c878c27f8cd4ca671303d`. Three production files + README; no tests,
  private settings, JSON, helpers or unrelated source shipped. No commit created;
  verified new baseline tag/commit not recorded.
- Prepared; sending/live installation unconfirmed. Extract locally, compare/merge
  loose files in Coder. Rebuild backend/API/both workers and frontend. No env/data/
  backfill/refresh/re-embedding operation. Next evidence R39; handbook R7 unchanged.


## Evidence R37 — question-specific writer/verifier layout — November 6, 2026

<a id="company_evidence_answer_layout_r37_2026-11-06"></a>

- User requested prompt alignment and a company ZIP, explicitly no new tests or
  universal format validator. Narrow, non-cumulative prompt-only update to the
  restored V5/R33/R36 baseline; V6 stays suggestion-only and removed.
- Ordinary lookup brevity no longer competes with outage-impact or recovery
  requests. Writer and verifier both keep requested actions in answer. Outage
  answers order impact, relevant cited history/resolution and final recovery
  paragraph; next-step requests lead with actions. Missing history is explicit.
- Exact production paths: backend/app/services/ai_agent/constants.py and
  backend/app/services/shared/constants.py. Earlier V5 historical-incident prompt
  amendment preserved. Company clients/JSON/session context, models, budgets,
  scopes, retrieval/tools and all private config remain unchanged.
- Requires the existing V5/R33 and R32/R31/R30/R29, R23/R24, R22 (R20/R21),
  evidence R5-R19, AI-agent R1-R6, chat-continuity R1/R3 and compatible Docling
  baseline/equivalents; retain evaluator R25-R28. If R34/V6 remains installed,
  first apply the separate R36 rollback. R35 installation is not required.
- Local/company prompt sources and owning V5 docs synchronized. No tests added
  or run per user instruction; no schema, validator, dependency or config change.
  Python AST parsing, provider scan, ZIP CRC/inventory and source/staging/member
  equality passed. Live model output/gateway/browser behavior remains unverified.
- [ZIP](company_evidence_answer_layout_r37_2026-11-06.zip), [individual files](company_evidence_answer_layout_r37_2026-11-06/),
  [instructions](company_evidence_answer_layout_r37_2026-11-06/README.md). 3 members: two production files
  plus local README; 14817 bytes; SHA-256 `399e4a3f7e0a0592de5d703e93a57c53a4cba4c2e4f7cdf68c4c192fb1b7e9ab`.
  No tests, JSON, settings, helpers, manifests or private material shipped.
- Prepared; sending/live installation unconfirmed. Extract locally, compare/merge
  individual files in Coder, rebuild backend image and recreate API/both workers.
  No frontend build, SQL/data/backfill/re-embedding operation. No commit created;
  new verified baseline commit/tag not recorded. Next evidence R38; handbook R7.


## Handover Markdown-only R6 — refreshed November 6, 2026

<a id="company_handover_md_r6_2026-11-06"></a>

- User asked whether the Markdown transfer also contained the latest withdrawal
  documents. Audit found R36 had all 14 current Markdown updates, while R4 had
  12 stale documents and lacked the new V6 suggestion page. Prepared this new
  Markdown-only revision instead of silently modifying recorded R4.
- Cumulative replacement for the existing Markdown handoff: current versions of
  all 104 R4 destination files, updated configuration explanations from R5, and
  the R36 Markdown additions. R4 represented the Markdown portion of handover
  R1/R2/R3 plus revised CSV guide R1. No earlier documentation ZIP is needed.
  Scope remains handbook/supporting docs/structure plus three related updates:
  backend/migrations/README.md, docs/ai/claim-grounding.md, handover/future-changes.md.
- V6 is explicitly suggestion-only, not implemented. All 14 R36 Markdown updates
  are included, as are the minimal-config explanations. Evidence R36 code/schema/
  source-removal steps and R5 non-Markdown examples remain separate. No runtime
  code, SQL, CSV, settings/templates, interview material, private files, tests or
  generated outputs are shipped. Existing application/infrastructure is retained.
- Artifact: [ZIP](company_handover_md_r6_2026-11-06.zip), [individual Markdown files](company_handover_md_r6_2026-11-06/),
  [instructions](company_handover_md_r6_2026-11-06/README.md).
  **108 members: 107 destination Markdown files plus local transport README.**
  233879 bytes; SHA-256 `633cb378eb0ba4d43882f65bbd1adbdf3ee64074627e9d022a3566a51c5e73f5`.
  CRC, exact inventory, Markdown-only scope, candidate/staging/member byte
  equality and inclusion of every R36 Markdown update passed. Packaging-only
  change; application tests/builds are unchanged and not rerun. No new Git commit
  or existing verified baseline tag is recorded for this package.
- Company candidate Markdown was already synchronized during R36/R5 work; this
  packages its current content. Snapshot README, context/source guide, transfer
  router, this ledger and dated session now identify R6 as latest Markdown handoff.
- Prepared; sending/installation unconfirmed. Extract locally outside checkouts,
  compare/merge, then copy individual files into remote Coder at listed paths.
  No rebuild, restart, migration, backfill, re-embedding or index rebuild for
  Markdown copying. This package alone does not roll back an installed V6 runtime;
  that remains the separate reviewed evidence R36 code/removal operation.
- R4/R5/R36 artifacts retained; no confirmed-sent archive displaced. R6 supersedes
  R4 as the current Markdown-only deliverable. Next handbook revision **R7**;
  next evidence revision remains **R37**. No evidence/application revision created.

Exact destination Markdown paths:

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


## Evidence R36 — V6 withdrawn, V5 restored — November 6, 2026

<a id="company_evidence_v5_restore_r36_2026-11-06"></a>

- Explicit user instruction: revert every V6 implementation change in local and
  company source, update all relevant docs and retain V6 only as a suggestion.
  Restored the V5 workflow and earlier verifier; removed claim enforcement,
  status/advisory labels, feedback controls/API/creation schema, response feedback
  identity additions and the standalone full-investigation evaluator.
- Scope audit: all R34 company runtime/schema payload files matched the original
  ZIP before removal. Restored 37 tracked files across both trees (including the
  local-only edge insertion); removed 42 V6-only source/test files. Current
  restored production files match pre-V6 HEAD. The seven company V5 files also
  match the independently prepared R35 V5 source after line-ending normalization.
  Later V5 incident/recovery prompt amendment, provider-neutral clients/JSON,
  semantic context, V4 ranking, v22 evaluator and minimal env templates retained.
- Narrow rollback overlay for R34 paths, not a full application. Requires the
  existing V5/R33 plus R32/R31/R30/R29, R23/R24, R22 (R20/R21), evidence R5–R19,
  AI-agent R1–R6, chat-continuity R1/R3 and compatible Docling R9/R10/R11 merged
  baseline. R35's combined delivery remains cancelled and is not an installation
  prerequisite. No earlier package is silently bundled; unchanged constants.py
  is deliberately retained, including its later V5 amendment.
- Candidate production/tests and all affected current docs synchronized. V6 is
  explicitly suggestion-only in the roadmap, dedicated proposal, AI/evaluation
  routers, V5 chapter, handbook and provenance guides. Old Docling trial numbering
  is clarified without removing conversion support. Current source READMEs agree.
  Historical dated evidence is retained, with this later withdrawal recorded.
- Validation: **545 local backend tests passed, 2 skipped; 639 company backend
  passed, 9 skipped. Both frontends passed 25 tests, TypeScript and production
  builds.** Offline shared-search/router/ingestion fixture isolation retained;
  V6-only opt-out fixtures removed. No live models, database, containers, private
  env files, volumes, credentials, indexes or uploaded sources changed.
- [ZIP](company_evidence_v5_restore_r36_2026-11-06.zip), [individual files](company_evidence_v5_restore_r36_2026-11-06/),
  [instructions](company_evidence_v5_restore_r36_2026-11-06/README.md).
  **33 members: 18 restored production/schema files, 14 docs and local README.**
  86874 bytes; SHA-256 `d5c5e92c6c40534f55210e137714130bb71c3eebc499030b4d1ab31de9efa342`.
  CRC, exact inventory, Python ASTs, provider scan and snapshot/staging/member
  equality passed. No tests, private env, JSON members, helpers, manifests or
  checksum sidecars shipped. Exact 15 production deletions and six conditional
  test deletions are in README; source replacement alone is insufficient.
- Remote handoff: extract locally outside checkouts, compare/merge individual
  paths in Coder, remove only identified V6 files, rebuild backend/recreate all
  shared consumers individually and rebuild/recreate frontend. Leave any applied
  feedback table/records unused; no destructive SQL rollback, source refresh,
  re-embedding or search backfill. Obsolete RAG_GROUNDING_MODE may be removed;
  restored Settings ignores an old leftover value. Other private values stay.
- **R34 cancelled/retired November 6 at the user's request.** Original ZIP hash
  `4963e38b9c015b12e05736dac663089c6e04c87fd1d69865abba5df5418d750f` and its exact scope/history remain recorded below;
  its temporary ZIP and loose directory were deleted after R36 verification.
  R4/R5 and cancelled R3/R35 artifacts were preserved; R5 templates remain valid
  while R36 supersedes the affected explanatory docs. No confirmed-sent archive
  is displaced. Preparation does not establish that V6 was ever deployed.
- Status: prepared; sending and live rollback/model/browser acceptance unverified.
  No existing verified commit/tag for this rollback is recorded; no commit was
  created. Next evidence revision **R37**; handbook numbering remains next R6.

Exact replacement destination paths:

- `backend/app/api/graph_ai_routes.py`
- `backend/app/core/config.py`
- `backend/app/repositories/postgres_session_repository.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
- `backend/app/services/ai_agent/run_context.py`
- `backend/app/services/ai_agent/workflow_state.py`
- `backend/app/services/graph/graph_chat_support.py`
- `backend/app/services/graph_chat/chat_service/direct_tools.py`
- `backend/app/services/graph_chat/chat_service/service.py`
- `backend/app/services/graph_chat/chat_service/verification.py`
- `backend/app/services/memory/coordinator.py`
- `backend/app/services/memory/short_term/session_memory.py`
- `backend/migrations/README.md`
- `backend/migrations/company_backend_memory_schema_2560.sql`
- `docs/ai-agent-architecture.md`
- `docs/ai/claim-grounding.md`
- `docs/ai/conversational-retrieval.md`
- `docs/ai/retrieval-evaluation.md`
- `docs/app/docling-trial.md`
- `docs/architecture/document-conversion.md`
- `docs/future-rag-improvements.md`
- `docs/index.md`
- `docs/rag/plan-b/implementation-sequence.md`
- `frontend/src/api/aiApi.ts`
- `frontend/src/components/chat/ChatPanel.tsx`
- `frontend/src/graph/types.ts`
- `frontend/src/styles/chat.css`
- `handover/code-changes.md`
- `handover/environment-examples/README.md`
- `handover/future-changes.md`
- `handover/quality/testing-and-search-evaluation.md`


## Handover environment examples R5 — prepared November 6, 2026

<a id="company_handover_env_examples_r5_2026-11-06"></a>

- New explicit user request: simplify backend and every other maintained env
  example to needed inputs/intentional overrides. This is a template/documentation
  update after Markdown-only R4, not a revival of the cancelled R3/V5-R35 code
  delivery. R4 remains valid for its other Markdown content.
- Narrow replacement of the template subset introduced by handover R1/R2 and
  carried by R3. Reviewed that family and the current R4 scope. Keep the installed
  handbook/application; earlier ZIPs need not be copied to use these templates.
  Requires compatible company Compose env injection (R22/R24) and Docling
  R9/R10/R11 manager layout, or verified equivalent merged behavior. This package
  installs none of those prerequisites and includes no application code.
- Audited 17 maintained examples: local backend, six company setup/standalone
  examples, and five examples in each maintained and company-snapshot handbook.
  Updated both configuration chapters and READMEs. The local Google-backed
  template stays separate; its embedding model is an explicit supported-provider
  placeholder rather than a company Qwen route sent to the local Google client.
- Company backend reduced to 16 keys: gateway/DSN inputs, reported model routes,
  vector contract and selected non-default limits. Preserves both 16384-token
  budgets, timeout 120, source cap 120000, candidate pool 40 and OpenSearch.
  Removes duplicated Compose/Docling/default fields. SQL retains only password;
  frontend retains one API base; Docling's seven generated fields remain a
  reference-only example. The root SQL example is labelled for its separate
  standalone development Compose consumer, not deleted as apparently unused.
- Verification: all 17 dotenv files parse, with unique/nonblank fields and matching
  company/handbook copies. Both Settings classes accept every backend key;
  reported routes/limits and omitted chunk/index/grounding defaults checked.
  Source checks confirm all three company consumers' Compose injection, SQL
  user/database values, frontend derived URLs and exact generated Docling key set.
  No private env/certificate read, live service access, code/default change or
  model call. Runtime tests/builds are unnecessary for example/prose-only changes.
- [ZIP](company_handover_env_examples_r5_2026-11-06.zip),
  [loose files](company_handover_env_examples_r5_2026-11-06/), [instructions](company_handover_env_examples_r5_2026-11-06/README.md).
  14 members: 13 destination example/documentation files plus local README.
  13736 bytes; SHA-256 `9a68c85d1ecccb665ac3ac5eb4175f6d575603cbb291de9907f9124f2e8ca3e9`.
  CRC, exact inventory and candidate/staging/archive byte equality passed. No
  actual .env, keys, certificates, generated runtime files, application code,
  SQL migrations, tests, JSON members or helper/checksum/manifest artifacts ship.
- Status: prepared; sending/installation unconfirmed. Extract locally outside
  checkouts, then compare/merge and copy individual .example/.md files to Coder.
  Keep working private files. No rebuild, restart, migration, backfill, refresh,
  re-embedding or index rebuild. Changing real env overrides later is separate.
  Existing recorded R34/R3/R4 archives remain historical and unchanged.
- Company candidate and owning environment/reference/session guides synchronized.
  No new Git commit/tag recorded. Next handbook revision R6; next evidence R36
  is unchanged because this creates no application/evidence-code revision.

Exact destination paths:

- `.env.example`
- `backend/.env.example`
- `frontend/.env.example`
- `handover/environment-examples/.env.example`
- `handover/environment-examples/README.md`
- `handover/environment-examples/backend/.env.example`
- `handover/environment-examples/frontend/.env.example`
- `handover/environment-examples/infra/sql/postgres.env.example`
- `handover/environment-examples/scripts/company/docling_runtime/runtime.env.example`
- `handover/setup-instructions/02-configuration.md`
- `infra/sql/postgres.env.example`
- `postgres.env.example`
- `scripts/company/docling_runtime/runtime.env.example`


## Handover Markdown-only R4 - prepared November 6, 2026

<a id="company_handover_md_r4_2026-11-06"></a>

- User corrected scope: V5 code is already moved over; include only .md files.
  This cancels the combined R3/V5-R35 delivery as the requested handoff. It does
  not establish sending or deployment of R35, nor that its prompt amendment was
  included in the previously copied V5. User-reported V5 transfer confirmed on
  November 6; exact artifact/send date and live deployment remain unverified.
- Cumulative for Markdown documentation only over handover R1/R2/R3; incorporates
  the updated CSV guide previously in CSV guide R1. Earlier documentation ZIPs
  are not required. The revised CSV sample and environment templates are omitted
  because the user now requested .md only. Interview and RAG V6 exclusions remain.
- 104 destination Markdown files match the synchronized company snapshot,
  plus a local transport README. No application code, SQL, CSV, settings,
  certificates, tests or generated files ship. No code revision created.
- Artifact: [company_handover_md_r4_2026-11-06.zip](company_handover_md_r4_2026-11-06.zip); [loose files](company_handover_md_r4_2026-11-06/);
  [instructions](company_handover_md_r4_2026-11-06/README.md). 105 members; 223492 bytes.
  SHA-256 `69041ffffee7571cf26ac734ef992a62e012391463b08ce6dc798986e70d01aa`. CRC, exact inventory, Markdown-only scope and source/member
  byte equality passed. Prior code tests are not needed for this packaging-only
  correction. No runtime or company candidate code modified.
- Prepared; sending/installation unconfirmed. Unzip locally, then compare/merge
  and copy individual Markdown files into remote Coder. No rebuild, restart,
  migration, refresh, re-embedding or index rebuild. R3/R35 artifacts retained
  only as cancelled/superseded preparation history; do not use them for this request.
- Next handbook revision R5; evidence numbering remains at next R36.

Exact destination paths (transport README stays locally):

- `docs/AGENTS.md`
- `docs/ai-agent-architecture.md`
- `docs/ai/AGENTS.md`
- `docs/ai/agent-roadmap.md`
- `docs/ai/bounded-evidence-gathering.md`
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


## Handover R3 + evidence R35 (V5-only) - prepared November 6, 2026

**Cancelled as the requested delivery on November 6:** V5 was already copied.
Use Markdown-only R4 instead. Historical preparation details below are retained;
R35 sending/deployment is not established.

<a id="company_handover_r3_v5_r35_2026-11-06"></a>

- User requested the complete handbook, company snapshot synchronization and an
  audit of additional unported changes, excluding interview material and RAG V6.
  User explicitly selected inclusion of V5 application code during this task.
- Handbook R3: cumulative documentation replacement of handover R1/R2; includes
  the revised CSV guide/sample from CSV guide R1. It carries forward neither R2
  operator scripts nor migrations. No earlier documentation ZIP is needed.
- Evidence R35: next evidence revision after R34, but **V5-only**. Incorporates
  R33's seven files plus the later historical-incident/outage-advice prompt
  amendment. Requires R32/V4 and evidence R5-R19, R22 (R20/R21), R23/R24,
  R29/R30/R31, AI-agent R1-R6, Docling R9/R10 and chat-continuity R1/R3,
  or verified equivalent behavior; retain evaluator R25-R28. R33 need not be
  installed separately. R34 is neither required nor included. Do not overwrite
  a newer live V6 implementation with this V5-only overlay.
- Snapshot: 110 documentation/sample files synchronized; 13 new, 60 changed after
  LF normalization. Full handover, supporting docs and structure.md; portable
  source links, six-column System A-E CSV. V6 handbook sections and interview
  navigation are excluded from the company delivery; local originals preserved.
  The main runtime snapshot retains its V6 candidate. Six R35 source files use
  exact retained R33 source, verified LF-normalized identical to Git commit
  `cbaa2f49a99590ce7be1269c1a7cb76bb319514d`; constants.py matches the amended
  current snapshot. This deliberate baseline exception avoids exporting V6;
  the six V6-modified current files are not claimed byte-identical to R35.
- Verification: **118 tests passed** in an isolated pre-V6 company checkout with
  all seven R35 files overlaid (V5 retrieval, agent pipeline, graph chat, CSV).
  Actual company importer sample checked offline: four rows, five systems,
  three relationships. All destination Markdown path links resolve. Seven
  Python files parse; forbidden-provider and V6-import scans clean. All 110
  documentation/sample files match the snapshot; ZIP inventory, CRC and exact
  member/staging bytes pass. No JSON, tests, secrets or generated outputs ship.
- Audit preserved company-specific reachability, provider/TLS, Docling,
  multi-source promotion, evaluator isolation and semantic session routing.
  Company evidence fresh-install SQL differs from local; dated preparation and
  parent migrations supply those upgrades. No SQL shipped. V6 local workflow
  edges differ from snapshot and are absent from the recorded R34 inventory;
  separate V6 review is pending and excluded. No other independent runtime gap
  was established. Live checkout unavailable; remote missing files unconfirmed.
- Artifact: [company_handover_r3_v5_r35_2026-11-06.zip](company_handover_r3_v5_r35_2026-11-06.zip); [loose files](company_handover_r3_v5_r35_2026-11-06/);
  [instructions](company_handover_r3_v5_r35_2026-11-06/README.md). **118 members: 110 docs/sample files,
  seven production Python files and one local transport README**.
  258110 bytes; SHA-256 `591c53389455f06ded9246e3e0171e959f517d8310a311b1d9d19b807e927945`.
- Status: **prepared; sending unconfirmed; deployment unverified**. Unzip locally
  outside checkouts; compare/merge individual files into remote Coder. Docs need
  no rebuild; V5 requires shared backend build and API/both-worker recreation.
  No frontend rebuild, migrations, re-embedding or index rebuild. Existing
  artifacts retained. Next evidence revision R36; next handover revision R4.

Exact included destination paths (transport README stays locally):

- `backend/app/services/ai_agent/constants.py`
- `backend/app/services/ai_agent/conversation_retrieval.py`
- `backend/app/services/ai_agent/evidence_sufficiency.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
- `backend/app/services/ai_agent/workflow_state.py`
- `backend/app/services/graph/graph_chat_support.py`
- `docs/AGENTS.md`
- `docs/ai-agent-architecture.md`
- `docs/ai/AGENTS.md`
- `docs/ai/agent-roadmap.md`
- `docs/ai/bounded-evidence-gathering.md`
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
- `handover/csv-import/sample-dependencies.csv`
- `handover/data/AGENTS.md`
- `handover/data/document-processing-and-search.md`
- `handover/data/neo4j.md`
- `handover/data/postgres.md`
- `handover/development/AGENTS.md`
- `handover/development/backend.md`
- `handover/development/frontend.md`
- `handover/environment-examples/.env.example`
- `handover/environment-examples/README.md`
- `handover/environment-examples/backend/.env.example`
- `handover/environment-examples/frontend/.env.example`
- `handover/environment-examples/infra/sql/postgres.env.example`
- `handover/environment-examples/scripts/company/docling_runtime/runtime.env.example`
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


## CSV import handover documentation R2 - prepared November 17, 2026

- Artifact: [csv-import-guide-r2-2026-11-17.zip](csv-import-guide-r2-2026-11-17.zip).
  Loose directory: [csv-import-guide-r2-2026-11-17/](csv-import-guide-r2-2026-11-17/).
- Cumulative replacement of CSV guide R1's complete two-file scope; no earlier
  transfer required. Independent of handbook R11 and evaluator R40. Existing
  six-column CSV importer or equivalent behavior is required; compare live code.
- Exact members: `handover/csv-import/README.md` and
  `handover/csv-import/sample-dependencies.csv`. No runtime code, tests, JSON,
  configuration, secrets, helper scripts or separate transport README included.
- Sample adds an ignored explanation column, two empty rows, a warning separator
  and 13 deliberately invalid examples with corrections. Remove the separator
  and all bad examples before applying; blank rows do not end the import.
- Source: reconciled `company-context/company_code/handover/csv-import/`, synced
  from the maintained handover while preserving the company guide introduction.
  Reference HEAD `6872b5a1242c92ed8cc843924d20f5a9babbf843`; candidate changes
  are uncommitted. Snapshot README and source-provenance guide updated.
- Verification: company importer exercised with in-memory doubles; first four
  rows create five systems/three edges; all 13 bad rows report issues and the
  full file writes nothing. Seven-column structure and two empty rows checked.
  ZIP CRC, exact two-member inventory, no JSON, snapshot/staging/ZIP byte equality
  passed. No live service/model/database calls or deployment checks.
- Artifact size: 8052 bytes. SHA-256:
  `25c70c21ed554b1f8abb4731b65d132ff996acdd3878be2a97c0a76d034c4869`.
- Prepared; sending and live copying unverified. R1 delivery remains unknown;
  its retained ZIP is unchanged. Extract R2 locally outside a checkout, compare
  existing destination files, then copy/paste the two individual files into remote
  NGINe Coder at the preserved paths. Merge conflicting live edits. No rebuild.

## CSV import handover documentation R1 - prepared November 5, 2026

- Artifact: [csv-import-guide-r1-2026-11-05.zip](csv-import-guide-r1-2026-11-05.zip).
- Scope: standalone documentation/sample delivery, with no application code,
  migrations, deployment commands or earlier revision prerequisites.
- Exact members: `handover/csv-import/README.md` and
  `handover/csv-import/sample-dependencies.csv`. The handover index is not bundled.
- Source: current local handover files; no baseline commit recorded. The guide
  explicitly describes local CSV behavior, subject to live company comparison.
  No company source snapshot changes are needed for this documentation package.
- Verification: ZIP CRC and both members' byte equality with source passed.
  The sample was previously validated with an in-memory importer stub: four
  rows, five systems and three edges; no database writes.
- SHA-256: `287bce4d73cbd869534afc2ba9df6fbde3096c0a76b1cc34b8d70ad264b5435e`.
- Status: prepared; sending and remote installation are unconfirmed. Extract
  locally outside a checkout, then copy/paste the two files into Coder at their
  preserved relative paths, comparing any existing files first. No app rebuild.

## Storage and status policy

`../company_code/` holds the latest reconciled company source. This file records
revision families, prerequisites, changed-file scope and verification. `transfers/`
is temporary delivery space, not a source archive. No baseline Git commit was
created or recorded during this migration; earlier exact source revisions are
not reproducible from the latest snapshot alone. Future entries should record
an existing verified Git commit/tag when available; never invent one or commit
unrelated work automatically.

Old transport copies were retired on November 3 after checking the reconciled
snapshot. Historical source may be superseded rather than byte-identical to the
latest candidate. Original package READMEs, inventories and hashes are retained
as [metadata](../archive/maintenance/transfer-retirement-2026-11-03.json).
Unique diagnostic kits/tools are in [archive/diagnostics/](../archive/diagnostics/README.md).

Track **prepared**, **sent** and **confirmed deployed** independently. Existing
records below retain their original reported runtime evidence; delivery and
exact deployment of these packages remain unknown unless explicitly recorded.
Removing a package does not mean it was sent or deployed.

## Delivery tracking and retained copies

Policy updated November 3: continue R numbering within each existing family.
Retain one verified ZIP of the latest **confirmed-sent** revision per family;
keep newer pending packages separately until sent, cancelled or explicitly
superseded. Retire older sent ZIPs and duplicate staging only after the newer
sent copy is verified and metadata recorded. Historical revision records remain.
An additive ZIP is not a full deployed-source backup.

The table below is the delivery view of this same ledger. Unknown means delivery
was not established; it does not mean definitely unsent. Confirmed-sent dates and
deployment evidence must be recorded independently. Existing source changes and
handbook edits have not been sent merely because they exist in this workspace.

| Family | Latest recorded candidate | Latest confirmed sent / date | Delivery status | Retained latest-sent ZIP |
| --- | --- | --- | --- | --- |
| Evidence/document retrieval | R44 reviewed learning on R43/R42; R41 evaluator retained | V5 user-reported moved over November 6; exact artifact/date unknown | R44/R43/R42 prepared; earlier pending deliveries retained; V6 withdrawn | `company_evidence_reviewed_memory_r44_2026-11-19.zip` plus pending R43/R42; earlier pending R41/R40/R38 retained |
| Evaluator | R41 clean report | Unknown | R41 prepared; historical delivery unverified | `company_evidence_rag_clean_report_r41_2026-11-17.zip` (pending); R40 retained; prior R39 retained |
| Chat continuity | R3 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| AI-agent orchestration | R6 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Docling integration | R11 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Graph workspace | R4 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Dependency reachability | R1 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| CSV preview pagination | R1 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| CSV import guide/sample | R2 | Unknown | R2 prepared; R1 delivery unknown | `csv-import-guide-r2-2026-11-17.zip`; R1 ZIP retained |
| Session JSON | R1 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Persistent volumes/Neo4j auth | R2 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Handover/environment examples | R12 document-versioning plan + R11/R10/R9 handbook + R5 examples | Unknown | R12 prepared November 27; sending/live copying unverified; earlier pending baselines retained | `company_handover_document_versioning_r12_2026-11-27.zip` and earlier pending ZIPs; confirmed-sent artifact not established |
| Standalone Docling smoke | R2 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Workflow / OpenCode export | Accepted final skill-only export; R1/R2 history retained | Final `workflow-opencode.zip`; user report November 3, exact send date unknown | User-reported sent; installation unverified | `workflow-opencode.zip` |

User update on November 3 identifies workflow OpenCode and evidence retrieval
V4 as the important latest deliveries. The workflow export is recorded as
user-reported sent. V4 maps to evidence **R32**; the user said "I think", so
R32 sending remains tentative rather than conclusively confirmed. Neither
report establishes successful installation, rebuild or feature acceptance.

The retained `workflow-opencode.zip` passed ZIP CRC verification. SHA-256:
`e15220e51c7bc0b4fccaa6ceef242c869404bb0e80292f4dd841c5147cfdcacd`.
The existing `company-code-context-skill-only.zip` is superseded/wrong-scope,
not the accepted workflow delivery; no new sending is inferred for it.
R32's original ZIP was already retired. Its implementation is retained in the
company snapshot; no replacement historical ZIP was fabricated.

Evidence **R36** restores V5 after the withdrawn R34 candidate. The next evidence-family
code revision is **R37**. "V4", "V5" and "V6" are feature labels, not R numbers. The workflow family already recorded
R1/R2 scope corrections; its next new numbered revision is **R3**, referencing
the accepted final skill-only export as its baseline. This status update
creates no new revision or package.

## Evidence R34: V6 grounding and feedback — November 5, 2026

<a id="company_evidence_v6_grounding_r34_2026-11-05"></a>

**Withdrawn November 6.** The user requested removal of the V6 implementation;
R36 restores V5. V6 is a suggestion only. The original test/scope record below
is historical. R34 ZIP/loose files were retired after rollback verification;
do not use this entry as an installation instruction.


- Narrow additive, non-cumulative overlay over R33. Requires R33 and its recorded
  R32/R31/R30/R29, R23/R24, R22 (R20/R21), evidence R5–R19, AI-agent R1–R6,
  Docling R9/R10 and chat-continuity R1/R3 baseline, or verified equivalent
  merged behavior. Preserve evaluator R25–R28. These are prerequisites, not
  bundled installations; historical selection is reviewed in the frozen ledger.
- Adds strict-by-default typed claim verification, request-local original-result
  evidence references, safe partial/fallback answers, inline citations, response-ID
  feedback, an additive Postgres table and a separate opt-in full-workflow evaluator.
  RAG_GROUNDING_MODE supports strict/advisory/off. Ranking, ingestion, embeddings
  and retrieval evaluator v22 are unchanged. No automatic memory promotion.
- Incorporates the later R33 historical-incident prompt amendment that was missing
  from the original R33 ZIP. Preserves company provider-neutral clients/settings,
  robust JSON parsing/diagnostics, model assignments and semantic session context.
- Snapshot source, tests, configuration example, migrations and focused documentation
  synchronized. Existing unrelated edits preserved. No new Git commit/tag recorded.
- Verification: local backend **584 passed, 3 skipped**; company backend **678
  passed, 10 skipped**. Both frontends: **30 tests passed**, TypeScript checks and
  production builds passed. Includes 39 focused V6 tests and an additional opt-in
  Postgres integration test skipped without CHAT_FEEDBACK_TEST_DSN. Earlier unit
  suites explicitly cover grounding-off rollback; V6 suites exercise strict mode.
  Existing live-search fixture leaks were isolated using company test patterns.
- SQL integration, live migration execution, deployed model semantic quality,
  gateway/browser acceptance and runtime latency remain unverified. No live
  checkout, container, private configuration, database or volume changed.
- Package: `company_evidence_v6_grounding_r34_2026-11-05.zip` (retired),
  `company_evidence_v6_grounding_r34_2026-11-05/` (retired), former README (retired with staging; original scope recorded here).
  78711 bytes; SHA-256 `4963e38b9c015b12e05736dac663089c6e04c87fd1d69865abba5df5418d750f`.
  **36 members: 35 production/configuration/migration files plus README.** CRC,
  exact inventory, Python AST parsing, provider scan and source/staging/archive
  byte equality passed. No test files, JSON members, private settings, helper
  scripts, manifests, copy lists or checksum sidecars shipped.
- Deploy using loose individual files after local extraction outside checkouts
  and live comparison/merge. Apply only the additive feedback migration to an
  existing session database; the included full schema is for fresh installs.
  Build backend/recreate API and both workers, then build/recreate frontend.
  No re-ingestion, re-embedding or index backfill. Roll back grounding via `off`;
  the additive table can remain. See package README for exact Coder commands.
- Status: **prepared locally; sending not confirmed; deployment unverified**.
  The next evidence-family revision is **R35**.

Exact included destination paths:

- `backend/.env.example`
- `backend/app/api/graph_ai_routes.py`
- `backend/app/core/config.py`
- `backend/app/evaluation_test/investigation/__init__.py`
- `backend/app/evaluation_test/investigation/runner.py`
- `backend/app/evaluation_test/investigation/scoring.py`
- `backend/app/repositories/chat_feedback_repository.py`
- `backend/app/repositories/postgres_session_repository.py`
- `backend/app/services/ai_agent/constants.py`
- `backend/app/services/ai_agent/grounding/__init__.py`
- `backend/app/services/ai_agent/grounding/contracts.py`
- `backend/app/services/ai_agent/grounding/fallback.py`
- `backend/app/services/ai_agent/grounding/registry.py`
- `backend/app/services/ai_agent/grounding/rendering.py`
- `backend/app/services/ai_agent/grounding/service.py`
- `backend/app/services/ai_agent/grounding/workflow.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
- `backend/app/services/ai_agent/run_context.py`
- `backend/app/services/ai_agent/workflow_state.py`
- `backend/app/services/graph/graph_chat_support.py`
- `backend/app/services/graph_chat/chat_service/direct_tools.py`
- `backend/app/services/graph_chat/chat_service/service.py`
- `backend/app/services/graph_chat/chat_service/verification.py`
- `backend/app/services/graph_chat/feedback.py`
- `backend/app/services/memory/coordinator.py`
- `backend/app/services/memory/short_term/session_memory.py`
- `backend/migrations/20261105_chat_response_feedback.sql`
- `backend/migrations/company_backend_memory_schema_2560.sql`
- `frontend/src/api/aiApi.ts`
- `frontend/src/components/chat/ChatGrounding.tsx`
- `frontend/src/components/chat/ChatPanel.tsx`
- `frontend/src/graph/types.ts`
- `frontend/src/hooks/useResponseFeedback.ts`
- `frontend/src/styles/chat.css`

## Evidence R33: V5 conversational retrieval — November 4, 2026

<a id="company_evidence_v5_conversational_r33_2026-11-04"></a>

- Narrow additive, non-cumulative overlay over R32. Requires evidence R5–R19,
  R22 (incorporating R20/R21), R23/R24, R29/R30/R31/R32; AI-agent R1–R6;
  Docling R9/R10; and chat-continuity R1/R3, or verified equivalent merged
  behavior. R25–R28 evaluator is retained separately; superseded chat R2 is not
  required. These prerequisites are not bundled installations.
- Purpose: bounded follow-up retrieval context with original/derived query
  traceability; structured answered/missing parts and source failures;
  provenance validation and at most two guarded missing-evidence lookups.
  Preserves company JSON parsing, diagnostics, semantic session-context
  selection, model assignments, current graph authority and existing budgets.
- Exact production paths (all under `backend/app/services/`):
  `ai_agent/conversation_retrieval.py`, `ai_agent/evidence_sufficiency.py`,
  `ai_agent/constants.py`, `ai_agent/workflow_state.py`,
  `ai_agent/langgraph_workflow/nodes.py`,
  `ai_agent/langgraph_workflow/workflow.py`, `graph/graph_chat_support.py`.
  Five replacements retain their required earlier baseline behavior; two new
  modules supply V5. No unrelated earlier paths are carried forward.
- Reconciled into `company-context/company_code/` from its November 3 candidate
  by merging only the local V5 delta. Snapshot tests and focused docs are also
  synchronized; no provider client, configuration, schema or dependency change.
  Existing verified Git commit/tag for this R33 candidate: not recorded.
- Company verification: 156 offline tests passed across conversational retrieval,
  AI pipeline, shared knowledge, memory coordinator, graph chat, semantic context
  selection and V4 retrieval. Seven Python files parsed; company active-source
  provider scan clean. Tests remain in the snapshot, outside the ZIP. Earlier
  Windows-only graph-chat failures are not observed in this company-focused run.
- Artifact: [ZIP](company_evidence_v5_conversational_r33_2026-11-04.zip),
  [loose directory](company_evidence_v5_conversational_r33_2026-11-04/) and
  [README](company_evidence_v5_conversational_r33_2026-11-04/README.md).
  30,639 bytes; SHA-256
  `714d037f5371ef19579a5e8e9653521155c8ff2f8b7e2a5b73396905301fa486`.
  Eight members: seven production files plus README. CRC, exact inventory and
  snapshot/staging/member byte equality passed. No JSON members, tests, private
  settings, helper scripts, copy lists or checksum artifacts are shipped.
- Handoff: unzip locally outside checkouts; copy/paste individual files into
  remote NGINe Coder after live comparison/merge. Rebuild the shared backend
  image and recreate backend, memory-worker and evidence-worker individually.
  No frontend rebuild, migration, source refresh or search backfill is required.
- Status: prepared for the user's requested handoff; sending not confirmed.
  Deployment, live model/gateway acceptance and measured quality unverified.
  No live checkout, container, database, private configuration or volume changed.

November 4 later candidate-only amendment: the local and company
`backend/app/services/ai_agent/constants.py` reasoning prompts now explicitly
request supported historical incidents for outage-impact answers and
history-backed troubleshooting suggestions in the last answer paragraph.
Next-step questions receive suggestions directly; absent history must be
disclosed. Both pipeline suites passed (12 tests each). The earlier R33 ZIP and
staging remain unchanged, so their constants differ from the amended snapshot.
No new transfer was requested or prepared; the next transfer revision remains
R34. R33's recorded integrity checks describe its original packaging time.

On user confirmation, update the relevant row and revision record with the
revision/date, retained artifact and separate deployment evidence. Future
revision preparation updates the candidate/pending state without advancing sent.

## Workflow migration exports

Current accepted artifact: `workflow-opencode.zip`, containing only
`.opencode/skills/workflow/SKILL.md` and five references. Earlier R1/R2
company-code-context exports below were scope mistakes and are superseded as the
requested deliverable. The final OpenCode export omits agents/openai.yaml and
adapts explicit invocation wording. The user reported this final export sent
on November 3; exact sending date and Coder loading remain unverified.

The subsequent LOCAL company-code-context skill update changes future packaging
defaults only: explicitly select the requested skill, include destination files
only, and add README.md only for required commands/setup. No copy-list, checksum,
manifest or helper artifacts by default. Integrity/provenance checks stay local;
historical package requirements remain recorded. That update did not regenerate
the accepted workflow ZIP or change any application revision family.

<a id="company_workflow_opencode_r1_2026-11-03"></a>
### Company workflow for OpenCode R1 - November 3, 2026

- Purpose: user-requested full workflow/context migration. This is a standalone
  reference export of the currently reconciled snapshot, not an additive or
  cumulative production overlay and not an exact archive of earlier R revisions.
- Artifact: `company_workflow_opencode_r1_2026-11-03.zip` and matching loose folder.
  ZIP SHA-256 is recorded in the adjacent `.zip.sha256` sidecar; per-file hashes
  and exact transported paths are in its SHA256SUMS.txt and WORKFLOW_FILES.txt.
  The sidecar remains outside the ZIP to avoid a self-referential ledger hash.
- Scope: full `.codex/skills/company-code-context/` copied to
  `.opencode/skills/company-code-context/` and retained at its canonical path for
  guide links/re-export; `company-context/` including the
  source candidate/tests, current guides, version ledger and retained history;
  `handover/` and supporting `docs/`. Only the three maintained transfer guides
  are copied from transfers; nested packages, dependencies, caches, build output,
  private env/configuration files and key/certificate files are excluded.
- JSON transport names receive `.txt`; bytes remain identical. The bundled
  RESTORE_JSON.py verifies hashes and restores exact names in the reference
  workspace. Original local evidence is unchanged.
- Prerequisites: no earlier workflow export required. Earlier production-family
  requirements remain recorded in this ledger; exporting the snapshot does not
  establish their presence in the live checkout. Existing verified Git baseline:
  not recorded. Source provenance remains the November 3 reconciliation.
- Verification: 829 ZIP members passed CRC and staged-byte comparison; 822
  reference payload files matched their original sources after transport-name
  restoration. All 11 JSON filenames restored in a separate extracted workspace;
  repeat restoration, deliberate-tamper rejection and ZIP sidecar hash passed.
  No `.json` ZIP members; skill validation passed. No application
  code changes or new application test claims are made for this export.
- Deployment paths: none; FILES_TO_COPY.txt is empty. Preserve this as a separate
  workflow workspace and compare live source before later code changes.
- Status: superseded after the user clarified that only the workflow skill was
  requested. The full ZIP, matching loose folder and checksum were deleted on
  November 3 at the user's request. No sending or deployment was established.
- Initial replacement (superseded by workflow R2 below):
  `company-code-context-skill-only.zip`, formerly 12,445 bytes, contained only
  the four skill files under `.opencode/skills/company-code-context/`. It includes
  no company source snapshot, context archive or handover tree. Referenced company
  context must already exist in the destination project. ZIP CRC and all four
  source-byte comparisons passed; sending/OpenCode installation remain unverified.

<a id="company_workflow_opencode_r2_2026-11-03"></a>
### Company workflow for OpenCode R2 - November 3, 2026

- User clarification: extract locally, then copy/paste individual files or full
  contents into remote NGINe Coder. ZIP upload/remote unzip is unavailable.
- Complete skill-only replacement for the R1 skill-only artifact; no earlier
  workflow installation is required. Application revision families are unchanged.
- Artifact: `company-code-context-skill-only.zip` (updated in place). Exact copy
  paths are in FILES_TO_COPY.txt, and per-file hashes in SHA256SUMS.txt.
  Size: 12,742 bytes; ZIP SHA-256:
  `b8a5da9e6cb3f5e05f7e32b3f67abf88ba93975780d115f3234411b3be26284e`.
- Included skill files: `.opencode/skills/company-code-context/SKILL.md`,
  `agents/openai.yaml`, `references/workflow-export.md`, and
  `scripts/export_workflow.py` (the last three under that same skill directory).
  Root README.md, FILES_TO_COPY.txt and SHA256SUMS.txt stay on the local computer.
  No snapshot, history, handover, other skills or production code are bundled.
- The exporter now packages only this skill and its local installation notes;
  the superseded full-context exporter is no longer the default behavior.
- Preconditions: referenced company-context/ and handover/ must already be
  available in the remote project for context-dependent work. Report missing
  context; do not fabricate it or silently bundle another application tree.
- Prepared locally. No sending, remote copying, OpenCode discovery, deployment,
  rebuild, configuration or data changes established. Existing Git baseline:
  not recorded. No application tests required for skill/docs packaging changes.
- Verification passed: skill frontmatter validation; ZIP CRC; exact seven-member
  inventory (four skill files and three local instruction/inventory files);
  source-byte equality, copy-list scope and every member checksum. No `.json`
  ZIP members. Local verification does not establish Coder-side installation.

### New entry template

- Family/revision, date, purpose and additive/cumulative status.
- Exact changed production paths and required prior revisions.
- Snapshot synchronization and verification results; existing Git commit/tag
  when available, otherwise `not recorded`.
- Delivery: prepared/sent (with known date); deployment: confirmed/unverified.
- Artifact filename/hash while present; removal date after manual deletion.


## Current family selection

These are the reconciled local candidate versions, not a statement of live
installation. Full earlier R-series prerequisites and decisions are in the
[frozen family history](../archive/maintenance/transfer-history-before-retirement-2026-11-03.md).
Read the relevant family there before generating its next revision.

| Family | Current candidate | Prerequisites / selection |
| --- | --- | --- |
| Evidence/document retrieval | R44 reviewed learning on R43/R42 and restored V5/R38; R41 evaluator retained | R44 requires R43/R42 and its recorded V5/R33/R36/R38 baseline. R39-R41 evaluator updates remain independent; V6/R34 withdrawn. See individual revision records. |
| Evaluator | R41 clean report | Additive on R39/R40 or verified equivalents; earlier helpers and application baseline remain required |
| Chat continuity | R3 | R1 plus AI-agent R1–R6; R2 regex fallback superseded |
| AI-agent orchestration | R6 | R1–R5 and evidence/Docling baseline |
| Docling integration | R11 | Cumulative R9 plus PostgreSQL 18 correction R10; R11 operator layout |
| Graph workspace | R4 | R1/R2; replaces optional R3 CSS-only change |
| Dependency reachability | R1 | Independent existing company graph/driver baseline |
| CSV preview pagination | R1 | Existing editable CSV flow; independent family |
| Session JSON | R1 | Existing session repository/API |
| Persistent volumes/Neo4j auth | R2 | Cumulative replacement of R1 |
| Handover/environment examples | R12 versioning plan + R11/R10/R9 handbook + R5 examples | R12 additive documentation only over R11/R10/R9/equivalent; earlier commands/runtime/templates remain separate. |
| Standalone Docling smoke | R2 | Diagnostic kit only; archived, not deployed application source |

Snapshot validation at retirement: 615 backend tests passed, 9 skipped; 25
frontend tests, typecheck/build and R32 preflight passed during reconciliation.
The 152 refreshed-path hashes matched before retirement. Live acceptance is
unverified. Retirement removes delivery copies; it does not install code.

## Historical package index

Package names below are historical metadata identifiers from the November 3
cleanup. Later pending deliveries are recorded above. For exact reviewed paths and original
package instructions/hashes, consult the linked retirement metadata. Earlier
source may be superseded and is not recoverable from hashes alone.

| Package record | Date | Local reconciliation | Delivery / deployment |
| --- | --- | --- | --- |
| <a id="system-dependency-multi-hub-graph-overview-2026-08-14"></a>`system-dependency-multi-hub-graph-overview-2026-08-14` | 2026-08-14 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_automatic_impact_evidence_retrieval_2026-08-26"></a>`company_automatic_impact_evidence_retrieval_2026-08-26` | 2026-08-26 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_blended_evidence_graph_upgrade_2026-08-26"></a>`company_blended_evidence_graph_upgrade_2026-08-26` | 2026-08-26 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_ui_status_fix_2026-08-26"></a>`company_evidence_ui_status_fix_2026-08-26` | 2026-08-26 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_ai_document_first_safe_operational_read_2026-08-27"></a>`company_ai_document_first_safe_operational_read_2026-08-27` | 2026-08-27 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_ai_document_first_safe_operational_read_2026-08-27__zip_original"></a>`company_ai_document_first_safe_operational_read_2026-08-27__zip_original` | 2026-08-27 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_advisory_recall_verifier_2026-08-31"></a>`company_advisory_recall_verifier_2026-08-31` | 2026-08-31 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_advisory_recall_verifier_code_overlay_2026-08-31"></a>`company_advisory_recall_verifier_code_overlay_2026-08-31` | 2026-08-31 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_historical_memory_verifier_code_overlay_2026-08-31"></a>`company_historical_memory_verifier_code_overlay_2026-08-31` | 2026-08-31 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="evidence_rag_evaluation_overlay_2026-08-31"></a>`evidence_rag_evaluation_overlay_2026-08-31` | 2026-08-31 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_rag_actual_cases_2026-09-01"></a>`company_evidence_rag_actual_cases_2026-09-01` | 2026-09-01 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_rag_actual_cases_2026-09-01__zip_original"></a>`company_evidence_rag_actual_cases_2026-09-01__zip_original` | 2026-09-01 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_langgraph_workflow_edge_fix_2026-09-01"></a>`company_langgraph_workflow_edge_fix_2026-09-01` | 2026-09-01 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_provider_neutral_ai_cleanup_2026-09-01"></a>`company_provider_neutral_ai_cleanup_2026-09-01` | 2026-09-01 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_qwen3_embedding_4b_2560_2026-09-03"></a>`company_qwen3_embedding_4b_2560_2026-09-03` | 2026-09-03 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_qwen3_embedding_4b_2560_2026-09-03__zip_original"></a>`company_qwen3_embedding_4b_2560_2026-09-03__zip_original` | 2026-09-03 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_ai_agent_safe_diagnostics_fix_2026-09-07"></a>`company_ai_agent_safe_diagnostics_fix_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_ai_agent_safe_diagnostics_fix_r2_2026-09-07"></a>`company_ai_agent_safe_diagnostics_fix_r2_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_ai_agent_safe_diagnostics_fix_r3_2026-09-07"></a>`company_ai_agent_safe_diagnostics_fix_r3_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_ai_led_graph_routing_2026-09-07"></a>`company_ai_led_graph_routing_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_document_profile_evidence_v1_2026-09-07"></a>`company_document_profile_evidence_v1_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_mixed_source_reuse_promotion_fix_2026-09-07"></a>`company_evidence_mixed_source_reuse_promotion_fix_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_section_review_resilience_2026-09-07"></a>`company_evidence_section_review_resilience_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_graph_json_parser_fix_2026-09-07"></a>`company_graph_json_parser_fix_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_guided_evidence_investigation_2026-09-07"></a>`company_guided_evidence_investigation_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_first_knowledge_lookup_2026-09-08"></a>`company_evidence_first_knowledge_lookup_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_first_knowledge_lookup_2026-09-08__zip_original"></a>`company_evidence_first_knowledge_lookup_2026-09-08__zip_original` | 2026-09-08 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_first_knowledge_lookup_provider_neutral_r2_2026-09-08"></a>`company_evidence_first_knowledge_lookup_provider_neutral_r2_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08"></a>`company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_first_knowledge_lookup_rag_v1_full_routing_provider_neutral_r4_2026-09-08"></a>`company_evidence_first_knowledge_lookup_rag_v1_full_routing_provider_neutral_r4_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_first_knowledge_lookup_rag_v1_provider_neutral_r3_2026-09-08"></a>`company_evidence_first_knowledge_lookup_rag_v1_provider_neutral_r3_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_memory_subject_systems_r1_2026-09-08"></a>`company_evidence_memory_subject_systems_r1_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_r5_frontend_status_placement_r2_2026-09-08"></a>`company_evidence_r5_frontend_status_placement_r2_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_separate_ingestion_summary_status_r1_2026-09-08"></a>`company_evidence_separate_ingestion_summary_status_r1_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_memory_summary_system_ids_r2_2026-09-09"></a>`company_evidence_memory_summary_system_ids_r2_2026-09-09` | 2026-09-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_multi_source_memory_draft_r3_2026-09-09"></a>`company_evidence_multi_source_memory_draft_r3_2026-09-09` | 2026-09-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_multi_source_memory_types_r4_2026-09-09"></a>`company_evidence_multi_source_memory_types_r4_2026-09-09` | 2026-09-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_evaluation_scope_default_system_report_r6_2026-09-09"></a>`company_evidence_rag_evaluation_scope_default_system_report_r6_2026-09-09` | 2026-09-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_evaluation_compatibility_r11_2026-09-10"></a>`company_evidence_rag_evaluation_compatibility_r11_2026-09-10` | 2026-09-10 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_evaluation_visibility_r9_2026-09-10"></a>`company_evidence_rag_evaluation_visibility_r9_2026-09-10` | 2026-09-10 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_optional_source_assertion_r7_2026-09-10"></a>`company_evidence_rag_optional_source_assertion_r7_2026-09-10` | 2026-09-10 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_precision_p1_p3_r8_2026-09-10"></a>`company_evidence_rag_precision_p1_p3_r8_2026-09-10` | 2026-09-10 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_top1_document_answer_r10_2026-09-10"></a>`company_evidence_rag_top1_document_answer_r10_2026-09-10` | 2026-09-10 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_ai_agent_tool_orchestration_r1_2026-09-14"></a>`company_ai_agent_tool_orchestration_r1_2026-09-14` | 2026-09-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_compact_rank1_report_r12_2026-09-14"></a>`company_evidence_rag_compact_rank1_report_r12_2026-09-14` | 2026-09-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_explicit_rank1_diagnostics_r14_2026-09-14"></a>`company_evidence_rag_explicit_rank1_diagnostics_r14_2026-09-14` | 2026-09-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_live_cases_path_r13_2026-09-14"></a>`company_evidence_rag_live_cases_path_r13_2026-09-14` | 2026-09-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_persistent_database_volumes_auth_r1_2026-09-14"></a>`company_persistent_database_volumes_auth_r1_2026-09-14` | 2026-09-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_qwen3_consolidated_schema_2560_r1_2026-09-14"></a>`company_qwen3_consolidated_schema_2560_r1_2026-09-14` | 2026-09-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_ai_agent_tool_orchestration_r2_2026-09-15"></a>`company_ai_agent_tool_orchestration_r2_2026-09-15` | 2026-09-15 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_ai_agent_tool_orchestration_r3_2026-09-15"></a>`company_ai_agent_tool_orchestration_r3_2026-09-15` | 2026-09-15 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_graph_failure_highlighting_r1_2026-09-28"></a>`company_graph_failure_highlighting_r1_2026-09-28` | 2026-09-28 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_persistent_database_volumes_auth_r2_2026-09-28"></a>`company_persistent_database_volumes_auth_r2_2026-09-28` | 2026-09-28 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_topk_filters_r15_2026-09-29"></a>`company_evidence_rag_topk_filters_r15_2026-09-29` | 2026-09-29 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_ai_agent_tool_orchestration_r4_2026-09-30"></a>`company_ai_agent_tool_orchestration_r4_2026-09-30` | 2026-09-30 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_evaluator_only_r16_2026-09-30"></a>`company_evidence_rag_evaluator_only_r16_2026-09-30` | 2026-09-30 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_ai_agent_tool_orchestration_r5_2026-10-05"></a>`company_ai_agent_tool_orchestration_r5_2026-10-05` | 2026-10-05 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_answer_coverage_r17_2026-10-05"></a>`company_evidence_rag_answer_coverage_r17_2026-10-05` | 2026-10-05 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_compact_review_ui_r3_2026-10-06"></a>`company_evidence_compact_review_ui_r3_2026-10-06` | 2026-10-06 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_graph_chat_workspace_r1_2026-10-06"></a>`company_graph_chat_workspace_r1_2026-10-06` | 2026-10-06 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_graph_chat_workspace_r2_2026-10-07"></a>`company_graph_chat_workspace_r2_2026-10-07` | 2026-10-07 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_primary_r1_2026-10-08"></a>`company_docling_primary_r1_2026-10-08` | 2026-10-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_python_r2_2026-10-08"></a>`company_docling_python_r2_2026-10-08` | 2026-10-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_temp_smoke_r1_2026-10-08"></a>`company_docling_temp_smoke_r1_2026-10-08` | 2026-10-08 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_docling_temp_smoke_r1_2026-10-08_txt"></a>`company_docling_temp_smoke_r1_2026-10-08_txt` | 2026-10-08 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_docling_temp_smoke_r2_2026-10-08_txt"></a>`company_docling_temp_smoke_r2_2026-10-08_txt` | 2026-10-08 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_docling_full_latest_r9_2026-10-09"></a>`company_docling_full_latest_r9_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_retained_volumes_r8_2026-10-09"></a>`company_docling_retained_volumes_r8_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_sql_recovery_r7_2026-10-09"></a>`company_docling_sql_recovery_r7_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_temporary_full_r3_2026-10-09"></a>`company_docling_temporary_full_r3_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_temporary_full_r4_2026-10-09"></a>`company_docling_temporary_full_r4_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_temporary_full_r5_2026-10-09"></a>`company_docling_temporary_full_r5_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_temporary_full_r6_2026-10-09"></a>`company_docling_temporary_full_r6_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_postgres18_r10_2026-10-12"></a>`company_docling_postgres18_r10_2026-10-12` | 2026-10-12 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_precision_coverage_r18_2026-10-12"></a>`company_evidence_rag_precision_coverage_r18_2026-10-12` | 2026-10-12 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_session_json_serialization_r1_2026-10-12"></a>`company_session_json_serialization_r1_2026-10-12` | 2026-10-12 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_ai_agent_tool_orchestration_r6_2026-10-13"></a>`company_ai_agent_tool_orchestration_r6_2026-10-13` | 2026-10-13 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_retrieval_only_r19_2026-10-13"></a>`company_evidence_rag_retrieval_only_r19_2026-10-13` | 2026-10-13 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_opensearch_parent_chunks_r20_2026-10-14"></a>`company_evidence_opensearch_parent_chunks_r20_2026-10-14` | 2026-10-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_opensearch_runtime_r21_2026-10-14"></a>`company_evidence_opensearch_runtime_r21_2026-10-14` | 2026-10-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_opensearch_single_compose_r22_2026-10-16"></a>`company_evidence_opensearch_single_compose_r22_2026-10-16` | 2026-10-16 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_shared_knowledge_search_hotfix_r24_2026-10-19"></a>`company_shared_knowledge_search_hotfix_r24_2026-10-19` | 2026-10-19 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_shared_knowledge_search_r23_2026-10-19"></a>`company_shared_knowledge_search_r23_2026-10-19` | 2026-10-19 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_csv_import_preview_pagination_r1_2026-10-20"></a>`company_csv_import_preview_pagination_r1_2026-10-20` | 2026-10-20 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_answer_hit_r25_2026-10-20"></a>`company_evidence_rag_answer_hit_r25_2026-10-20` | 2026-10-20 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_handover_env_examples_r1_2026-10-20"></a>`company_handover_env_examples_r1_2026-10-20` | 2026-10-20 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_compact_report_r26_2026-10-21"></a>`company_evidence_rag_compact_report_r26_2026-10-21` | 2026-10-21 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_content_quality_r29_2026-10-22"></a>`company_evidence_content_quality_r29_2026-10-22` | 2026-10-22 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_ai_judge_r27_2026-10-22"></a>`company_evidence_rag_ai_judge_r27_2026-10-22` | 2026-10-22 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_compact_judge_r28_2026-10-22"></a>`company_evidence_rag_compact_judge_r28_2026-10-22` | 2026-10-22 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_refresh_r30_2026-10-27"></a>`company_evidence_rag_refresh_r30_2026-10-27` | 2026-10-27 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_operator_migrations_r11_2026-10-28"></a>`company_docling_operator_migrations_r11_2026-10-28` | 2026-10-28 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_graph_reachability_r1_2026-10-28"></a>`company_graph_reachability_r1_2026-10-28` | 2026-10-28 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_document_review_r31_2026-10-29"></a>`company_evidence_document_review_r31_2026-10-29` | 2026-10-29 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_chat_continuity_r1_2026-11-02"></a>`company_chat_continuity_r1_2026-11-02` | 2026-11-02 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_chat_continuity_r2_2026-11-02"></a>`company_chat_continuity_r2_2026-11-02` | 2026-11-02 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_chat_continuity_r3_2026-11-02"></a>`company_chat_continuity_r3_2026-11-02` | 2026-11-02 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_graph_chat_workspace_r3_2026-11-02"></a>`company_graph_chat_workspace_r3_2026-11-02` | 2026-11-02 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_graph_chat_workspace_r4_2026-11-02"></a>`company_graph_chat_workspace_r4_2026-11-02` | 2026-11-02 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_handover_env_examples_r2_2026-11-02"></a>`company_handover_env_examples_r2_2026-11-02` | 2026-11-02 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_v4_retrieval_r32_2026-11-03"></a>`company_evidence_v4_retrieval_r32_2026-11-03` | 2026-11-03 | Incorporated or superseded in current candidate | User recalls V4 as latest sent (November 3 report); tentative; deployment unverified |

## Retired loose helpers

<a id="company_docling_fresh_setup_r6_README.md"></a>

- `company_docling_fresh_setup_r6_README.md`: retired transport helper; current source is in the snapshot. Original transfer index and package inventories are retained in the retirement metadata.

<a id="company_docling_full_latest_r9_README.md"></a>

- `company_docling_full_latest_r9_README.md`: retired transport helper; current source is in the snapshot. Original transfer index and package inventories are retained in the retirement metadata.

<a id="company_docling_retained_volumes_r8_README.md"></a>

- `company_docling_retained_volumes_r8_README.md`: retired transport helper; current source is in the snapshot. Original transfer index and package inventories are retained in the retirement metadata.

<a id="multi-hub-graph-overview-transfer-README.md"></a>

- `multi-hub-graph-overview-transfer-README.md`: retired transport helper; current source is in the snapshot. Original transfer index and package inventories are retained in the retirement metadata.

