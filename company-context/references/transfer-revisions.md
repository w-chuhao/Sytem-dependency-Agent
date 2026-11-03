# Company transfer revision ledger

November 3 source-reference update: the [snapshot](../company_code/README.md)
has been reconciled with the applicable transfer history through evidence R32
and the independent latest families. See the [refresh handover](../archive/sessions/current-session-2026-11-03.md).
This updates the local candidate only; revision dependencies and historical
packages below remain unchanged, and no live rollout or new R revision is claimed.

This is the maintained source of truth for company-transfer revision families.
It is not a replacement for archive READMEs or the live checkout.

October 20 runtime status: [the latest shared-search trace](../archive/sessions/current-session-2026-10-20.md)
reports OpenSearch for both document and memory retrieval without fallback. This
verifies that request's R23-style behavior, not exact application of every R24
file or worker setting. Historical package checks below keep their original
provenance; this context update creates no new revision or archive.

As of October 13, 2026, historical transfer storage is extracted-only at the user's
request. The historical `.zip` names in this ledger identify revisions;
read the corresponding folder under `company-context/transfers/`. Consult
`company-context/transfers/archive-extraction-audit-2026-10-05.json` for historical
extractions and `company-context/transfers/zip-removal-audit-2026-10-13.json` for the
21 later ZIPs removed after path-and-hash comparison with retained folders.
New explicitly requested transfer ZIPs may accompany their loose folders.

## Revision rule

Every new company-targeted code transfer belongs to an ascending R-series:
`R1` is the oldest revision in a new family, and each later revision is the
next integer (`R2`, `R3`, ...). Before making new company code, read every
available revision in the relevant family from `R1` through the latest one,
then compare those files with `company_code/` and the live checkout. Do not
assume that the latest revision is complete unless its README says it is.

New revision READMEs must identify all prior revisions they incorporate or
require, declare whether they are cumulative, and list every included file.
Update this ledger and `company-context/transfers/README.md` when creating a revision.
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

### Evidence R32 V4 retrieval ranking

- `R32` (2026-11-03):
  [company_evidence_v4_retrieval_r32_2026-11-03](../transfers/company_evidence_v4_retrieval_r32_2026-11-03/README.md)
  is the next narrow evidence-family overlay after R31. Four production paths
  add retrieval intent, optional exact-identifier boosts, Postgres RRF and bounded
  HTTP reranking with deterministic failure fallback. Non-cumulative: requires
  evidence R5–R19, R22 (incorporating R20/R21), R23/R24, R29/R30/R31, AI-agent
  R1–R6 and Docling R9/R10 or equivalent merged source. Keep R25–R28 evaluator
  separately installed. Config extends the R23 company provider-neutral version;
  retrieval extends R29's OpenSearch/parent/content-quality version. Available
  original/implicit R1 and R2–R31 references were reviewed and retained unchanged.
  File-first staging, hashes, read-only preflight and a matching ZIP are provided;
  tests/private data/dependencies/deployment files are excluded. Experiments remain
  off by default. No refresh, re-embedding or index rebuild is required. Shared
  backend rebuild and consumer recreation are needed; live quality/deployment
  are unverified. See package VERIFICATION.txt for local verification evidence.

### Chat continuity

- `R3` (2026-11-02, current):
  [AI-selected short-term context](../transfers/company_chat_continuity_r3_2026-11-02.zip)
  is a five-file backend overlay requiring R1 and AI-agent R1–R6. Supersedes
  optional R2: replaces its regex fallback with a semantic model decision before
  bounded same-session retrieval, then normal AI routing. Standalone turns skip
  context exposure and preserve state during persistence. Retains R1's changed
  service/coordinator behavior and R6 prompt baselines; R1 frontend/history files
  remain prerequisites. 112 focused tests pass on the documented R5/R6 overlay.
  Adds a model call when prior context is available; no live quality, deployment
  or data recovery is claimed. Loose folder and verified ZIP are provided.
- `R2` (2026-11-02, superseded by chat-continuity R3):
  [APS next-step follow-up](../transfers/company_chat_continuity_r2_2026-11-02.zip)
  is a narrow four-file additive overlay requiring R1 and AI-agent R1–R6.
  Addresses the supplied APS impact question followed by `what to do next`:
  explicit contextual routing/agent prompts and a bounded fallback retain the
  recent grounded investigation. Independent questions, missing context,
  clarification and routing failures remain separate. Uses newer R6 prompt
  baselines, retaining R1 service changes; no frontend or database change.
  118 tests pass on the documented R5/R6 company overlay, including 24 new
  follow-up cases. A verified ZIP accompanies the loose folder. No live rollout
  or long-term-memory recovery is claimed.
- `R1` (2026-11-02, required baseline for chat-continuity R3):
  [company_chat_continuity_r1_2026-11-02](../transfers/company_chat_continuity_r1_2026-11-02/README.md)
  is a new independent, non-cumulative four-file overlay. Separately bounds
  session notes/transcript, persists general-chat replies, reads nested assistant
  history and restores the browser chat on remount. Requires the existing company
  application and AI-agent R1–R6 or equivalent (including R5 routing policy).
  Retains installed session JSON R1 and evidence/Docling/workspace overlays.
  Includes file list, hashes and read-only preflight; tests remain outside the
  loose transfer. 94 company tests pass with the documented R5 policy prerequisite;
  frontend build/typecheck and 22 tests pass. Existing 12-hour session expiry is
  unchanged. No live deployment, deleted-data recovery or recall repair is claimed.

### Evidence R31 document review update

- `R31` (2026-10-29):
  [company_evidence_document_review_r31_2026-10-29](../transfers/company_evidence_document_review_r31_2026-10-29.zip)
  is the next narrow evidence-family overlay after R30. It requires the existing
  R5–R19, R22 (including R20/R21), R23/R24, R29/R30 company baseline, AI-agent
  R1–R6 and Docling R9/R10 or equivalent merged source. R25–R28 evaluator files
  stay separately installed. It adds reviewed document representations and
  source-specific refresh invalidation in nine production paths, preserving
  the newer R23 service/repository behavior. No schema, settings, provider,
  dependency, or deployment change is performed. Tests stay outside the ZIP;
  staged comparison and preflight are required before copying to a live checkout.
  November 2 [manual-copy guidance](../../handover/future-changes.md#r31-manual-file-copy-update)
  preserves existing Docling scripts/private configuration and R30 refresh modules.
  R31 adds none of those scripts. Rebuild backend/frontend and recreate backend,
  both workers and frontend. Successful installation remains unconfirmed.

### Graph dependency reachability

- `R1` (2026-10-28):
  [company_graph_reachability_r1_2026-10-28](../transfers/company_graph_reachability_r1_2026-10-28.zip)
  is a new independent, narrow three-file overlay with no earlier family
  revisions incorporated or required. It replaces affected/root-cause path
  enumeration with one edge snapshot and cycle-safe breadth-first traversal,
  preserving direct-edge propagation exceptions, case-insensitive roots,
  positive-length cycles and minimum hop counts. Adds a 15-second server query
  timeout, operation logs and a 100,000-edge fail-closed budget. Existing company
  Neo4j repository/driver baseline is required; other company revisions remain
  in place. Includes FILES_TO_COPY.txt, source baselines, integrity checks and
  read-only preflight; tests stay outside the ZIP. 25 offline tests pass,
  including 1,600 comparisons with old path semantics and a dense 70-node graph.
  Live Cypher validation, deployment and response timing remain unverified.

### CSV import preview pagination

- `R1` (current independent frontend overlay, 2026-10-20):
  `company_csv_import_preview_pagination_r1_2026-10-20.zip` and matching folder.
  Three production files add five-row, issue-first pagination to the existing
  editable CSV preview, retaining original row numbers, parent-owned edits and
  CSV apply order. This is not cumulative and has no earlier family revisions
  incorporated or required; the existing editable CSV flow is its prerequisite.
  Historical evidence-import R1–R3 and graph-workspace R1–R2 are separate;
  their panels/styles are not replaced. FILES_TO_COPY.txt, baseline/integrity
  hashes, read-only preflight and file-first staging instructions are included.
  Tests remain local and in company_code/, outside the ZIP. No backend,
  settings, dependencies, JSON members, secrets or data are included.
  Local build/typecheck and frontend tests passed. Company source matches the
  tested local files; live deployment/browser verification remains unperformed.

### Session JSON serialization

- `R1` (current): `company_session_json_serialization_r1_2026-10-12.zip`
  and matching folder. New independent family; requires the existing company
  session repository/API but no earlier family revision. One production file:
  backend/app/repositories/postgres_session_repository.py. Per-value Jsonb
  encoding converts nested UUIDs and dates without altering native SQL UUID
  parameters or global driver settings. Fixes the reported graph-chat
  finalize -> append_event UUID serialization exception. Original failure
  reproduced with the real Psycopg dumper; 18 focused tests pass afterward.
  No schema, data, dependencies, provider or Docling changes. Requires shared
  backend rebuild and recreation of backend plus both workers. Not cumulative;
  preserves separately applied Docling R1鈥揜10 and other company changes.
  Tests remain outside the package. Company deployment remains unverified.

### Standalone Docling temporary smoke diagnostics

- `R2` (current): `company_docling_temp_smoke_r2_2026-10-08_txt.zip` and matching folder.
  Complete standalone diagnostic kit, incorporating smoke R1 scripts and the
  one-command start_trial.sh launcher. No prerequisite transfer required. User
  extracts directly into ~/projects/TRIAL_DIR and runs that launcher; installation,
  caches and tests run from a fresh /tmp directory. Updated README/START_HERE give
  one-command instructions, restart/resume and optional PDF/model steps. Manifest
  uses .txt; no JSON files, dependencies or model weights are packaged. Empty
  FILES_TO_COPY.txt; no production app, Podman or volume changes. Archive integrity
  and Bash syntax checked; company Linux install remains unverified.

  Subsequent October 9 user report confirms Torch CPU calculation and Docling
  2.92.0 MD/HTML/DOCX conversion on company Coder after the process-local pip
  trusted-host workaround. PDF/OCR remains untested. The next implementation
  direction is recorded in
  [the temporary-runtime handover](../archive/plans/docling-temporary-runtime-plan-2026-10-09.md).

- R1 text-extension transport variant:
  `company_docling_temp_smoke_r1_2026-10-08_txt.zip` and matching folder.
  Same diagnostic scripts; MANIFEST.json is transported as MANIFEST.txt at the
  user's request. README explains checksum verification before renaming it back.
  This is not a code revision; original R1 artifacts are preserved.

- `R1`: `company_docling_temp_smoke_r1_2026-10-08.zip` and matching folder.
  New diagnostic family; no production Docling R1/R2 prerequisite or replacement.
  User explicitly requested test files. Twelve files provide a temporary venv
  installer, Torch CPU calculation, synthetic MD/HTML/DOCX/text-PDF generation,
  offline Docling checks, optional explicit model retrieval, guide and checksums.
  FILES_TO_COPY.txt is empty because nothing is deployed into the app. All runtime
  outputs/caches stay in the temporary extraction directory. Nexus-only TLS-verified
  install pins Torch 2.13.0/torchvision 0.28.0 and Docling 2.92.0; GPU-enabled builds
  are accepted while calculations and model options use CPU. Local checks used
  available Torch 2.9.1 CPU and passed office/web extraction. The selected company
  Linux build, Nexus dependencies and weights remain unverified. No database,
  Podman, volumes or app configuration are modified.

### Docling primary document conversion

- `R11` (operator migration layout, 2026-10-28):
  [loose transfer](../transfers/company_docling_operator_migrations_r11_2026-10-28/README.md)
  and matching ZIP. Narrow, additive, non-cumulative over R9 (which incorporates
  R1–R8) and R10. Five production paths move the three manually invoked
  Postgres/Neo4j/embedding maintenance files into `backend/migrations/`, add
  the ordered company setup SQL helper there, and update the existing setup
  entrypoint to import it. Existing SQL names and setup behavior stay intact;
  frontend has no SQL migration. The package README names exactly three old
  `backend/scripts/` files for conditional removal only after live comparison
  and merge; no folder, volume or historical transfer is removed. No backend
  app, Compose, schema, model, private data or dependency changes. Tests remain
  in `company_code/` outside the ZIP. Local syntax/import, scope, hashes and
  source-move checks pass; company deployment and live tests remain unverified.

- `R10` (prior additive correction; required by R11):
  `company_docling_postgres18_r10_2026-10-12.zip` and matching folder.
  Requires R9 (which incorporates R1鈥揜8). Two production files only:
  SQL Dockerfile and entrypoint. User-confirmed retained data is PostgreSQL 18
  under `18/docker`; the PG16 assumption in R7鈥揜9 was incorrect and its base
  image failed at Nexus with `manifest unknown`. Uses the Nexus-listed
  `0.8.6-pg18-bookworm`, checks PG18 and finds the existing versioned store.
  Missing, ambiguous and incompatible stores fail before initialization.
  No volume/schema/credential changes; no major-version migration or clearing.
  Twelve synthetic shell cases pass. Nexus build, exact minor/extension version,
  database startup and completed application setup remain unverified.
  README, read-only preflight, file list and hashes accompany the two files;
  tests and all earlier production files are excluded. R1鈥揜9 preserved.

- `R9` (current cumulative): `company_docling_full_latest_r9_2026-10-09.zip`
  and matching folder. Explicit user request for all today's Docling changes
  after wrong-folder copies. 50 production paths, R6 baseline + R7 SQL + R8
  corrections, incorporating applicable R1鈥揜5. Includes frontend/backend,
  single Compose, runtime/setup and SQL/Neo4j files; no prior Docling ZIP
  needed. Retains volumes and passwords; records cleared only explicitly.
  Existing company app/private configuration still required. Tests, JSON
  filenames, secrets, weights and dependencies excluded. Union/source/ZIP
  checks and frontend typecheck/build verified; R8 test results carry forward.
  Correct checkout and company rollout remain unconfirmed. R1鈥揜8 preserved.

Current selection: R9 full baseline, the additive R10 SQL correction, then
optional R11 operator-script layout after comparing the live checkout.
The following describes the October 9 compilation: R9 was explicitly requested after
files were copied into the wrong folder. It contains all applicable R1鈥揜8 files
in their latest form; no prior Docling ZIP must be copied first. R8 reset behavior
remains authoritative. The prior R6 + R7 + R8 selection below is historical.
R8 is intentionally six changed/new files only; it does not contain the earlier
app/schema/runtime files. The earlier incremental preference was NEW/CHANGED FILES ONLY. The explicit R9
request authorizes a full compilation now; keep future scope aligned with the
user's current request and retain simple copy-first instructions.
Do not run R6's old --reset-project option. Company rollout is not confirmed.
The earlier diagnostic trial and extensionless import repair are user-confirmed;
the production rebuild/record clearing is still planned.

- `R8` (historical additive; included in R9): `company_docling_retained_volumes_r8_2026-10-09.zip`
  and matching folder. Six changed/new files only, requiring R6 setup and R7
  SQL context. Supersedes the old destructive volume reset with retained-volume
  rebuild plus explicit --clear-databases (app SQL records and Neo4j graph).
  Preserves uploads, schema/category seeds, users and all named volumes.
  Adds original PGDATA detection through a second mount of the same SQL volume,
  read-only store probes and durable retry phases. Rejects --reset-project.
  Twenty-one mocked tests, six Linux cluster cases, Compose/contracts and ZIP
  checks pass locally. Company database clearing/build remains unverified.
  New README is also provided separately; R1鈥揜7 artifacts remain unchanged.

- `R7` (historical additive): `company_docling_sql_recovery_r7_2026-10-09.zip`
  and matching folder. Requires R6; contains only the four SQL build-context
  files missing from the snapshot, not a cumulative app package. Fresh-only
  PostgreSQL 16/pgvector replacement through company Nexus with parent-volume
  compatible PGDATA and password example. No credentials or database contents.
  Copy infra/sql, create private env matching backend DSN, check/build before
  resetting. Original Dockerfile unrecovered; Nexus build/live SQL unverified.
  R6 full package and prior revisions remain unchanged.

- `R6` (cumulative baseline; reset workflow superseded by R8): `company_docling_temporary_full_r6_2026-10-09.zip`
  and matching folder; 44 production paths. R1鈥揜5 app integration retained;
  compose.docling.yaml is superseded by its integration into compose.yaml.
  Adds project-scoped explicit destructive reset/fresh setup, full memory and
  evidence schemas and company Neo4j bootstrap. Requires retained live infra/sql
  build context and private configuration; not a whole-repository bootstrap.
  One Compose file for ordinary updates; host runtime script restores Docling.
  Tests, JSON filenames, secrets, dependencies, weights and data excluded.
  Seventeen mocked setup/deployment checks, single-file Compose validation,
  syntax and archive hashes pass. Live setup/storage fit remains unverified.
  Earlier revisions preserved. Full README is also supplied separately.

- `R5` (historical cumulative): `company_docling_temporary_full_r5_2026-10-09.zip`
  and matching folder. All R4 source plus the low-space deployment mode and
  Compose wrapper; 36 production paths. Exact captured app image IDs are
  reclaimed before rebuilding, with downtime, restart records and protected
  database/upload volumes. Postgres backup precedes migration. The user-confirmed
  extensionless hook import is included. No tests, JSON transport filenames,
  secrets, dependencies or data are bundled. Ten mocked deployment checks,
  frontend typecheck/build, shell syntax and archive hashes pass locally;
  company deployment/storage fit remains unverified. Earlier revisions preserved.

- `R4` (historical cumulative): `company_docling_temporary_full_r4_2026-10-09.zip`
  and matching folder. Includes all 34 R3 production paths plus
  `frontend/src/api/aiApi.ts`, which R3 omitted even though its updated
  `useEvidenceImport.ts` imports `getMemoryJob`. The helper already exists in
  the company snapshot and calls the established memory-job status endpoint.
  This repairs transfer completeness for older live API files; no application
  source behavior, runtime or migration is changed. Incorporates Docling R1-R3
  with the same earlier company-baseline prerequisites as R3. 35 production
  paths, simple copy-first instructions, checksums and a frontend-only repair
  option for users who already copied R3. R3 is preserved as historical.
  Validation reproduces the missing export with an older API file under the
  R3 overlay, then verifies the actual R4 overlay with typecheck/build/tests.

- `R3` (historical cumulative): `company_docling_temporary_full_r3_2026-10-09.zip`
  and matching folder. Explicitly requested full package incorporating the needed
  R1/R2 production paths plus the October 9 temporary-runtime implementation.
  The user requested copy-first handoff: copy all `COPY_TO_REPO/` contents into
  the existing checkout, review/edit there, then run `scripts/company/docling-deploy.sh`.
  One persistent launcher manages the disposable host venv, dependency lock,
  Nexus/TLS workaround, authenticated loopback adapter and CPU/offline conversion.
  The evidence worker reuses the normal backend image. All established volumes,
  provider clients, model assignments, review and multi-source memory remain.
  Replaces five obsolete R1/R2 image/provisioning paths rather than carrying them
  forward; package notes enumerate these and retain the earlier company-baseline
  prerequisites. 34 production paths; no tests, secrets, dependencies, weights or
  JSON transport filenames. Live company rollout and PDF/OCR remain unverified.

- `R2` (superseded deployment approach): `company_docling_python_r2_2026-10-08.zip` and matching folder.
  Nine-file additive overlay; requires R1 source and its earlier baseline below.
  Apply R1 then R2 before building, without deploying R1 Serve. Direct Python
  docling-slim 2.92.0 runs in an isolated environment inside a dedicated derived
  CPU evidence-worker image. Offline layout/table/EasyOCR artifacts mount from a
  persistent host folder. R1 review, artifacts, worker queue, frontend and migration
  remain required; no earlier production files are repeated except three changed
  R1 paths (settings, preparation and worker Compose override). Includes source
  hashes, R1 prerequisite hashes, preflight, explicit model-provisioning helper
  and file-first deployment guide. Tests, dependencies, models, secrets and data
  are excluded. Company CPU wheels, image build, OCR/model loading and deployment
  are unverified; use the supplied offline runtime check before service changes.
  Local verification: 79 backend tests including six real offline office/HTML/MD
  conversions, R1/R2 preflight, and merged Compose validation passed.

- `R1`: `company_docling_primary_r1_2026-10-08.zip` and matching folder.
  First revision in this family; complete Docling change overlay for the current
  company baseline, not a cumulative repository replacement. Twenty-two production
  paths add primary Docling conversion, saved artifacts, durable preparation,
  an independent evidence worker, format-aware preview UI, an incremental migration
  and optional host-network Compose additions. Company multi-source drafts,
  promotion IDs, classifier repair, retrieval filters and CA trust are retained.
  Requires evidence-classification R5, evidence-import R1-R3, evidence-memory
  R1-R4, runtime precision/filter behavior through R15, persistent-volume R2 and
  initialized 2560 schemas (or verified equivalents). R16/R17 evaluators remain
  separate. The document processor is included because conversion needs its
  profile helpers, missing from the snapshot. No earlier Docling revisions exist.
  No Dockerfiles, main Compose replacement, tests, secrets, data, private cases or
  dependencies are packaged. Preflight, hashes and file-first deployment guide
  accompany the transfer. Company-adapted tests: 60 backend and 12 frontend passed;
  frontend build and static Compose/SQL checks passed. Nexus image/service URL is
  pending screenshots; live OCR and deployment are unverified.

### Graph chat workspace

The [November 2 handover](../archive/sessions/current-session-2026-11-02.md#current-transfer-selection-and-verification)
distinguishes current candidates from historical tests and live evidence. The
current combination is chat-continuity R1/R3 and workspace R4 on its R1/R2
baseline. Source/manifest comparisons remain mandatory; no cumulative application
bundle or confirmed live rollout is implied.

- `R4` (2026-11-02, current):
  [HTML saved-chat chooser](../transfers/company_graph_chat_workspace_r4_2026-11-02.zip)
  supersedes optional workspace R3 after the supplied screenshot still showed
  blank native options. Two frontend files replace the native select popup with
  app-rendered title buttons, blank-title fallback, keyboard/focus handling and
  scoped menu styling. Requires workspace R1/R2; chat-continuity is separate.
  Build/typecheck and 25 frontend tests pass. A fixture-backed headless Chrome
  check verified dark-theme text, keyboard/mouse session selection, Escape,
  outside closing, busy states and a 380px viewport; screenshots were inspected.
  No live company deployment or browser/OS diagnosis is claimed. Loose folder
  and verified ZIP; copy both files and rebuild/recreate only frontend.
- `R3` (2026-11-02, superseded by R4):
  [saved-chat selector visibility](../transfers/company_graph_chat_workspace_r3_2026-11-02.zip)
  was a one-stylesheet color correction requiring workspace R1/R2. The subsequent
  user screenshot still showed blank native popup rows with working selection;
  exact browser/OS cause and loaded CSS were not established. R4 replaces this
  approach with HTML choices. Other R2 CSS was preserved. No backend,
  memory or settings changes; chat-continuity R1–R3 is a separate family.
  Frontend build/typecheck and 22 tests pass; company browser acceptance remains
  pending. Verified loose transfer and ZIP; rebuild/recreate only frontend.

- `R2`: `company_graph_chat_workspace_r2_2026-10-07.zip`.
  Narrow additive overlay requiring workspace R1 and its existing AI-agent
  R1鈥揜5, evidence-classification R5 and graph-highlighting R1 prerequisites.
  Two production files stack the full-width graph above a full-width bounded
  chat panel, retaining the pinned composer and R1 controls. Inspect properties
  scrolls to the Inspector. The horizontal divider is no longer used. Preflight
  checks the exact components/graph location to catch misplaced UI files.
  Tests, backend files, settings and data are excluded. Local and isolated
  company builds/tests passed; browser checks used mocked APIs. Live deployment
  is unconfirmed; compare and copy individual paths, then rebuild only frontend.

- `R1`: `company_graph_chat_workspace_r1_2026-10-06.zip`.
  First revision in this family; narrow additive frontend overlay, not cumulative.
  Requires AI-agent orchestration R1鈥揜5, their existing evidence-first/classification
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
  placement and evidence-memory R1鈥揜4 multi-source/subject-system behavior.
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
  This frontend-only correction requires R1鈥揜3 and normalizes untyped
  evidence-source system-ID arrays before they enter React `string[]` state.

### Evidence-first routing and document-profile RAG

- Pre-series: the September 7 routing and document-profile overlays listed in
  `company-context/transfers/README.md`.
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
  It requires R5鈥揜8 and preserves the exact ranked retrieved chunks in the
  private evaluation report, while explicitly marking generation as not run in
  the retrieval-only benchmark.
- `R10` (current additive top-one document-answer extension):
  `company_evidence_rag_top1_document_answer_r10_2026-09-10.zip`.
  It requires R5鈥揜9 and replaces the retrieval-only benchmark with a single
  Rank-1 retrieval plus a configured-model, document-only answer simulation.
- `R11` (current additive evaluation compatibility repair):
  `company_evidence_rag_evaluation_compatibility_r11_2026-09-10.zip`.
  It requires R5鈥揜10, restores compatibility with callers lacking an explicit
  answer generator, and corrects the company container fixture path. It carries
  the matching test because the repair directly affects its live execution.
- `R12` (current additive compact-report extension):
  `company_evidence_rag_compact_rank1_report_r12_2026-09-14.zip`.
  It requires R5鈥揜11 and simplifies the live evaluator output to the expected
  answer, the single Rank-1 retrieved chunk and source, useful scores, and the
  generated answer. Retrieval and scoring behavior are unchanged.
- `R13` (current additive live-cases-path correction):
  `company_evidence_rag_live_cases_path_r13_2026-09-14.zip`.
  It requires R5鈥揜12 and makes the evaluator contract test load the private
  `evaluation_cases.json` instead of requiring the optional sample file.
- `R14` (current additive explicit Rank-1 diagnostics extension):
  `company_evidence_rag_explicit_rank1_diagnostics_r14_2026-09-14.zip`.
  It requires R5鈥揜13 and exposes the returned source ID plus semantic,
  lexical, and hybrid scores as top-level fields for every compact case,
  including explicit nulls when retrieval returns no Rank-1 chunk. The package
  is prepared, but live application has not been confirmed.
- `R15` (additive top-K and structured-filter extension):
  `company_evidence_rag_topk_filters_r15_2026-09-29.zip`.
  It requires R5鈥揜14, keeps Rank 1 as the only answer-generation context, and
  adds reviewed standalone retrieval queries, parameterized document type,
  lifecycle, and source-date filters, Recall@1/3/5, mean reciprocal rank, and
  a pytest-independent private benchmark runner. It is not cumulative and
  contains no tests, filled cases, reports, secrets, configuration, or data.
- `R16` (evaluator-only transfer):
  `company_evidence_rag_evaluator_only_r16_2026-09-30.zip`.
  This narrow, non-cumulative repackage requires R5鈥揜15 in the live checkout.
  It carries the R15 evaluator's three Python modules and the matching pytest
  entrypoint, explicitly requested for transfer, but no retrieval/service/API
  changes. It cannot add top-K or filter support to a pre-R15 checkout. It
  contains no private cases, reports, secrets, model settings, or data.
- `R17` (answer-coverage diagnostics transfer):
  `company_evidence_rag_answer_coverage_r17_2026-10-05.zip`.
  This narrow additive overlay requires R5-R16 (or verified equivalent merged
  state). It contains only the updated evaluator runner and new phrase-coverage
  helper, with file-first instructions, manifest, and standard-library preflight.
  It exposes per-rank full/partial/none coverage, full passage text, missing
  phrases, the first full-answer rank, and separate retrieval/generation checks.
  Retrieval, prompts, Rank-1 scoring, and stored chunks are unchanged. Tests
  remain in company_code/ and are excluded from the ZIP. No private cases,
  reports, credentials, settings, or data are included. Deployment is unconfirmed.
- `R18` (current precision and combined-coverage transfer):
  `company_evidence_rag_precision_coverage_r18_2026-10-12.zip`.
  Narrow additive overlay requiring R5-R17 or verified equivalent merged state.
  Includes only cases.py, runner.py and the new metrics.py evaluator module;
  no earlier unrelated production files are carried forward. Optional reviewed
  source/chunk judgments enable Precision@K and passage reciprocal rank. Missing
  judgments remain unscored. Combined retrieved, Rank-1 context and generated
  answer phrase coverage have explicit denominators and macro summaries by K.
  Full returned text and ranking scores remain visible. Rank-1 generation and
  pass/fail are unchanged. File-first manifest, hash/precondition preflight and
  report commands are included; tests remain outside the ZIP. No private cases,
  reports, settings, dependencies, data or deployment files are included.
  Local and company snapshot offline tests pass; live rollout is unconfirmed.

- `R19` (current retrieval-only evaluator transfer):
  `company_evidence_rag_retrieval_only_r19_2026-10-13.zip` and matching folder.
  Narrow additive overlay requiring R5鈥揜18 or verified equivalent merged state.
  Five changed evaluator modules: __init__.py, cases.py, diagnostics.py,
  metrics.py and runner.py. Report v19 removes answer generation, uses one
  search per case, retains every rank once and measures Source Hit, reviewed
  passage Precision/MRR and literal phrase coverage at supported 1/3/5 cutoffs
  plus the configured limit. Missing labels remain unscored; insufficient-
  evidence cases appear separately for inspection. No combined pass/fail or
  source MRR. Retrieval, ingestion, chat, providers and data are unchanged.
  FILES_TO_COPY.txt, README, stdlib preflight and SHA256 manifest included;
  tests/private cases/reports/settings/deployment files excluded. 58 offline
  tests pass, two private/live checks skip; preflight and ZIP bytes verified.
  Package transport uses staging outside the checkout and individual file
  comparison/copy. Live company deployment and quality remain unverified.

- `R20` (OpenSearch search and parent/child passage transfer):
  `company_evidence_opensearch_parent_chunks_r20_2026-10-14.zip` and matching
  folder. Additive, non-cumulative overlay requiring evidence R5–R19,
  AI-agent orchestration R6 and Docling R9/R10 or verified equivalents. Eleven
  production files add parent passages and backfill, OpenSearch BM25
  plus filtered vector candidate search with RRF, Postgres scope recheck and
  fallback. Company provider-neutral config, multi-source memory behavior and
  R6 operational queries are preserved. Includes one additive SQL migration,
  read-only preflight, hash manifest and staged file-first deployment README;
  no dependencies, server deployment, tests, private cases, secrets or data.
  Local focused evidence tests passed; offline company overlay was exercised.
  Live company deployment and OpenSearch quality remain unverified.

- `R21` (OpenSearch server in the main Compose file; amended October 16 before deployment):
  `company_evidence_opensearch_runtime_r21_2026-10-14.zip` and matching
  folder. This amended ZIP supersedes the earlier R21 optional-overlay ZIP,
  which the user says was not applied. Additive, non-cumulative deployment
  transfer requiring R20 and its evidence/AI-agent/Docling baseline. The
  implementation uses the stable index name `evidence-chunks-v1`. Two
  production files supply the company's complete `compose.yaml` with the
  pinned user-shown Nexus Docker-group OpenSearch server image `3.6.0`, a new
  external index-data volume, loopback HTTPS/verified-CA settings for backend
  and evidence-worker, and a private runtime-file exclusion. All six existing
  services, Docling runtime variables, four data volumes and backend Dockerfile
  are preserved. Preflight requires the live Compose baseline to match the
  snapshot before whole-file copying; otherwise R21 changes must be merged.
  README covers private password, capacity, CA extraction, backfill, comparison
  and rollback. No image, dependencies, credentials, certificates, tests or
  data are bundled; live Nexus pull and Coder startup are unverified.

- `R22` (current single-ZIP cumulative OpenSearch implementation):
  `company_evidence_opensearch_single_compose_r22_2026-10-16.zip` and matching
  folder. Incorporates all eleven R20 production paths and the two R21
  production paths, so R20/R21 do not need separate installation. Its main
  Compose file removes R21's root-`.env` override of
  `EVIDENCE_SEARCH_BACKEND`; retrieval selection now lives in private
  `backend/.env`. The user confirmed AI-agent R6 is already applied. Evidence
  R5–R19 and Docling R9/R10 (or equivalent behavior) remain prerequisites.
  The additive SQL migration, backend/worker code, Nexus OpenSearch service,
  external index volume, runtime CA mount, README, manifest, and read-only
  preflight are included. No secrets, dependencies, image, tests or data are
  bundled. The user reports that the OpenSearch image builds on the company
  machine, and later logs show its node reaching green. The captured chat used
  long-term memory without `searchUploadedEvidence`; effective backend
  environment, CA trust, `evidence-chunks-v1` population,
  backfill/reingestion, and retrieval quality remain unverified.

- `R23` (additive shared knowledge search):
  `company_shared_knowledge_search_r23_2026-10-19.zip` and matching folder.
  Requires evidence R5–R19 and R22 (which incorporates R20/R21), AI-agent
  R1–R6, and Docling R9/R10 or equivalent merged state. Nineteen production
  Python paths add an active-memory OpenSearch projection, Postgres-checked
  shared document/memory search and API, and a backend-required chat tool for
  documented/historical questions. R23 is not cumulative, changes no schema or
  volumes, and preserves the R22 company evidence baseline and R6 agent source.
  Summary drafts remain unpersisted until explicit promotion. Offline syntax
  checks passed; live deployment, index population, and pytest remain unverified.

- `R24` (additive shared-search import and worker hotfix):
  `company_shared_knowledge_search_hotfix_r24_2026-10-19.zip` and matching
  folder. Requires R23 and its earlier prerequisites; it is not cumulative.
  The two production paths make the evidence package export lazy to break the
  memory-backfill import cycle and add OpenSearch settings plus the CA-file
  mount to `memory-worker` in the R22-based Compose file. The user-provided
  live traceback proves the import cycle; the R22 Compose baseline proves the
  worker configuration gap. Compare and merge newer live Compose edits before
  copying. No source data, tests, secrets, migrations, or volumes are included.
  Offline syntax/integrity checks passed; live rollout remains unverified.

- `R25` (document-retrieval answer-hit evaluator):
  `company_evidence_rag_answer_hit_r25_2026-10-20.zip` and matching folder.
  Narrow, non-cumulative overlay requiring R5–R19, R22 (incorporating R20/R21),
  R23/R24 and their AI-agent/Docling prerequisites, or verified equivalent
  merged state. Four changed evaluator modules plus one new evaluator adapter
  add report v20, Answer Hit at supported 1/3/5/10 cutoffs, first complete-answer
  prefix rank, answer reciprocal rank, ID hits and backend/fallback/latency
  diagnostics. Maximum ten; default five. Keeps document-only search, existing
  ranking/filters and stricter company validation, with no text-client or
  ingestion-client construction. No app service, provider, configuration,
  Compose, schema, data or index change. Tests stay in company_code outside the
  ZIP. FILES_TO_COPY.txt, package/baseline hashes, stdlib preflight and staged
  file-first instructions are included. 50 focused tests pass, two private/live
  checks skip. Preparation does not establish live deployment or accuracy.

- `R26` (compact early-stop retrieval report):
  `company_evidence_rag_compact_report_r26_2026-10-21.zip` and matching folder.
  Three-file additive, non-cumulative overlay requiring R25 and its earlier
  prerequisites. Report v21 defaults to one top-ten search and compact results:
  a hit reports its first complete-answer rank; a miss reports checked ranks
  and missing phrases. Checks stop at the first complete phrase hit. No search
  retries, backend ranking changes, or additional model calls. Verbose mode
  retains full metrics/passages. A configured report path now suppresses console
  report output while errors go to stderr. Local tests: 56 passed, two skipped;
  company tests: 62 passed, two skipped. Tests stay outside the ZIP. Package
  includes FILES_TO_COPY.txt, baseline/package hashes and stdlib preflight.
  No live company deployment or accuracy result is established; R25 is retained.

- `R27` (optional AI precision and compact quality scores):
  `company_evidence_rag_ai_judge_r27_2026-10-22.zip` and matching loose folder.
  Ten-file additive, non-cumulative overlay requiring R26/R25 and their earlier
  evidence R5–R19, R22 (incorporating R20/R21), R23/R24, AI-agent R1–R6 and
  Docling R9/R10 baseline, or verified equivalent merged state. Report v22 adds
  coverage, answer MRR and separate human-reviewed/optional AI precision.
  The opt-in judge uses the existing configured verifier, batches of five,
  strict identity/quote validation and private cache/detail sidecars. Cases
  remain unchanged. One bounded search and compact hit ranks are retained.
  The company text-client file adds an evaluation JSON purpose and per-instance
  quiet logging; provider routing/settings remain unchanged. No tests, private
  data, dependencies, configuration, deployment files or JSON members packaged.
  Includes FILES_TO_COPY.txt, baseline/integrity hashes, stdlib preflight and
  staged compare/copy/rebuild instructions. Local: 101 passed; company: 107
  passed; two private/live checks skip in each. Earlier archives are unchanged.
  Live provider quality and company rollout remain unverified.

- `R28` (compact label-only AI relevance judging):
  `company_evidence_rag_compact_judge_r28_2026-10-22.zip` and matching folder.
  Two-file additive, non-cumulative overlay requiring R27 and its entire
  R26/R25, evidence R5–R19, R22 (incorporating R20/R21), R23/R24, AI-agent
  R1–R6 and Docling R9/R10 baseline, or verified equivalent merged state.
  Removes the evaluator's hardcoded output budget so the existing company
  client applies the configured verifier limit. Keeps five-passage batches
  and top-ten precision, with short batch IDs and labels only, no reasons or
  quotes. New rubric keys retain but isolate old cached judgments. Known
  truncation is recorded as output_truncated. Cases, human/deterministic
  metrics and report v22 remain compatible. Only relevance contract/service
  are deployed; no model/client/configuration/dependency change is packaged.
  Includes FILES_TO_COPY.txt, baseline/integrity hashes, stdlib preflight,
  staged compare/copy/rebuild instructions and a one-case smoke command.
  110 local and 116 company tests pass; two private/live checks skip in each.
  Tests and private data remain outside the ZIP. Earlier archives are unchanged.
  User logs establish a prior R27 truncation; R28 live success is unverified.

- `R29` (ingestion and retrieval content quality, 2026-10-22):
  [loose transfer](../transfers/company_evidence_content_quality_r29_2026-10-22/README.md)
  and matching ZIP. Five production files add body-aware structural filtering,
  query-sensitive date/time filtering, conservative duplicate suppression,
  grouped Docling prose, recovery of conventional plain report headings,
  complete element provenance, sentence-aware splitting and whole-word overlap.
  Normalizer version 2 changes new preparation fingerprints. Company Python/HTTP
  converter selection/options remain; packaged retrieval extends R23 rather
  than the snapshot's older Postgres-only implementation. Additive and not
  cumulative: requires evidence R5–R19, R22 (R20/R21), R23/R24, AI-agent R1–R6,
  Docling R9/R10 or equivalent merged behavior. R25–R28 evaluator files are
  preserved and not incorporated; use them for comparison. No schema/index,
  dependency, model or automatic data mutation. Tests remain outside transfer;
  see its VERIFICATION.txt for counts and skipped live checks. Existing-source
  reuse and controlled reprocessing limits are explicit. Not deployed live.

- `R30` (stored-document RAG refresh command, 2026-10-27):
  [loose transfer](../transfers/company_evidence_rag_refresh_r30_2026-10-27/README.md)
  and matching ZIP. Eight new production modules add `python -m app.rag_refresh`
  with read-only default/dry-run, explicit apply, scoped source selection and
  document projection-only repair. Additive, not cumulative: requires R29 plus
  evidence R5–R19, R22 (R20/R21), R23/R24, AI-agent R1–R6 and Docling R9/R10,
  or equivalent merged code. R25–R28 evaluator remains separate. No earlier
  production files are recopied. Source metadata checkpoints, private raw/vector
  caches, transactional chunk replacement and strict pending-projection retries
  avoid database clearing and manual uploads. Source IDs/associations and exact
  unchanged chunk citations remain; ambiguous selected sections and referenced
  changed chunks are blocked. No vector schema migration, automatic citation
  remap, memory-index reset or container restart is performed by the command.
  Source installation needs the shared backend rebuild/recreation. Tests remain
  outside the package; no live company database, converter or search test was run.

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
  This narrow additive overlay requires R1鈥揜3. It lets simple chat and agent
  questions receive concise answers while preserving detailed reports for
  complex investigations. Recommended Next Steps may suggest a previously
  successful fix, such as a restart, when supported by retrieved history;
  suggestions remain conditional and evidence-grounded. It contains three
  production files, file-first copy instructions, a manifest, and preflight;
  no tests, settings, `.env`, secrets, certificates, migrations, frontend
  files, data, or deployment changes.
- `R5` (required prior overlay):
  `company_ai_agent_tool_orchestration_r5_2026-10-05.zip`.
  This additive, non-cumulative browser-chat and routing overlay requires
  AI-agent R1鈥揜4 and the existing evidence-first R5 baseline required by R2.
  It favors one-line answers, presents detailed browser replies as Overview,
  Systems/relationships, and Recommendations, hides browser verifier metadata,
  and preserves confident model routes with deterministic low-confidence
  fallback. It preserves company classifier retries and adds the missing
  question-shape policy method required by routing. Its eight production files
  exclude clients, settings, workflow/service replacements, tests, private data,
  credentials, migrations, and deployment configuration.

- `R6` (current additive):
  `company_ai_agent_tool_orchestration_r6_2026-10-13.zip` and matching folder.
  Non-cumulative; requires AI-agent R1–R5 and the current company evidence/Docling
  baseline. Contains 24 production files for capability discovery, structured
  operational queries and aggregation, cited passage expansion, model-selected
  source composition and completeness verification. Preserves company JSON
  parsing, diagnostics, provider-neutral clients and R5 presentation/routing.
  No tests, frontend, settings, migrations, dependencies or secrets are packaged.
  74 focused tests passed on a temporary company overlay with R5 prerequisites;
  no live company deployment or model/database verification performed. The
  transport ZIP was recreated under the same R6 name after duplicate ZIP cleanup,
  with MANIFEST.txt replacing MANIFEST.json; production files are unchanged.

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

### Company handover and environment examples

- `R2` (current cumulative handbook/operator bundle, 2026-11-02):
  Known formatting defect: preserved CRLF in shell wrappers and Docling
  requirements. Exact LF/CRLF requirements hashes reproduce the reported lock
  mismatch; normalize formatting and retain the dependency lock. See
  [November 2 evidence](../archive/sessions/current-session-2026-11-02.md). Original artifacts remain
  unchanged; byte integrity did not verify Linux usability or live recovery.
  `company_handover_env_examples_r2_2026-11-02.zip` and matching loose folder.
  Supersedes/incorporates R1 documentation and templates; includes the current
  handover, scoped company agent guides, operator scripts and consolidated
  migrations. Carries forward Docling R11 operator changes and requires R9/R10
  compatible infrastructure; application R30/backfill code remains a separate
  prerequisite. Exact 92-path inventory, SHA256 hashes and staged file comparison
  and copying instructions included. README identifies six old paths to retire
  only after live comparison/merge. No tests, secrets, JSON members or automatic
  SQL/data operations. Local ZIP integrity verified; live installation unverified.

- `R1` (new independent documentation/template family, 2026-10-20):
  `company_handover_env_examples_r1_2026-10-20.zip` and matching loose folder.
  Includes the complete current `handover/`, the existing company-specific
  `AGENTS.md` at repository root, and placeholder-only root/backend/frontend/SQL
  and generated-Docling-reference environment examples. No prior revisions in
  this family are incorporated or required; this is not a cumulative application
  release and contains no production application code or earlier runtime fixes.
  The setup describes the R22/R23/R24 and Docling R9/R10 context; compatible live
  source/private infrastructure remains required to run those features.
  `COPY_TO_REPO/`, an exact `FILES_TO_COPY.txt`, SHA256 manifest, read-only preflight
  and staged compare/copy instructions are included. Documentation and examples
  are explicitly requested deployment paths. No private env files, certificates,
  tests, JSON members, credentials, data or model weights are packaged. Applying
  docs/examples alone needs no service rebuild/restart. Live deployment is not
  performed by this handover packaging task.

## Historical material

The remaining archives in `company-context/transfers/` predate this ledger or are
independent migration/evaluation packages. Read their archive README and the
transfer guide before selecting them; do not assign them a new R number
retroactively.
