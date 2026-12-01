# Current company code reference

## November 27: document versioning plan only

Handbook R12 adds the whole-document replacement/retention plan and roadmap agent
guidance, synchronized into the company snapshot. No application source changed.
Version families, activation, historical citation access and cleanup remain
unimplemented. See the [plan](../../handover/roadmap/document-versioning.md) and
[version ledger](../transfers/versions.md). Prepared; live copying unverified.

## November 19: reviewed learning and preview-only overviews

R44 removes document-to-memory promotion while retaining explicit temporary AI
overviews and company multi-source selection. New reusable learning needs two
independent incident cases, a conditional pattern needs three, or an undocumented
outcome needs an attributed concrete user statement. Backend admission and explicit
human source/novelty/case confirmations govern activation; passing evaluations stay
pending_review. Legacy rows remain stored but excluded from ordinary recall/indexing
until re-curated. Documents are searched independently, with at most two approved
memories per question and bounded conditional original-source access. Existing JSONB
and statuses are reused; no migration or provider/dependency change.

Authentication/authorization remains future-team implementation, now specified in
handover: company-approved identity, backend-derived user/team scope, permissions
across APIs/tools/jobs, review ownership, audits and cross-team tests. Browser IDs
still provide attribution, not trusted identity or permission.

Verified offline: 638 local backend tests passed (2 skipped); 732 company backend
tests passed (9 skipped); both frontend variants passed 26 tests, typecheck and
production build. Company frontend used an isolated local copy with installed local
dependencies. Live model semantics, private-registry/container parity and rollout
remain unverified. No private production logs/data or live model/database calls used.
[Transfer instructions](../transfers/company_evidence_reviewed_memory_r44_2026-11-19/README.md) list exact destinations and rebuild/acceptance steps.
The company snapshot is synchronized, preserving provider clients and semantic
session selection. Exact candidate uncommitted; no identifying commit/tag. Prepared,
not confirmed sent, copied or deployed. Prior R42/R43 artifacts remain unchanged.

## November 19: answer-explanation follow-up

[Evidence R43](../transfers/company_evidence_answer_explanation_r43_2026-11-19/README.md)
adds a shared content contract across the evidence brief, writer, graph-result
fallback and final verifier. Explanations should interpret findings and their
implications, with inline citations, instead of narrating retrieval. Historical
incident documents remain historical evidence with an empty memory list; missing
incident facts are distinguished from missing history. The verifier can correct
the explanation while preserving a supported Overview. This is prompt guidance,
not deterministic semantic enforcement or a new claim-level grounding layer.

Company snapshot and three owning guides are synchronized. 188 company tests
passed (176 local); document-only and mixed-memory synthetic cases verify source
delivery and explanation-only correction. No live logs/model calls were used.
R43 requires R42 and its recorded baseline; original R42 artifacts are retained
unchanged. Two runtime files plus three guides are packaged; tests stay in the
snapshot. Provider clients, selector, parser, schemas and configuration unchanged.
Prepared, not confirmed sent or deployed; live output quality remains unverified.

## November 19: bounded context assembly candidate

[Evidence R42](../transfers/company_evidence_context_assembly_r42_2026-11-19/README.md)
merges the local context-assembly delta into the company snapshot, preserving
provider-neutral OpenAI-compatible clients, JSON extraction, semantic session
selection, diagnostics and unavailable-response behavior. Sixteen runtime paths,
three owning guides and snapshot-only tests are synchronized. Shared ai_context
modules match local source; company-specific surrounding implementations remain
intentionally different. Optional byte caps have defaults and do not change
model assignments or output budgets. No schema/data/index operation is needed.

185 focused company tests passed with doubles. AST comparisons preserve all
provider classes/unrelated explanation methods and the JSON parser; selector and
prompt constants are unchanged. Package integrity and source equality passed.
Reference HEAD `3281914fbbf67b26addc9bc09e274ca26d2b91e1` is verified;
the precise candidate is uncommitted, with no identifying commit/tag. Prepared
only; no live access, source comparison, rebuild, sending or deployment evidence.

## November 17: cleaner evaluator report

Local and company candidates now share a concise overall summary in full/compact
modes. Full cases show cutoff metrics then text/source/chunk IDs, with additional
cited children deduplicated separately. Existing search and expansion scoring
remain separate. Optional reviewed Recall/binary NDCG require complete positive
references and explicit returned-prefix labels; missing labels remain null.
No generated-answer metrics or additional model calls. Schema identifier 24.

Company snapshot and coupled operator guides are synchronized. Local tests:
173 passed, 2 skipped; company: 179 passed, 2 skipped. Private/live checks skipped.
R41 is a narrow overlay on R39/R40; backend rebuild after manual file copy.
Prepared only; live copy, sending, deployment and corpus quality unverified.


## November 17: annotated CSV sample transfer

CSV guide R2 synchronizes `company_code/handover/csv-import/README.md` and
`sample-dependencies.csv` with the maintained handover, preserving the company
introduction. Only those two destination files are packaged. It replaces guide
R1 without requiring earlier documentation ZIPs; runtime source is unchanged.
Company importer verification used in-memory doubles: valid section five nodes /
three edges, all 13 bad rows rejected, full file writes nothing. ZIP inventory,
CRC and snapshot byte equality passed. See the [ledger](../transfers/versions.md#csv-import-handover-documentation-r2---prepared-november-17-2026).
Prepared only; no live copying, rebuild or confirmed sending.

## November 17: workspace report output correction

User clarified reports belong directly in the Coder workspace. Local/company
runner supports REPORT=- for clean JSON stdout with diagnostic prints on stderr.
Host redirection writes the screenshot's backend/app/data/evaluation-reports
folder directly; no container report or copy step. [R40](../transfers/company_evidence_rag_workspace_output_r40_2026-11-17/README.md)
is additive on R39/equivalent; seven destination files include runner, ignore
rules and coupled guides. Tests: local 155/company 161 passed, two skips each.
Prepared; no live copy/build/deployment or model/database calls.

## November 17: current-system documentation and output path

The local/company maintained guides now use concise full/summary commands and
`/app/data/evaluation-reports/` for saved reports. Current product/operations
pages omit release-change labels, while original archive/ledger records and
actual technical identifiers stay intact. Old company-only handover entry points
link to their current owner pages. [R11 documentation](../transfers/company_handover_current_docs_r11_2026-11-17/README.md)
ships only 28 affected company Markdown paths; local interview explanations were
updated separately and remain outside the company snapshot/package. No executable
source, model settings, volume mounts or image definitions changed.

## November 17: evaluator operator documentation

A dedicated [handover evaluator guide](../company_code/handover/quality/document-retrieval-evaluator.md)
and explained shortcuts are synchronized in local/company documentation, with
handbook/testing/reference navigation updated. [Handbook R10](../transfers/company_handover_evaluator_docs_r10_2026-11-17/README.md)
contains only these five affected Markdown paths plus local transport instructions.
No app source change, runtime prerequisite change or live operation occurred.
Existing v23 commands require the separate R39/equivalent runtime already installed.

## November 17: evaluator v23 candidate

Both source trees now use lightweight retrieval factories and bounded context
expansion with separate cited-child scores. Default output is detailed; existing
case files and explicit compact output remain supported. Non-secret settings
and case-file hashes aid comparison. Production ranking/provider code is unchanged.
The narrow [R39 evaluator transfer](../transfers/company_evidence_rag_context_evaluator_r39_2026-11-17/README.md) is now prepared from this snapshot; sending and
live deployment remain unverified. No app/provider code was added to the transfer. See the
[session verification](../archive/sessions/current-session-2026-11-17.md) and
[benchmark contract](../company_code/backend/app/evaluation_test/evidence_rag/context-evaluation.md).

## November 11: setup for taking over the shared repository

Local/company prerequisite chapter, setup index/checklist and setup-folder
agent guidance now assume company access is already arranged. Retained storage,
private configuration and conditional CA setup remain explicit. Company build
file limitations are unchanged; no runtime or deployment operation performed.
Existing transfer artifacts are preserved and predate this documentation edit.


## November 6: explanation for non-simple investigations

R38 requests evidence-based aiExplanation for non-simple investigation/explanatory
answers, beyond recommendations; simple lookups keep it empty. Requested recovery
steps remain in answer. UI heading is AI explanation. Local/company prompts and
V5 docs synchronized, preserving company-specific context/provider behavior.
No V6, new validator or tests; syntax, local TypeScript and package checks passed.
Live compliance/deployment unverified. R38 carries R37 prompts plus the UI label.


## November 6: question-specific answer-layout prompts

Evidence R37 aligns the tool-agent brief, writer and verifier instructions for
outage-impact and next-step/recovery questions. Requested actions remain in answer;
ordinary lookups stay concise. Only the two prompt constants files change.
No universal schema/validator or V6 behavior added. Local/company sources and V5
documentation are synchronized. No new tests or test runs, per user instruction;
syntax/provider/package checks passed. Live output/deployment remains unverified.


## Operator shortcut addition - November 11

Handbook R8 adds `handover/shortcut-command.md` to local and company documentation
with matching bytes. Commands were checked against company Compose, the refresh
CLI and Docling manager. This is a single-file supplement to R7, not a rebuilt
full docs bundle; no live operation or delivery is confirmed.

## Latest Markdown-only delivery - R9, November 11

R9 includes the full 107-path R7 Markdown scope plus R8 shortcuts. The maintained
handbook, environment/source guidance, docs routers/deployment guide and folder
rules assume company access and focus on repository takeover, retained settings/
data, storage and ordered setup. CA setup is conditional; current build-file
limitations remain explicit. Full archive/link/source-equality checks passed.
R9 replaces R7/R8 for Markdown delivery. R5 templates and R36/R38 runtime changes
remain separate. Prepared; sending/live installation unverified.
See [the ledger](../transfers/versions.md#company_handover_md_r9_2026-11-11).


## November 6: V5 restored; V6 is a suggestion

The current company candidate has no V6 runtime implementation. All seven V5
production files match the separately prepared R35 V5 baseline after line-ending
normalization, including the historical-incident prompt amendment. The earlier
answer verifier, company provider clients, JSON handling and semantic session
context remain. Minimal env examples and unrelated handbook/CSV/interview work
are preserved. R34 is withdrawn; R36 is the focused rollback handoff, not proof
of live deployment. See the ledger and current operator rollback instructions.


## November 6 minimal-template follow-up

Current company setup examples and handbook copies are synchronized to handover
R5, using actual Compose/generated/default ownership and the user's reported
model routes/non-default limits. This changes examples and explanation only;
private settings, runtime source and prior archives remain unchanged. R4 remains
the other Markdown handover; the cancelled R3/V5-R35 delivery is not reinstated.
See [R5 provenance](../transfers/versions.md#company_handover_env_examples_r5_2026-11-06).


## November 6 delivery correction: Markdown only

The user confirmed V5 was already moved over and requested only .md changes.
The combined R3/V5-R35 handoff is cancelled for this request. Use
[Markdown-only R4](../transfers/company_handover_md_r4_2026-11-06/README.md)
([ZIP](../transfers/company_handover_md_r4_2026-11-06.zip)) instead. It excludes
application code, CSV, settings/templates, interview and RAG V6 material. No
rebuild is needed. Snapshot code is unchanged; the existing documentation sync
is retained. V5 transfer is user-reported; its exact artifact, prompt amendment
and live deployment are not verified. R4 sending/installation remain unconfirmed.


## November 6 portable handbook and V5-only handoff

The snapshot-bundled handover is refreshed, superseding the older-copy warning
in the historical audit below. All 110 destination documentation/sample files
match the R3 handoff, including six previously missing app guides, seven new
handbook/sample paths, portable source links and the name-only CSV sample.
Interview material and RAG V6 sections are excluded from this delivery.

Evidence R35 packages the complete seven-file V5/R33 overlay plus the later
historical-incident prompt amendment, using verified pre-V6 source for the six
files that then contained V6. At that preparation date the main snapshot still
retained V6; the November 6 rollback now restores those files to V5. constants.py
and its later V5 prompt amendment remain shared exactly. This intentional baseline distinction is recorded in the
[ledger](../transfers/versions.md#company_handover_r3_v5_r35_2026-11-06).
118 focused tests passed in an isolated pre-V6 company checkout. Other reviewed
runtime differences were company adaptations or excluded V6 work. No live
checkout was available and no sending/deployment is established.


## November 4 evidence R33 candidate

The snapshot now merges V5 into seven production files over its November 3
baseline. Company JSON parsing, diagnostics, semantic context selection and R3
chat prompts are preserved. New modules own bounded conversational retrieval
and structured evidence sufficiency; tests and focused documentation accompany
them in the snapshot. The narrow transfer excludes tests and requires R32's
merged prerequisites plus chat-continuity R1/R3. See the
[R33 record](../transfers/versions.md#company_evidence_v5_conversational_r33_2026-11-04)
for exact paths and integrity evidence. 156 company-focused offline tests passed;
no live source export, sending, deployment or model-quality result is established.

## November 3 snapshot reconciliation

The [company snapshot](../company_code/README.md) now includes the applicable
transfer baseline through evidence R32, AI-agent R6, chat-continuity R3,
workspace R4, reachability R1 and the Docling/handover prerequisites. This
supersedes earlier statements below that the snapshot lacks R5 routing,
OpenSearch/shared search, refresh or R31's newer service/repository baseline.
Those statements describe the snapshot at their recorded dates.

The [November 3 handover](../archive/sessions/current-session-2026-11-03.md)
records selection, test reconciliation and remaining live checks; the
[file provenance](../archive/maintenance/snapshot-refresh-2026-11-03.json)
records package origins and before/after hashes. This is a locally reconstructed
candidate, not a fresh live export or verified deployment. Existing company
model assignments, private configuration and runtime state remain unverified.

R31's [manual-copy runbook](../../handover/code-changes.md#r31-manual-file-copy-update)
preserves the newer transfer service/repository baseline, existing Docling scripts
and private records. R30 refresh remains required for existing-source reviews.
The November 3 snapshot includes that merged application baseline; the dated
November 2 gaps below describe its earlier state, not the reconciled candidate.

## Handover audit and current entry points

Use the [maintained company handbook](../../handover/README.md),
[setup sequence](../../handover/setup-instructions/README.md) and
[updates/recovery](../../handover/code-changes.md). The November 3 audit checked
all 34 maintained handbook Markdown files against company source and local
counterparts. The snapshot-bundled October handbook is retained reference
material; its older source-gap and package-retention claims are superseded.

Company implementation anchors checked during this audit:

- [Reachability](../company_code/backend/app/repositories/graph_reachability.py):
  bounded edge snapshot, breadth-first traversal, 15-second query timeout and
  100,000-edge refusal boundary.
- [Session context selection](../company_code/backend/app/services/graph_chat/follow_up.py):
  company R3 selects bounded prior context before routing; selector failure
  requests context without forcing a route.
- [Document review](../company_code/backend/app/services/evidence/document_review.py)
  and [refresh policy](../company_code/backend/app/services/evidence/refresh/policy.py):
  exact source quotations, reviewed representations and active-source refresh.
- [Ranking](../company_code/backend/app/services/evidence/retrieval.py): R32
  optional Postgres RRF, exact boosts and HTTP reranking default off; candidate
  checks and deterministic fallback remain.
- [Saved-chat chooser](../company_code/frontend/src/components/chat/ChatSessionSelect.tsx):
  R4 HTML title buttons replace the native popup.

Company Compose includes seven services and the search CA mounts for all three
backend consumers. Its generic application Dockerfiles still do not reproduce
the approved live CA/Nexus build configuration. Confirm live build files and
private settings independently. The company refresh CLI, reachability helper
and context selector must not be assumed present in the top-level local backend.

Documentation checks establish consistency with inspected source. The earlier
615-backend/25-frontend test results belong to snapshot reconciliation and were
not rerun for this audit. Live database, model, Docling recovery, browser behavior
and deployment remain unverified. Dated sections below retain historical findings.

## November 2 chat candidates and source authority

The [latest session handover](../archive/sessions/current-session-2026-11-02.md#chat-continuity-symptom-source-findings-and-final-decision)
records the APS follow-up regression, user decision to replace regex routing with
AI-selected short-term retrieval, and the saved-chat screenshot/replacement.
Current prepared files are selected edits, not a fresh company checkout export:

- Chat-continuity R1 retains nested assistant-history mapping and browser session
  restoration. R3 replaces its service/coordinator and adds model context selection
  in `backend/app/services/graph_chat/follow_up.py`, with matching routing/agent
  prompt updates. Context is requested before retrieval; standalone answers do
  not receive old session context. Persistence still merges existing state.
- Workspace R4 updates `frontend/src/components/chat/ChatSessionSelect.tsx` and
  `frontend/src/styles/graph-workspace.css` to render HTML title buttons. It
  supersedes the R3 native-option color fix, independent of memory revisions.

The [R3 backend transfer](../transfers/versions.md#company_chat_continuity_r3_2026-11-02)
requires chat-continuity R1 and the AI-agent R1–R6 baseline. The
[R4 frontend transfer](../transfers/versions.md#company_graph_chat_workspace_r4_2026-11-02)
requires workspace R1/R2. Optional intermediate overlays are superseded. The
snapshot still lacks R5's `has_read_only_information_request` method and retains
older routing.py; the 112-test company validation used a temporary R5/R6 overlay.
Do not treat the entire snapshot as an already merged deployable replacement.
Company/Windows frontend replacements match the tested R4 files; R3 backend
selection is company-targeted, so the two backend trees are not fully equivalent.

R4 build/typecheck, 25 frontend tests and fixture-backed Chrome checks passed.
The original blank-popup screenshot is preserved in the session handover. No
final live rollout, answer quality, browser acceptance, database deletion or
durable-memory recovery was established. Earlier Docling evidence below is
unchanged. No new transfer or source-code change is created by this context update.

## November 2 Docling runtime evidence

The [November 2 checkpoint](../archive/sessions/current-session-2026-11-02.md) records live user
output from branch `rag-v3`: three failed document refreshes, host Docling
stopped, and a confirmed CRLF requirements fingerprint mismatch. Python 3.12.11,
architecture and OS match the saved record. Normalize formatting and retain the
lock; successful recovery remains unverified. This is runtime evidence, not a
new live-source snapshot or confirmed R31 rollout.

## October 28 graph reachability candidate and live boundary

User-supplied company Neo4j output shows `listAffectedSystems` running the
old unbounded `AFFECTS*1..` path query for 20 minutes, and a separate instance
still running after 3 hours 39 minutes. The direct `/api/graph/affected/aps`
endpoint timed out after 20 seconds. The graph has 70 systems, 95 `AFFECTS`
edges and six direct outgoing edges from `aps`. This establishes the slow
query, not a proven cycle or infinite loop. See the [October 28 incident
handover](../archive/sessions/current-session-2026-10-28.md).

The targeted local `company_code/` candidate changes
`backend/app/repositories/graph_queries.py`,
`backend/app/repositories/neo4j_graph_repository.py` and adds
`backend/app/repositories/graph_reachability.py`. The [independent R1
transfer](../transfers/versions.md#company_graph_reachability_r1_2026-10-28)
contains those three production paths. It uses a bounded edge read and
breadth-first traversal, retains propagation and minimum-hop rules, and adds
a 15-second server query timeout plus a 100,000-edge fail-closed limit. 25
offline tests passed. The snapshot was not refreshed from the live
checkout; live installation, Cypher execution and response timing are pending.

## October 22 evaluator source and runtime boundary

The targeted local/company evaluator reference now contains report v22 and the
R28 compact, label-only judge. It inherits the existing client's output budget
and keeps five-passage batches for all top ten results. R27 and R28 transfers
were prepared; the broader snapshot has not been refreshed from the live machine.
User-supplied company output confirms an R27-style run and one diagnostic
truncation at the evaluator's 4,096-token override. R28 fixes that override, but
company deployment and successful judging remain unconfirmed. Local tests:
110 passed; company-focused tests: 116 passed; two private/live checks skip in
each. See [October 22 handover](../archive/sessions/current-session-2026-10-22.md) for final decisions,
private report paths, the one-case smoke check and image lifecycle guidance.

## October 20 live search and local guidance

The latest company chat trace successfully calls `searchKnowledge`, returns
document passages and an active memory, and reports OpenSearch for both sources
without fallback. CA connectivity and later availability recovery are demonstrated;
corpus completeness, effective node settings and exact R24 source/worker rollout
remain unaudited. See [the October 20 handover](../archive/sessions/current-session-2026-10-20.md).

`company_code/AGENTS.md` is a locally prepared company-root guidance draft, pending
the user's review before this session's packaging/deployment. No new package is
created by this context update. This targeted documentation change is not a
refresh of the older source snapshot from the live company checkout.

## October 19 runtime evidence boundary

Live logs show the OpenSearch node reaching green, `evidence-chunks-v1` later
being created, and R23's memory-backfill import cycle. Index counts and
successful OpenSearch-backed searches remain unverified. The prepared R24
hotfix addresses the import cycle and missing memory-worker settings, but its
live application is unconfirmed. The `company_code/` snapshot still has not
been refreshed from the live checkout. See
[the October 19 handover](../archive/sessions/current-session-2026-10-19.md) and the
[backfill runbook](../../docs/app/opensearch-trial.md#backfill-reingestion-and-postgres-repair).

## October 16 OpenSearch rollout boundary

Evidence R22 is the current cumulative transfer and OpenSearch is the selected
primary uploaded-evidence search path. The user reports that the server image
was eventually built after an initial disk-space failure. The reference
`company_code/` snapshot has not been refreshed from that live checkout. The
last shared backend health request at that checkpoint could not connect. A
later October 19 chat request returned HTTP 200, while CA mounting, effective
OpenSearch environment, evidence-index population, and retrieval quality remain
to be verified. See [the October 16 handover](../archive/sessions/current-session-2026-10-16.md).

## October 14 live diagnosis boundary

The user reports an R19 run and a separate blank browser-chat response, but
the live checkout/image versions and final request status are still unknown.
See [the October 14 handover](../archive/sessions/current-session-2026-10-14.md). This does not
constitute a refresh of `company_code/` from the company machine.

## October 13 evaluator state

The `company_code/` evaluator is now retrieval-only report v19. The additive
R19 transfer contains five evaluator modules and requires the existing R5–R18
family baseline or equivalent merged code; its package integrity/preflight and
58 focused offline tests passed. Two private/live tests skipped. This is a
prepared source and transfer, not confirmed company deployment. The historical
R18 owner example and the distinct live app-answer investigation are documented
in [RAG and evaluation](rag-and-evaluation.md). Automatic Answer Hit/first
complete-answer rank is planned; an AI relevance judge is only an optional
later step after comparison with reviewed examples.

## October 12 correction

Apply the two-file R10 SQL overlay after the R9 cumulative baseline. The user's
live retained data is PostgreSQL 18 under `18/docker`; R7–R9's PG16 replacement
assumption was incorrect. R10 uses the Nexus-listed `0.8.6-pg18-bookworm` and
refuses missing/ambiguous/incompatible stores before startup. See
[October 12 handover](../archive/sessions/current-session-2026-10-12.md) for verification boundaries.
The following October 9 status is historical.

## Current progress — October 9, 2026

The latest prepared handoff is **Docling R9**, a cumulative 50-file compilation
of the R6 app setup, R7 SQL context and R8 operating corrections, requested after
wrong-folder copies. No prior Docling ZIP must be applied first. R6 is the cumulative app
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

For exact files/commands see [the current handover](../archive/sessions/current-session-2026-10-09.md).
The reference base remains September 1 plus targeted candidate edits; no live
checkout refresh or deployment confirmation was received. `company_code/infra/sql`
now contains the reconstructed R8 candidate, not recovered original files.


September 29 adds the evidence-RAG R15 candidate. It measures top-K source
ranking, applies reviewed standalone queries and bounded structured filters,
and preserves the snapshot's newer multi-source memory-draft behavior. The
additive R15 transfer requires R5–R14 and has not been confirmed live.

September 28 adds the graph failure-highlighting R1 frontend candidate to
`company_code/`. The investigated failed system now uses an explicit `down`
state rendered in strong red, while affected systems and possible root causes
render in amber. The transfer is
`company_graph_failure_highlighting_r1_2026-09-28.zip`; it is source context,
not proof of live deployment.

September 15 adds the provider-neutral AI-agent orchestration R1-R3 candidate
to `company_code/`. R1 introduces a separately configured OpenAI-compatible
`AI_AGENT` for registered-tool selection and evidence drafting before the
tool-free main reasoning model and verifier. R2 supplies the matched routing
contract, full-memory/graph reasoning inputs, ten-item representative samples,
and sanitized AI-agent diagnostics. R3 is the current compatibility overlay:
it restores the existing frontend Summary and Results roles and the separate
Impact Analysis Summary, Key Observations, and Recommended Next Steps
explanation. These are source candidates, not proof of live deployment. Read
[the September 15 handover](../archive/sessions/current-session-2026-09-15.md) and apply R1, R2,
then R3 only after comparing the live checkout.

September 14 adds the external-volume/Neo4j-authentication Compose candidate
and replaces the active migration directories with the two consolidated 2560
schemas. It also records R8-R14 as the latest evaluator transfer lineage. The
`company_code/` evaluator entrypoint and README now include the R13 live-case
path and R14 explicit Rank-1 source/score diagnostics. Compare them with the
live checkout before deployment; the R14 source update and documentation are
not proof that the live machine has received R14.

The September 7 handover remains historical evidence for routing/parser
failures and live model behavior. Its warning that the snapshot still used an
older client shape has been superseded in the source snapshot by the R1-R3
provider-neutral client/config candidate. This still does not authorize a
blind live overwrite: compare the current `ai_clients.py`, `config.py`, and
company gateway/TLS behavior as one deployment contract.

The evidence-review resilience change is also an additive September 7 transfer,
not a snapshot refresh: see
`company-context/transfers/company_evidence_section_review_resilience_2026-09-07.zip`.
It targets `EvidenceService`, `EvidenceImportPanel`, and evidence review CSS
only; compare those files with the live checkout before applying it.

For the current combined routing/RAG-v1 and mixed-DOCX classification change,
use `company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip`.
It supersedes R4 when both surfaces are required and includes the provider-neutral
client, evidence service, review panel, CSS, and preflight. It remains an
overlay and does not establish the live company checkout or gateway behavior.

For evidence-RAG evaluation, R8 adds the P1-P3 precision controls and R9-R14
progressively add retrieval visibility, Rank-1 document-only answer generation,
compatibility repair, compact reporting, and the live `evaluation_cases.json`
path correction. R14 adds top-level `returnedSourceId`, `semanticScore`,
`lexicalScore`, and `hybridScore` fields, including nulls for a missing Rank-1
result. These revisions remain source overlays; R14 live deployment has not
been confirmed.

`company_code/` is the current, source-only company reference snapshot. It was copied from the full current repository working tree on 2026-09-01, because the user confirmed that working tree is the newest company code candidate.

The snapshot includes:

- `backend/`: FastAPI application, model/client integration, evidence and graph services, worker, migrations, scripts, and tests.
- `frontend/`: Vite/React application, API clients, evidence import UI, graph UI, and Dockerfile.
- Root deployment files: `compose.yaml`, `docker-compose.database.yml`, examples, and project documentation.

The current changes include the provider-neutral model-client transition (`ai_clients.py` replacing the removed Gemini client module), corresponding graph chat, evidence, memory, evaluation, migration, test, and documentation updates. They also include the RAG evaluation harness under `backend/app/evaluation_test/evidence_rag/` and `backend/tests/test_evidence_rag_evaluation.py`.

The evidence import panel reflects the September 9 R1–R4 mixed-source memory
promotion series. It drafts from all selected child sources by default, keeps
their confirmed IDs as identity context, and normalizes untyped API system-ID
arrays to strings before React state updates. This is source context only, not
proof the live company checkout has been updated.

The active fresh-database schema uses `Qwen/Qwen3-Embedding-4B` with 2560
dimensions. All retrieval embedding columns use `halfvec(2560)` with cosine
HNSW indexes; ordinary `vector(2560)` cannot retain an HNSW index. The company migration directory contains the complete
`company_backend_memory_schema_2560.sql`, `company_frontend_evidence_schema_2560.sql`
and additive `20261008_docling_preparation.sql`; setup applies them in that order. Historical conversion archives and the re-embedding script remain
references for previously populated deployments.

The snapshot's current `backend/app/core/config.py` and `ai_clients.py` now
form the R1 provider-neutral candidate and include the required main/verifier
output limits plus separate `AI_AGENT*` settings. That source state is not
proof of the live configuration. A 2026-09-03 run used `deepseek-v4-flash`,
and later user logs showed the AI-agent model value `kimi-k2-6`; preserve and
verify the approved live assignments rather than inferring them from examples.
Treat the live client, settings, gateway, timeout/output limits, and TLS/CA
behavior as one matched deployment unit.

For graph chat, `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
and its companion `edges.py` are a coupled unit: the runner inherits
`LangGraphWorkflowEdgeMixin`, which supplies `_should_start_with_evidence`.
Do not apply an old `workflow.py` transfer independently of its matching edge
mixin. The 2026-09-01 corrective transfer restores only `edges.py` for a live
checkout already affected by that incomplete historical overlay.

This is a reference mirror, not a Git checkout and not a deployment artifact. Before applying a change to `/home/coder/projects/cs-innovation`, compare the company file with this snapshot and use the newest compatible material. Do not overwrite the company `.env`, certificates, provider configuration, or the company-local `evaluation_cases.json` containing uploaded-evidence IDs.

Company-targeted code generation has a hard provider-neutral boundary: use
`AITextClient`, `AIEmbeddingClient`, the OpenAI-compatible transport, and
`AI_*` configuration only. Never send Gemini client imports, Gemini dependency
entries, Gemini model defaults, or `GEMINI_*` aliases to the company machine.
The only permitted references are preserved historical handovers and legacy
data-migration comparisons.
