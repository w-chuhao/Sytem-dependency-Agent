# Company code reference — snapshot updated 2026-10-13

R31 installation preference recorded November 2: extract outside the checkout,
then manually copy/merge only its nine listed paths. Follow the
[operator runbook](../handover/future-changes.md#r31-manual-file-copy-update).
Preserve existing scripts/private Docling runtime.env and R30 app.rag_refresh;
R31 does not bundle them. This guidance does not refresh the older source snapshot
or establish successful deployment.

November 2 runtime context: user output confirms three failed document refreshes
and a stopped host Docling converter. Exact hashes identify CRLF requirements
as the saved-lock mismatch; Python 3.12.11, architecture and OS match. See the
[incident and safe repair](../docs/company-context/current-session-2026-11-02.md).
Successful recovery is not yet confirmed; this does not refresh the snapshot.

October 29 V3 candidate: source-backed document subtype/field review, FAQ and
procedure representations, and R30 review invalidation are prepared in the
[R31 transfer](../output/transfers/company_evidence_document_review_r31_2026-10-29/README.md).
The transfer service/repository use the reconstructed newer R23 baseline;
this older snapshot retains its existing service/repository baseline with
focused V3 edits. Deploy the compared R31 paths rather than replacing live
OpenSearch source with the older snapshot. Local regressions and reconstructed
company tests pass; company installation/model acceptance remain pending.

October 28 graph reachability R1 candidate: affected/root-cause queries now use
one bounded edge snapshot plus cycle-safe breadth-first traversal, preserving
propagation rules and minimum positive hop counts. A 15-second Neo4j query
timeout and explicit edge budget prevent unbounded path work. The
[narrow three-file transfer](../output/transfers/company_graph_reachability_r1_2026-10-28/README.md)
has 25 passing offline tests. Live output confirmed a traversal lasting over
three hours on 70 systems/95 edges; deployment and live fix verification are
still pending. Cycles/path multiplicity are plausible but unconfirmed; the
[October 28 incident handover](../docs/company-context/current-session-2026-10-28.md)
records the transaction and direct-endpoint evidence. This targeted candidate
is not a full live source refresh.

October 28 R11 candidate: operator migration scripts are grouped under
`backend/migrations/`, and the retained-store setup imports its ordered SQL
plan there. The [narrow R11 transfer](../output/transfers/company_docling_operator_migrations_r11_2026-10-28/README.md)
requires the Docling R9/R10 baseline and gives conditional old-path cleanup
instructions. This local candidate is not a live checkout refresh or rollout.

October 27 R30 candidate: eight new operator-refresh modules are available in
the [R30 transfer](../output/transfers/company_evidence_rag_refresh_r30_2026-10-27/README.md).
They require the R29/R22–R24 company application baseline; this older snapshot
is not itself a runnable replacement for that merged baseline. The command
refreshes stored active documents without another upload, tracks processing
versions, retries pending search projection and offers projection-only repair.
It blocks ambiguous reviewed sections and changed chunks with durable memory
references. Tests stay outside the transfer; no live data or deployment changed.

October 22 R29 candidate: shared content-quality policy, document splitter,
Docling normalizer and company preparation were updated and tested. The company
preparation retains Docling R9's converter selection and option fingerprints.
The snapshot's Postgres retrieval receives equivalent filtering/deduplication;
the deployable [R29 transfer](../output/transfers/company_evidence_content_quality_r29_2026-10-22/README.md)
instead contains the R23-based OpenSearch retrieval tested against a reconstructed
R22–R28 company overlay. Do not deploy the older snapshot retrieval over live
OpenSearch code. This remains a targeted candidate update, not a live snapshot
refresh. Tests stay outside the transfer. Existing sources are not reprocessed.

Session context: [October 22 handover](../docs/company-context/current-session-2026-10-22.md)
records the user-supplied company truncation, final R28 token-saving choice,
offline tests and outstanding live smoke check. The shared backend image must
be rebuilt and backend/both workers recreated after merging the two R28 files.
No company rebuild, cleanup or R28 live success has been confirmed.

October 22 R28 follow-up: the evaluator now uses compact label-only judgments
with short batch IDs, five passages per call, and no hardcoded output-token
limit. The existing company text client inherits its configured verifier budget.
The new `passage-relevance-v2-labels` rubric keeps old cache entries separate.
Known truncation is recorded as `output_truncated`. Human/deterministic metrics
and private cases are unchanged. 116 company tests pass; two private/live
checks skip. Only two evaluator production files change; this is not a full
snapshot refresh or live rollout. See the additive
[R28 transfer](../output/transfers/company_evidence_rag_compact_judge_r28_2026-10-22/README.md)
requiring R27 and its baseline.

October 22 evaluator preparation: report v22 adds compact coverage, answer MRR
and separate human-reviewed/optional AI-estimated precision. The opt-in judge
uses the configured verifier through the existing provider-neutral client,
with validated quotes, batches of five and private cache/detail sidecars.
Cases remain compatible. 107 tests pass; two private/live checks skip.
Only targeted evaluator code/tests/guide and text-client quiet/JSON-purpose
support were updated. The [R27 transfer](../output/transfers/company_evidence_rag_ai_judge_r27_2026-10-22/README.md)
requires R26/R25; no live deployment or measured AI quality is claimed.

October 21 evaluator preparation: report v21 now defaults to compact output
and a single top-ten search. It stops phrase checks at the first complete hit,
reports the hit rank, and reports checked ranks/missing phrases for misses.
Detailed metrics/passages remain available with EVIDENCE_RAG_EVALUATION_VERBOSE=1.
Configured report-file output is silent except execution errors on stderr.
62 focused company tests pass, two private/live checks skip. Only the targeted
evaluator source/tests/guide were updated, not the live source snapshot or
retrieval algorithm. The [R26 transfer](../output/transfers/company_evidence_rag_compact_report_r26_2026-10-21/README.md)
requires R25; the R25 ZIP is unchanged. Live rollout remains unverified.

October 20 evaluator preparation: the document-only evaluator now produces
report v20 with Answer Hit at available 1/3/5/10 cutoffs, first complete-answer
prefix rank, answer reciprocal rank, reviewed relevance metrics and operational
diagnostics. Default five, maximum ten. Its company adapter preserves the R19
retrieval-only factory and uses existing OpenSearch retrieval without text or
ingestion clients. Stricter company case validation is retained. Only evaluator
source/tests/guide were updated; this is not a live source refresh. 50 focused
tests pass, two private/live checks skip. The narrow R25 transfer is
[available here](../output/transfers/company_evidence_rag_answer_hit_r25_2026-10-20/README.md).
Live deployment and live retrieval quality remain unverified. The v19 sections
below describe historical prepared state.

October 20 runtime update: user-supplied chat diagnostics now confirm one
successful shared search through OpenSearch for both documents and active
memories, with no fallback. This supersedes the earlier retrieval uncertainty
below; it does not establish complete corpus counts or exact R24 file/worker
deployment. See [the October 20 handover](../docs/company-context/current-session-2026-10-20.md).
The source snapshot has not been refreshed from live.

The local [AGENTS.md](AGENTS.md) was rewritten for installation as root guidance
in the company checkout. The user requested local review before this session's
packaging. This context refresh creates no ZIP or deployment; separately recorded
handover artifacts keep their own provenance and review status.

October 20 preparation: the CSV import preview now has five-row, issue-first
pagination with retained row edits and original CSV row numbers/apply order.
Only ImportPreview.tsx, its focused pagination helper and its dedicated stylesheet
are production changes; focused tests are retained here but excluded from the
independent R1 transfer. See
[the transfer README](../output/transfers/company_csv_import_preview_pagination_r1_2026-10-20/README.md).
The three production files match the locally verified implementation. This is a
targeted preparation update, not a refresh from or deployment to the live company
checkout. Existing evidence import and graph/chat changes remain separate.

October 19 preparation: shared document-and-active-memory search R23 is
available under `output/transfers/company_shared_knowledge_search_r23_2026-10-19`.
An R24 hotfix for the live memory-backfill import cycle and the missing
`memory-worker` OpenSearch settings is available under
`output/transfers/company_shared_knowledge_search_hotfix_r24_2026-10-19`.
It is an additive overlay on evidence R22 and AI-agent R6. This snapshot has
not been refreshed from the live company checkout. Later user logs show R23
paths running in backend and its memory backfill failing on an import cycle;
they do not establish that the full R23 rollout, R24 hotfix, or either index
backfill completed. Compare transfer files with the live checkout before
applying them. See the [October 19 handover](../docs/company-context/current-session-2026-10-19.md)
and [backfill runbook](../docs/app/opensearch-trial.md#backfill-reingestion-and-postgres-repair).

October 19 handover: live logs show the OpenSearch node reaching green, but the
captured chat used long-term memory and never called `searchUploadedEvidence`.
No `evidence-chunks-v1` ingestion or retrieval is proven by those logs. The
snapshot itself has not been refreshed. See
[the current runtime handover](../docs/company-context/current-session-2026-10-19.md).

October 16 handover: evidence R22 is the current cumulative OpenSearch transfer,
and OpenSearch is now the selected primary uploaded-evidence search path. The
user reports that the server image was eventually built after an initial
disk-space failure. The last health request at that checkpoint could not
connect; a later October 19 chat request returned HTTP 200. Effective `.env`
replacement, CA mounting, evidence-index population, and live OpenSearch
retrieval are still unverified. This source snapshot has not been
refreshed from the live checkout. See
[the dated rollout handover](../docs/company-context/current-session-2026-10-16.md).

October 14 handover: the user reports a live R19 retrieval-only result and an
unresolved blank app-chat response after a memory-first tool trace. See the
[dated diagnosis](docs/company-context/current-session-2026-10-14.md) before
attributing the behavior to retrieval, Docling, container freshness, or the
browser. The company snapshot has not been refreshed from the live checkout.

## October 13 retrieval-only evaluator — report v19

The company evaluator now searches once per case and displays every returned
passage without constructing answer-generation clients. It measures Source
Hit, reviewed passage Precision/MRR, and diagnostic literal phrase coverage at
supported cutoffs 1/3/5 plus the configured limit. Missing passage labels remain
unscored. Insufficient-evidence cases have a separate inspection group and do
not enter metric averages. Scores and passages appear once; generated answers,
combined pass/fail, and redundant Rank-1 fields are removed. Existing private
case files and report environment variables remain supported. Retrieval,
ingestion, and live chat are unchanged. See the
[evaluator guide](backend/app/evaluation_test/evidence_rag/README.md).
Focused offline verification: 58 tests pass; two private/live checks skip.
This is a local company-source update, not confirmation of deployment. Historical
R18 transfers remain unchanged. The narrow additive R19 package is
[available here](../output/transfers/company_evidence_rag_retrieval_only_r19_2026-10-13/README.md);
it requires R5–R18 or equivalent merged state and deploys only five evaluator
modules. Package hashes/preflight pass; live deployment remains unconfirmed.

## October 12 evidence-RAG evaluator metrics — R18

The snapshot now includes optional reviewed passage Precision@K, combined
retrieved phrase coverage, Rank-1 context phrase coverage, generated-answer
phrase coverage and passage reciprocal rank. Saved JSON and console retain
all retrieved passages and ranking scores. Missing relevance labels stay
unscored; coverage is literal matching, not semantic correctness. Rank-1
generation and strict pass/fail remain unchanged. The narrow three-file R18
transfer requires the existing R5-R17 baseline and uses the same private-report
command. Focused tests remain here, outside the ZIP. Company rollout and live
accuracy are unconfirmed. See the root transfer ledger and package README.

## October 12 chat persistence correction — session JSON R1

A subsequent live graph-chat traceback failed in append_event because a nested
UUID reached Jsonb's default encoder. The session repository now supplies a
per-value dumper for UUID/date values, also covering initial/updated session
state. Native SQL UUIDs, global adapters, data and schema remain unchanged.
Original failure reproduced; 18 focused tests pass. The independent one-file
session JSON R1 package needs a shared backend rebuild and recreation of all
three consumers. It does not supersede the separate Docling R10 SQL correction.
Company deployment and any earlier reason for agent fallback remain unverified.

## October 12 correction — Docling R10 after R9

The user confirmed the retained Postgres volume contains `18/docker/PG_VERSION`
with value `18`. R7–R9's PG16 replacement assumption was wrong; its Nexus base
tag returned `manifest unknown` and prevented creating the local Postgres image.
R10 changes only the SQL Dockerfile/entrypoint to the Nexus-listed
`0.8.6-pg18-bookworm` and existing versioned cluster selection. Missing, ambiguous
or non-18 stores stop before initialization. No volume/schema/password changes.
Use R9 for the full baseline, then the two-file additive R10 correction.
Twelve synthetic shell cases pass; actual Nexus pull, extension compatibility
and database/app startup remain unverified. See
[October 12 handover](../docs/company-context/current-session-2026-10-12.md).
The following October 9 sections describe earlier preparation state.

## Current compiled handoff — Docling R9

The user discovered that earlier files were copied into the wrong folder and
explicitly requested a FULL compiled package of all today's Docling changes.
`company_docling_full_latest_r9_2026-10-09.zip` and its loose folder contain
50 latest production paths: all R6 app/frontend/backend/schema/runtime/Neo4j
files plus R7 SQL context and R8 retained-volume corrections. No earlier Docling
ZIP must be copied first. This is an overlay onto the correct existing company
app, not a complete repository or confirmation of deployment.

The R8 operating behavior is unchanged: one Compose file, temporary host Docling,
same four retained volumes, explicit --clear-databases for app records/graph,
uploads and passwords retained, and no volume-deleting --reset-project option.
README starts with verifying the actual checkout path before copying; private
env files, company Dockerfiles/manifests and certificates remain prerequisites.
No tests, JSON transport filenames, credentials, model weights or installed
dependencies are bundled. Original SQL Dockerfile remains unrecovered.

The latest request overrides the preceding NEW FILES ONLY preference for this
one compilation. Future transfer scope should follow the user's then-current
request. R1–R8 artifacts remain preserved. Exact 50-path revision union, current
source agreement, provider-neutral scan, frontend overlay typecheck/build and
archive hashes are locally verified; unchanged R8's 21 mocked tests/six Linux
cluster cases carry forward. Company copy/build/clearing/migration remains pending.


## Current progress — October 9, 2026

The operating behavior was finalized in **Docling R8**; its six-file additive
transfer required R6 app source plus R7 SQL context. The current **R9 cumulative
compilation** includes all of these files and does not require copying prior ZIPs. R6 is the cumulative app
baseline; its volume-deleting reset is superseded, and must not be run.

The user plans to manually remove project containers/images to free space, keep
all four named volumes and the existing database credentials, then rebuild and
clear application SQL records and the Neo4j graph. This has **not been reported
executed**. Uploaded files remain; clearing SQL makes old files unreferenced.
No volume deletion, replacement-volume creation or automatic re-ingestion is
part of the current setup. The original SQL Dockerfile was not recovered; the
R7/R8 replacement and its company Nexus image availability remain unverified live.

Docling is a host process under `/tmp`, accessed at `127.0.0.1:5001`; it is not
a Compose container. One combined `compose.yaml` owns the six app/database/worker
services. `compose.docling.yaml` is superseded. Restoring Docling after `/tmp`
loss is separate from rebuilding images or explicitly clearing database records.

Confirmed on company Coder: the earlier Torch/Docling diagnostic converts
MD/HTML/DOCX, and the user reports the extensionless `../api/aiApi` import works.
Locally: 21 mocked setup/clearing/deployment tests, six Linux existing-cluster
checks, Compose contracts and R8 ZIP hashes pass. Earlier frontend builds/tests
and basic conversion checks are recorded below. Company R8 copying, image build,
store/password checks, clearing, migrations and end-to-end ingestion are pending;
PDF/OCR remains unverified and requires approved weights.

Base provenance: user-designated September 1 snapshot plus targeted candidate
changes; this is not a fresh copy of the live company checkout. Read
[the current handover](../docs/company-context/current-session-2026-10-09.md)
and [transfer ledger](../docs/company-context/transfer-revisions.md) first.
The sections below preserve revision history; older commands are not current
instructions. No secrets or installed dependencies were mirrored.



## Historical R6 — single Compose and superseded fresh reset

October 9 Docling R6 was the cumulative baseline handoff (apply R8 corrections):
`company_docling_temporary_full_r6_2026-10-09.zip` and matching loose folder,
with 44 production paths. It incorporates R1–R5 except the separate Docling
Compose override, whose worker/environment changes are now in compose.yaml.
Copy the production files into the existing company repository; retain private
configuration, certificates, Dockerfiles and the whole live infra/sql directory.
At R6 preparation the SQL context was absent; R7/R8 later reconstructed it.

fresh-setup.sh --check is read-only. The explicit --reset-project option removes
only this project's six containers, captured image IDs and four exact volumes,
destroying the project graph/memory/session/upload data without an automatic
backup. It refuses unexpected mounts and unrelated image/volume users. It then
builds the images, bootstraps fresh Neo4j interactively, applies complete memory
and evidence schemas followed by the Docling migration, and starts/checks the app.
Setup progress permits retrying unfinished initialization without another reset.
Existing company Neo4j bootstrap files and two complete SQL schemas are included
because fresh volumes cannot use only the upgrade helper.

Ordinary frontend/backend updates now use docker compose with compose.yaml alone.
Restoring /tmp uses docling-runtime.sh start, then compose up if containers need
starting; it does not reset volumes. The converter remains a host process.
The existing low-space app deployment helper also uses the single Compose file.
README gives replacement paths, retained prerequisites, reset/install, code
updates, restart recovery and limitations. A separate README copy is beside the ZIP.
Seventeen mocked deployment/setup tests, single-file Compose config, Python/shell
syntax and archive hashes pass locally. Application source is unchanged from R5;
its frontend and conversion validation carries forward. No live company reset,
Nexus installation, image build, Neo4j password bootstrap or SQL execution occurred.
R1–R5 historical artifacts remain unchanged.


October 9 Docling R5: the current cumulative transfer is
`company_docling_temporary_full_r5_2026-10-09.zip` (36 production paths).
For the user's full persistent store, copy its files into the existing checkout
and run `bash scripts/company/docling-deploy.sh --reclaim-app-images` there.
This explicitly takes the app offline, records and removes only current app
containers/images, retains database containers/images and all named volumes,
backs up Postgres, builds replacements and applies the additive migration.
Interrupted cleanup resumes with the same command. Old app images are unavailable
for rollback, and data, backup and replacement images still need to fit.
`bash scripts/company/compose.sh ...` supplies both configuration files for future
operations. The hook now uses the extensionless API import confirmed by the user.
Ten mocked deployment checks cover deletion scope, database protection, unrelated
image users, volume mismatch, interrupted cleanup, backups and operation order.
Frontend typecheck/build, shell syntax and ZIP checksums are locally verified.
Live company deployment remains unverified. R1-R4 artifacts are preserved.


October 9 Docling R4 transfer repair: use
`company_docling_temporary_full_r4_2026-10-09.zip` for the cumulative handoff.
It adds the existing `frontend/src/api/aiApi.ts` omitted from R3, supplying
`getMemoryJob` for the updated evidence-import hook. Users who already copied
R3 need only merge that API file and rebuild frontend. Runtime/backend behavior
is unchanged. The older-API failure was reproduced, and the R4 overlay passes
frontend typecheck, build and 12 tests.

October 9 Docling R3 candidate: the cumulative transfer is now
`company_docling_temporary_full_r3_2026-10-09.zip`. Copy its `COPY_TO_REPO`
contents into the existing checkout, then run `bash scripts/company/docling-deploy.sh`.
The normal app image is shared by backend and both workers; Docling/Torch run in
a separate host `/tmp` environment behind an authenticated loopback HTTP adapter.
Persistent settings, dependency records, uploads and databases stay in home.
R3 includes the required R1/R2 production files and supersedes their heavyweight
worker-image/service setup. PDF/OCR weights and live company deployment remain
unverified. See the [October 9 implementation handover](../docs/company-context/current-session-2026-10-09.md).

October 8 Docling R2 candidate update: direct Python conversion now replaces the
Docling Serve requirement for the company trial. A dedicated derived worker image
installs docling-slim 2.92.0 and CPU dependencies in /opt/docling; local layout,
table and EasyOCR artifacts mount read-only. Conversion runs in a bounded child
process with downloads/remote inference disabled. Qwen, Postgres, saved artifacts,
review/confirmation and company multi-source contracts remain in place. R2 is a
nine-file additive overlay requiring R1 source before building, not a standalone
transfer. See company_docling_python_r2_2026-10-08.zip and its deployment guide.
The screenshots show a PyPI wheel, not a service image. Nexus dependency coverage,
CPU image build, model loading/OCR and live company deployment remain unverified.
The R1 paragraph below is historical; its pending Serve URL is superseded by R2.


R2 verification completed: 79 backend tests passed, including six real offline
DOCX/PPTX/HTML/HTM/MD/Markdown conversions. Preflight passed before and after the
R2 overlay; merged Compose validated with placeholder settings. No frontend files
changed in R2. Tests remain in company_code/backend/tests and outside the ZIP.

October 8 Docling R1 candidate update: the snapshot now includes the company
adaptation of local v6 primary conversion, saved conversion artifacts, durable
preview preparation, an independent evidence worker, additional document formats
and the incremental preparation migration. Multi-source drafts/promotions,
classification repair, retrieval filters and company CA trust are preserved.
The processor now supplies the profile helpers required by conversion. Two new
Compose files merge with the existing host-network deployment; Dockerfiles,
main Compose, model clients and private configuration are not replaced. The
matching `company_docling_primary_r1_2026-10-08.zip` contains 22 production files
and a deployment guide; tests remain here outside the ZIP. Company-adapted
verification passed 60 backend tests, 12 frontend tests, frontend build, preflight
and static SQL/Compose checks. Three obsolete memory-test fixtures were corrected
after reproducing their failures on the unchanged snapshot. The internal Docling
image/service URL remains pending screenshots. This is a preparation candidate,
not a confirmed company deployment or live OCR result. See the October 8 handover.

October 7 graph-chat workspace R2 candidate update: GraphWorkspace.tsx and
graph-workspace.css now stack the full-width graph above a full-width bounded
chat panel. Existing tabs, sessions, pinned input, tool details and graph
actions remain; Inspect properties scrolls to Inspector. The new narrow R2 ZIP
requires workspace R1 and its existing prerequisites. The unused R1 resizing
helper may remain in the company reference and live checkout. Local and
isolated company build/tests passed; browser verification used mocked APIs.
This is a preparation candidate, not a deployment confirmation.

October 6 graph-chat workspace R1 candidate update: twelve frontend files add
resizable graph/chat panels, pinned input, Chat/Inspector tabs, session dropdown,
collapsed tool details, responsive stacking and graph-listener reconnection
after navigation. The company reference also now retains the two documented
AI-agent R5 result/explanation helpers from their historical transfer; they are
prerequisites and excluded from the new narrow ZIP. The transfer is
`company_graph_chat_workspace_r1_2026-10-06.zip`, requiring AI-agent R1–R5,
their evidence-first/classification R5 baseline and graph-highlighting R1 or
equivalent merged behavior. Evidence-import R3 remains separate and its company
multi-source contracts are preserved. Isolated company frontend build and all
11 tests passed. This is source preparation, not confirmed live deployment.

October 6 evidence-import frontend R3 candidate update: the import panel now
uses compact paginated section summaries, a deduplicated systems overview,
one-section editing and additive bulk system assignment. Memory promotion is
collapsed below review. The company-specific multi-source draft/promotion
contracts, subject-system normalization and separate operation statuses are
preserved. Four production files are packaged in
`company_evidence_compact_review_ui_r3_2026-10-06.zip`; focused review-model
tests remain in this snapshot but are excluded from the ZIP. This additive
transfer requires evidence-import R1/R2, evidence-memory R1–R4 and
evidence-classification R5 (or verified equivalent behavior). The live company
checkout has not been accessed or deployed.

October 5 evidence-RAG R17 candidate update: the evaluator runner now reports
expected-phrase coverage for every rank, full passage text, the first rank with
all phrases, and separate retrieval/generation checks. It imports a new pure
diagnostics helper. Scoring and Rank-1 generation are unchanged; no re-ingestion
is required. The snapshot also retains updated regression tests and evaluator
documentation, which are excluded from the narrow R17 ZIP. The additive transfer
requires the existing R5-R16 baseline; live deployment is not confirmed.

September 29 evidence-RAG R15 candidate update: the snapshot now preserves
Rank-1-only document answer generation while measuring top-K source ranking,
uses reviewed standalone queries for conversational cases, and supports
parameterized document type, lifecycle, and source-date filters. A new private
runner works without pytest. The additive transfer is
`company_evidence_rag_topk_filters_r15_2026-09-29.zip`; live company deployment
has not been confirmed.

September 28 graph failure-highlighting R1 candidate update: the graph now
assigns the investigated failed system an explicit `down` visualization state,
renders it in strong red, and renders affected systems or possible upstream
root causes in amber. The source-only transfer is
`company_graph_failure_highlighting_r1_2026-09-28.zip`; live company deployment
has not been confirmed.

September 28 persistent-storage R2 candidate update: the exact external
Podman volume names remain unchanged, but fresh Neo4j initialization no longer
calls `neo4j-admin dbms set-initial-password`. That launcher was confirmed to
fail because rootless Podman hides the Java process command used by Neo4j's
bootloader. A one-time direct-server/Cypher-Shell bootstrap now initializes a
fresh volume, while the normal entrypoint refuses an uninitialized store with
an explicit instruction. The cumulative transfer is
`company_persistent_database_volumes_auth_r2_2026-09-28.zip`; deployment on
the live Coder machine is not yet confirmed.

September 15 AI-agent R3 candidate update: the tool-orchestration improvements
now preserve the exact established graph-chat presentation. The narrative
`answer` remains under the frontend's Summary label, structured `data` remains
under Results, and `aiExplanation` retains Impact Analysis Summary, Key
Observations, and Recommended Next Steps. `AI_AGENT` improves registered-tool
selection and evidence collection without redefining the final answer style.
The verifier can correct the summary or explanation independently. This is
source/test preparation only; no deployment was performed. The additive R3
transfer requires R1 and R2.

September 15 AI-agent R2 candidate update: successful investigations now use a
detailed operator-report contract with explicit Summary, graph/report/memory
evidence, Key Observations, Recommended Next Steps, and limitations. The
reasoning stage receives full recalled-memory objects and authoritative graph
data, the verifier checks material omissions, and graph samples expose up to
ten representative items. R2 also aligns the graph-chat route call with the
five-argument backend safety router and adds sanitized AI-agent response/failure
metadata logs. This is source/test preparation only; no company deployment has
been performed. The additive transfer requires R1 and is
`company_ai_agent_tool_orchestration_r2_2026-09-15.zip`.

September 14 AI-agent candidate update: the snapshot now contains a separate
OpenAI-compatible `AIAgentClient` configured through `AI_AGENT*`. LangGraph
uses that client for registered tool selection and an evidence-grounded draft,
then sends the draft to the existing main reasoning model and verifier. The
bounded pipeline permits 10 tool executions and 3 reasoning/verifier passes,
with the existing deterministic read-only graph path as a last safe fallback.
This is source/test preparation only; no company gateway call or deployment
has been confirmed. The matching transfer is
`company_ai_agent_tool_orchestration_r1_2026-09-14.zip`.

September 14 context update: the deployment candidate now pins the exact
external Postgres, Neo4j, Neo4j-log, and evidence-upload volume names, passes
one Compose-substituted Neo4j password to the database and both consumers, and
initializes that password only for a fresh Neo4j store. The active migration
directories contain only the two ordered `halfvec(2560)` consolidated schemas.
The user-reported live runtime confirmed the expected Postgres and Neo4j data
mounts, while the attached Neo4j store appeared fresh and required default
credential rotation. The former populated graph and final post-rotation
connectivity remain unconfirmed. See the
[September 14 handover](../docs/company-context/current-session-2026-09-14.md).

The latest evidence-RAG transfer lineage is R8-R14: P1-P3 precision controls,
Rank-1 document-only answer generation, compatibility repair, compact reports,
the live `evaluation_cases.json` path correction, and explicit top-level
Rank-1 source/score diagnostics. The snapshot contains the R14 evaluator
candidate, but R14 live deployment has not been confirmed. Compare it with the
live checkout before assuming the files match.

September 8 status: this base now includes targeted routing/parser/diagnostic
edits and a user-pasted live OpenAI-compatible
`backend/app/services/ai_model/ai_clients.py`. Its `AITextClient` uses the
company's OpenAI-compatible transport and requests JSON mode for graph planning
and evidence memory-draft notes/synthesis. This is a targeted source capture,
not proof that JSON mode is accepted by the gateway or that the live deployment
has been rebuilt. Read the
[session handover](../docs/company-context/current-session-2026-09-08.md).

The current consolidated transfer is
`company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip`.
It combines R4 routing/RAG-v1 with provider-neutral mixed-DOCX classification
hardening and the evidence-review UI. It is an overlay, not proof of live
deployment or gateway JSON-mode acceptance.

The snapshot evidence service now also applies the compatible draft hardening:
it requires 5–12 factual notes under 300 characters, retries with a
stage-specific JSON repair instruction, and reports whether the provider was
unavailable, unreadable, or schema-invalid. This is source context only, not
deployment confirmation.

The later `company_evidence_section_review_resilience_2026-09-07.zip` is also
an additive overlay, not part of this snapshot. It changes only mixed-DOCX
evidence review behavior and must be compared with the live checkout before
use.

This folder is a point-in-time, source-only mirror of the user-designated latest company code: the repository working tree on 2026-09-01.

It includes the current backend, frontend, Compose files, Dockerfiles, migrations, tests, and documentation. It intentionally excludes `.git`, `.codex`, `output`, dependency directories, caches, and `.env` files so no secrets or generated artifacts are copied.

Use this folder as the primary code reference when preparing a change for the company Coder machine. Before copying anything to that machine, compare the target file with its live version because this snapshot is not proof of what is currently deployed.

For the LangGraph graph-chat runner, retain the workflow and edge-mixin files as
a matched pair. The current snapshot has the required edge method; the dated
corrective transfer is only for a live checkout previously overlaid with the
incomplete historical workflow package.

The snapshot's `backend/app/core/config.py` is a stale provider configuration
reference for the live OpenAI-compatible AI client. Do not copy it blindly:
compare it with the live `backend/app/services/ai_model/ai_clients.py` and
ensure every settings attribute used by that client is defined before deploy.

Read [the company context guide](../docs/company-context/README.md) before applying changes. Historical, additive overlays are retained as ZIP files in `output/transfers/`; they are references, not automatic replacements for this snapshot.


## Missing SQL directory reconstruction — R7

October 9 Docling SQL recovery R7:
`company_docling_sql_recovery_r7_2026-10-09.zip` and matching loose folder provide
an additive four-file SQL build context requiring the R6 single-Compose setup.
The original SQL Dockerfile was not recovered. This is a fresh-install replacement
using the company Nexus proxy for pgvector 0.8.7/PostgreSQL 16 bookworm, company
port 5434 and PGDATA=/var/lib/postgresql/pgdata under the exact existing parent
volume mount. It avoids active data in the upstream image's anonymous /data volume.
The image inherits the upstream initialization entrypoint. Full application schema
initialization remains owned by R6's three ordered SQL scripts.

Files: infra/sql/Dockerfile, postgres.env.example, .dockerignore and .gitignore.
The user creates private postgres.env and aligns its password with backend
POSTGRES_DSN (postgres/postgres at 127.0.0.1:5434). Credentials are not packaged;
the build context excludes all files except the Dockerfile and ignore file.
README recommends checking/building Postgres through Nexus before a destructive
reset. This is not a migration for existing populated stores: changed PGDATA could
select an empty store. No Compose or application source changes are needed.

Archive members/hashes and configuration/file contracts are verified locally.
Upstream pgvector supported tags and PostgreSQL 16 entrypoint/data-volume behavior
were checked in primary source docs. Company Nexus tag availability, actual image
build and live database/schema startup remain unverified. R1–R6 artifacts retained.


## Retained-volume reset correction — R8

October 9 R8 corrects reset semantics at the user's explicit request.
The user will manually remove project containers/images, retains all four named
volumes and existing databases/credentials, and wants only application records
and the graph cleared. `company_docling_retained_volumes_r8_2026-10-09.zip` and
matching folder contain SIX changed/new production files only: compose.yaml,
docling_runtime/setup.py and database_clear.py, SQL Dockerfile/entrypoint/ignore.
Requires the existing R6 single-Compose setup and R7 SQL folder. No unchanged
prior production files, tests, JSON transport files, credentials or data bundled.

The replaced setup has no volume-deletion or creation path and rejects the old
--reset-project flag. It requires all four existing named volumes, rebuilds
images, probes both retained database stores read-only before starting them,
then optionally clears records with --clear-databases while app consumers are
offline. It retains upload files and category seeds; SQL truncates only known
app tables using RESTRICT rather than cascading into unrelated tables. Neo4j
deletes graph nodes/relationships in bounded batches and preserves definitions.
Credentials are read from existing backend settings, never passed as argv text.
Graph authentication is checked before SQL clearing commits. Clearing across
the two stores is non-atomic; progress records resume incomplete clearing and
skip it after completion during later setup retries. No automatic backup runs.

The R7 fresh-only PGDATA could choose a different store on an existing volume.
R8 adds an alternate mount of the SAME Postgres volume at /company-postgres-store
and an entrypoint detecting its existing pgdata/data/root cluster. This bypasses
the upstream image's nested anonymous-volume mount. Missing, multiple or non-PG16
clusters fail instead of being silently replaced. No files/directories are moved.
If original data lived in an anonymous/other volume, it must be located separately;
no data recovery or volume substitution is assumed. Existing passwords remain.

README now covers the six replacements, manual cleanup retaining volumes, explicit
clearing, retries, ordinary one-Compose updates and temporary converter restoration.
It explains unreferenced uploads retained and Neo4j store space retained for reuse.
Twenty-one mocked setup/clearing/deployment tests passed. Compose retained-volume
mapping, six Linux cluster detection cases, syntax and archive hashes are verified.
No real company clearing/build/migration occurred. Historical R1–R7 artifacts
are preserved; R6's old volume-delete reset workflow is superseded by R8.
November 2 workspace R4 candidate supersedes the CSS-only R3 fix below after
user screenshot evidence of blank native popup rows despite working selection.
The [R4 transfer](../output/transfers/company_graph_chat_workspace_r4_2026-11-02/README.md)
replaces that popup with HTML chat-title buttons and scoped styles. Two frontend
files over workspace R1/R2; independent of chat-continuity changes. Build/typecheck,
25 tests and fixture-backed Chrome keyboard/mouse/visibility checks pass. Desktop
and narrow screenshots were inspected; the live company browser was not accessed.

November 2 selector-visibility candidate: graph-workspace CSS explicitly sets
saved-chat select/option colors and a light native color-scheme. The
[workspace R3 transfer](../output/transfers/company_graph_chat_workspace_r3_2026-11-02/README.md)
contains only that stylesheet over workspace R1/R2; it is independent of the
chat-continuity revisions. Frontend build/typecheck and 22 tests pass. No live
company browser verification or deployment was performed.

November 2 R3 candidate supersedes the R2 fallback below: an AI context selector
decides semantically before session-memory retrieval, followed by normal routing.
No regex or phrase matcher remains in follow_up.py. Standalone turns keep prior
state private from answering and merge it only while saving. The
[R3 transfer](../output/transfers/company_chat_continuity_r3_2026-11-02/README.md)
requires R1 plus AI-agent R1–R6; optional R2 is superseded. 112 focused tests pass
with the documented R5/R6 routing prerequisites. No live deployment or model
quality is claimed. This remains a selected source candidate, not a live refresh.

November 2 R2 follow-up candidate: the supplied APS impact question followed by
`what to do next` now has explicit contextual routing/agent instructions and a
bounded investigation-continuation fallback. Prompt files retain the newer R6
baseline. The [R2 loose transfer](../output/transfers/company_chat_continuity_r2_2026-11-02/README.md)
requires R1 and AI-agent R1–R6. 118 tests pass in a temporary company overlay
with the documented R5/R6 routing prerequisites; live deployment and model answer
quality remain unverified. This does not establish lost long-term memory records.

November 2 chat-continuity candidate: four targeted source files preserve recent
transcript alongside session notes, save general-chat turns, load nested assistant
metadata and restore the browser chat on remount. The
[independent R1 loose transfer](../output/transfers/company_chat_continuity_r1_2026-11-02/README.md)
requires the documented AI-agent R5 policy prerequisite, which this snapshot lacks.
94 backend tests pass in a temporary overlay with that prerequisite; frontend
build/typecheck and 22 tests pass. Tests stay outside the transfer. Existing
12-hour inactive-session expiry remains. No live deployment, database recovery or
search-index repair is claimed; this is not a refresh from the company checkout.
