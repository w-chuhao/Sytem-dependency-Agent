# Company transfer revision ledger

This is the maintained source of truth for company-transfer revision families.
It is not a replacement for archive READMEs or the live checkout.

As of October 5, 2026, transfer storage is extracted-only at the user's
request. The historical `.zip` names in this ledger identify revisions;
read the corresponding folder under `output/transfers/`. Consult
`output/transfers/archive-extraction-audit-2026-10-05.json` for exact
archive-to-folder mappings, including preserved `__zip_original` variants.

## Revision rule

Every new company-targeted code transfer belongs to an ascending R-series:
`R1` is the oldest revision in a new family, and each later revision is the
next integer (`R2`, `R3`, ...). Before making new company code, read every
available revision in the relevant family from `R1` through the latest one,
then compare those files with `company_code/` and the live checkout. Do not
assume that the latest revision is complete unless its README says it is.

New revision READMEs must identify all prior revisions they incorporate or
require, declare whether they are cumulative, and list every included file.
Update this ledger and `output/transfers/README.md` when creating a revision.
Legacy archives retain their existing names and are recorded as historical
pre-series material rather than renamed.

## Package scope rule

Review every relevant R-tagged archive and context chapter before creating a
company transfer. The review is for compatibility and dependency analysis; it
does not mean every prior change belongs in the next ZIP.

Unless the user explicitly requests a cumulative/full transfer, package only
the newest change's necessary files, README, and preflight. Name any earlier
R revisions that must already be applied in the README. Carry earlier files
forward only when they are tightly coupled and necessary for the new change to
work, and explain that inclusion in the README.

## Current revision families

### Graph chat workspace

- `R2` (current): `company_graph_chat_workspace_r2_2026-10-07.zip`.
  Narrow additive overlay requiring workspace R1 and its existing AI-agent
  R1–R5, evidence-classification R5 and graph-highlighting R1 prerequisites.
  Two production files stack the full-width graph above a full-width bounded
  chat panel, retaining the pinned composer and R1 controls. Inspect properties
  scrolls to the Inspector. The horizontal divider is no longer used. Preflight
  checks the exact components/graph location to catch misplaced UI files.
  Tests, backend files, settings and data are excluded. Local and isolated
  company builds/tests passed; browser checks used mocked APIs. Live deployment
  is unconfirmed; compare and copy individual paths, then rebuild only frontend.

- `R1`: `company_graph_chat_workspace_r1_2026-10-06.zip`.
  First revision in this family; narrow additive frontend overlay, not cumulative.
  Requires AI-agent orchestration R1–R5, their existing evidence-first/classification
  R5 baseline, and graph failure-highlighting R1 (or verified equivalent merges).
  Twelve production files introduce a resizable graph/chat split, pinned composer,
  Chat/Inspector tabs, saved-session dropdown, collapsed tool details and mobile
  stacking. Cytoscape listeners reconnect after route remounts. R5 presentation
  is preserved in replaced files; its result/explanation helpers are prerequisites
  and excluded. The earlier evidence-import R3 package remains separate.
  FILES_TO_COPY.txt, hashes, read-only preflight and staging instructions accompany
  the loose folder and ZIP. No tests, backend files, settings, dependencies, data
  or deployment configuration are included. Isolated company frontend build and
  all 11 tests passed; live deployment is unconfirmed.

### Graph failure highlighting

- `R1` (current):
  `company_graph_failure_highlighting_r1_2026-09-28.zip`.
  This narrow frontend-only overlay introduces an explicit `down` node state,
  renders the investigated failed system in strong red, and changes affected
  systems and possible root causes to amber. It has no earlier revision
  prerequisites and contains no tests, backend changes, configuration,
  migrations, data, or deployment changes.

### Evidence import frontend

- Pre-series: `company_evidence_section_review_resilience_2026-09-07.zip`
  introduced the neutral classification fallback and extracted-preview UI.
- Pre-series: `company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip`
  contains the R5-compatible panel and CSS as part of a broader backend/frontend
  package.
- `R1`: `company_evidence_separate_ingestion_summary_status_r1_2026-09-08.zip`
  separates ingestion and AI-summary status streams, but is not cumulative
  because it omits R5 CSS.
- `R2` (cumulative frontend baseline):
  `company_evidence_r5_frontend_status_placement_r2_2026-09-08.zip` includes
  the hook, panel, and R5 CSS together. Use this rather than R1 for this family.
- `R3` (current additive compact-review UI):
  `company_evidence_compact_review_ui_r3_2026-10-06.zip` contains four production
  frontend files: the company-adapted import panel, compact section review,
  review model, and stylesheet. It preserves evidence-import R1/R2 status
  placement and evidence-memory R1–R4 multi-source/subject-system behavior.
  It requires those earlier baselines and evidence-classification R5, or verified
  equivalent merged behavior. Memory promotion is collapsed below review;
  sections paginate and support individual editing and additive bulk assignment.
  It includes file-first instructions, hashes and read-only preflight; tests,
  backend code, hooks, API clients, settings and data are excluded. The matching
  company snapshot is a preparation candidate, not confirmed live deployment.

### Evidence memory subject systems and mixed-source reuse

- `R1`:
  `company_evidence_memory_subject_systems_r1_2026-09-08.zip`.
  This additive package incorporates the R2 evidence-import frontend files and
  requires the existing R5 evidence-classification overlay. It restores the
  mixed-document reuse contract, provides the missing child-source repository
  query, and makes memory-promotion subject system IDs explicit and reviewable.
- `R2`:
  `company_evidence_memory_summary_system_ids_r2_2026-09-09.zip`.
  This additive package requires R1 and carries confirmed evidence-source IDs
  into the AI memory-draft prompt, waits for confirmation before enabling draft
  generation, repairs the promotion-selector synchronization, and recognizes
  stable system IDs as well as display names during candidate detection.
- `R3`:
  `company_evidence_multi_source_memory_draft_r3_2026-09-09.zip`.
  This additive package requires R1, R2, and the R5 classification overlay. It
  selects every detected mixed-document child source by default, lets the
  reviewer exclude unrelated children, generates one category-aware draft from
  the selected sources, and preserves all selected source references and their
  confirmed system IDs during promotion.
- `R4` (current): `company_evidence_multi_source_memory_types_r4_2026-09-09.zip`.
  This frontend-only correction requires R1–R3 and normalizes untyped
  evidence-source system-ID arrays before they enter React `string[]` state.

### Evidence-first routing and document-profile RAG

- Pre-series: the September 7 routing and document-profile overlays listed in
  `output/transfers/README.md`.
- `R4` (current consolidated revision):
  `company_evidence_first_knowledge_lookup_rag_v1_full_routing_provider_neutral_r4_2026-09-08.zip`.
- `R5` (current cumulative extension):
  `company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip`.
  Read R4 and R5 before extending this family; R5 carries the complete R4
  routing/RAG surface plus evidence-classification hardening.
- `R6` (current additive evaluation extension):
  `company_evidence_rag_evaluation_scope_default_system_report_r6_2026-09-09.zip`.
  It requires R5, adds a placeholder-only evaluation sample, defaults the
  evaluator to `default-team` when no scope is supplied, and reports retrieved
  source-system associations. It does not include a filled local benchmark.
- `R7` (current additive evaluation extension):
  `company_evidence_rag_optional_source_assertion_r7_2026-09-10.zip`.
  It requires R5 and R6, allows positive cases without expected source IDs,
  reports discovered IDs, and excludes discovery cases from source recall until
  a reviewer adds a source assertion.
- `R8` (current additive precision extension):
  `company_evidence_rag_precision_p1_p3_r8_2026-09-10.zip`.
  It requires R5, R6, and R7. It filters header-only and non-profile document
  profile chunks, applies a conservative semantic floor, uses focused-first
  evidence searches with a bounded fallback, and adds benchmark ranking
  diagnostics. It contains no migration or tests.
- `R9` (current additive evaluation-visibility extension):
  `company_evidence_rag_evaluation_visibility_r9_2026-09-10.zip`.
  It requires R5–R8 and preserves the exact ranked retrieved chunks in the
  private evaluation report, while explicitly marking generation as not run in
  the retrieval-only benchmark.
- `R10` (current additive top-one document-answer extension):
  `company_evidence_rag_top1_document_answer_r10_2026-09-10.zip`.
  It requires R5–R9 and replaces the retrieval-only benchmark with a single
  Rank-1 retrieval plus a configured-model, document-only answer simulation.
- `R11` (current additive evaluation compatibility repair):
  `company_evidence_rag_evaluation_compatibility_r11_2026-09-10.zip`.
  It requires R5–R10, restores compatibility with callers lacking an explicit
  answer generator, and corrects the company container fixture path. It carries
  the matching test because the repair directly affects its live execution.
- `R12` (current additive compact-report extension):
  `company_evidence_rag_compact_rank1_report_r12_2026-09-14.zip`.
  It requires R5–R11 and simplifies the live evaluator output to the expected
  answer, the single Rank-1 retrieved chunk and source, useful scores, and the
  generated answer. Retrieval and scoring behavior are unchanged.
- `R13` (current additive live-cases-path correction):
  `company_evidence_rag_live_cases_path_r13_2026-09-14.zip`.
  It requires R5–R12 and makes the evaluator contract test load the private
  `evaluation_cases.json` instead of requiring the optional sample file.
- `R14` (current additive explicit Rank-1 diagnostics extension):
  `company_evidence_rag_explicit_rank1_diagnostics_r14_2026-09-14.zip`.
  It requires R5–R13 and exposes the returned source ID plus semantic,
  lexical, and hybrid scores as top-level fields for every compact case,
  including explicit nulls when retrieval returns no Rank-1 chunk. The package
  is prepared, but live application has not been confirmed.
- `R15` (additive top-K and structured-filter extension):
  `company_evidence_rag_topk_filters_r15_2026-09-29.zip`.
  It requires R5–R14, keeps Rank 1 as the only answer-generation context, and
  adds reviewed standalone retrieval queries, parameterized document type,
  lifecycle, and source-date filters, Recall@1/3/5, mean reciprocal rank, and
  a pytest-independent private benchmark runner. It is not cumulative and
  contains no tests, filled cases, reports, secrets, configuration, or data.
- `R16` (evaluator-only transfer):
  `company_evidence_rag_evaluator_only_r16_2026-09-30.zip`.
  This narrow, non-cumulative repackage requires R5–R15 in the live checkout.
  It carries the R15 evaluator's three Python modules and the matching pytest
  entrypoint, explicitly requested for transfer, but no retrieval/service/API
  changes. It cannot add top-K or filter support to a pre-R15 checkout. It
  contains no private cases, reports, secrets, model settings, or data.
- `R17` (current answer-coverage diagnostics transfer):
  `company_evidence_rag_answer_coverage_r17_2026-10-05.zip`.
  This narrow additive overlay requires R5-R16 (or verified equivalent merged
  state). It contains only the updated evaluator runner and new phrase-coverage
  helper, with file-first instructions, manifest, and standard-library preflight.
  It exposes per-rank full/partial/none coverage, full passage text, missing
  phrases, the first full-answer rank, and separate retrieval/generation checks.
  Retrieval, prompts, Rank-1 scoring, and stored chunks are unchanged. Tests
  remain in company_code/ and are excluded from the ZIP. No private cases,
  reports, credentials, settings, or data are included. Deployment is unconfirmed.

### Qwen3 consolidated fresh-database schema

- `R1` (current):
  `company_qwen3_consolidated_schema_2560_r1_2026-09-14.zip`.
  This independent, cumulative fresh-database bootstrap combines the current
  session/long-term-memory schema and evidence schema into two ordered SQL
  files using `halfvec(2560)`. It does not require the historical populated-
  database Qwen conversion archive. Its preflight requires operators to check
  the attached Postgres named volume before initializing missing tables.

### AI agent tool orchestration

- `R1`:
  `company_ai_agent_tool_orchestration_r1_2026-09-14.zip`.
  This additive provider-neutral backend overlay introduces a separately
  configured OpenAI-compatible `AI_AGENT` for registered tool selection and
  evidence-grounded drafting, followed by the existing main reasoning model
  and verifier. It carries the tightly coupled workflow, nodes, edges, client,
  configuration, verification, trace-filtering, and fallback files plus a
  placeholder-only `.env.example`. It is not cumulative and has no earlier
  revisions in this family. It requires the current company read-only tool
  providers, execution guard, and deterministic direct-tool helper. Tests stay
  in `company_code/` and are intentionally excluded from the ZIP.
- `R2`:
  `company_ai_agent_tool_orchestration_r2_2026-09-15.zip`.
  This additive production overlay requires R1 and the current R5 routing
  baseline. It restores detailed multi-section operator reports, passes full
  recalled memories and authoritative graph data to the reasoning stage,
  expands representative graph samples to ten, makes the verifier check
  material omissions, adds sanitized AI-agent response/failure metadata logs,
  and aligns the graph-chat service/router call contract while retaining
  backend safety overrides. It contains no tests, settings, `.env`, secrets,
  certificates, migrations, or deployment changes.
- `R3`:
  `company_ai_agent_tool_orchestration_r3_2026-09-15.zip`.
  This narrow additive compatibility overlay requires R1 and R2. It restores
  the exact established frontend presentation contract: `answer` remains the
  narrative beneath the UI's Summary label, structured `data` remains the
  separate Results panel, and `aiExplanation` retains Impact Analysis Summary,
  Key Observations, and Recommended Next Steps. `AI_AGENT` improves tool
  selection and the evidence brief without redefining the final voice or
  layout. The verifier may revise the summary or explanation independently.
  It contains no tests, configuration, `.env`, secrets, certificates,
  migrations, frontend files, or deployment changes.
- `R4`:
  `company_ai_agent_tool_orchestration_r4_2026-09-30.zip`.
  This narrow additive overlay requires R1–R3. It lets simple chat and agent
  questions receive concise answers while preserving detailed reports for
  complex investigations. Recommended Next Steps may suggest a previously
  successful fix, such as a restart, when supported by retrieved history;
  suggestions remain conditional and evidence-grounded. It contains three
  production files, file-first copy instructions, a manifest, and preflight;
  no tests, settings, `.env`, secrets, certificates, migrations, frontend
  files, data, or deployment changes.
- `R5` (current):
  `company_ai_agent_tool_orchestration_r5_2026-10-05.zip`.
  This additive, non-cumulative browser-chat and routing overlay requires
  AI-agent R1–R4 and the existing evidence-first R5 baseline required by R2.
  It favors one-line answers, presents detailed browser replies as Overview,
  Systems/relationships, and Recommendations, hides browser verifier metadata,
  and preserves confident model routes with deterministic low-confidence
  fallback. It preserves company classifier retries and adds the missing
  question-shape policy method required by routing. Its eight production files
  exclude clients, settings, workflow/service replacements, tests, private data,
  credentials, migrations, and deployment configuration.

### Persistent database volumes and Neo4j authentication

- `R1` (superseded):
  `company_persistent_database_volumes_auth_r1_2026-09-14.zip`.
  This package correctly pins the external volumes, but its fresh-volume path
  calls `neo4j-admin dbms set-initial-password`. That launcher cannot discover
  its Java process command under the confirmed rootless Podman environment and
  fails even though direct Java works. Do not use R1 for a fresh Neo4j volume.
- `R2` (current):
  `company_persistent_database_volumes_auth_r2_2026-09-28.zip`.
  This cumulative replacement retains the exact external volume names and
  direct-Java Neo4j runtime, rejects ephemeral `/tmp` graphroots, creates only
  missing empty volumes on a new machine, and replaces the failing admin call
  with a one-time interactive Cypher Shell password bootstrap. It includes the
  company Nexus Dockerfile, direct Cypher Shell wrapper, deployment preflight,
  and complete new-machine instructions. It contains no secrets, database
  contents, application code, migrations, or tests.

## Historical material

The remaining archives in `output/transfers/` predate this ledger or are
independent migration/evaluation packages. Read their archive README and the
transfer guide before selecting them; do not assign them a new R number
retroactively.
