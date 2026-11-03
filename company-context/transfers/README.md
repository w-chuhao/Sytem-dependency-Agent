# Company transfers — current selection and historical folders

Part of the [company context hub](../README.md). ZIP-only revisions retain all
package files; seven byte-identical extracted folders were removed during the
[November 3 consolidation](../archive/maintenance/consolidation-2026-11-03.md).
Distinct R11/R30 loose folders remain alongside their ZIPs. Inspect the selected
archive's README and manifest in staging before applying it; old package paths
are mapped by the hub README.

## November 3 V4 retrieval ranking — evidence R32

[Loose transfer](company_evidence_v4_retrieval_r32_2026-11-03/README.md) and
[ZIP](company_evidence_v4_retrieval_r32_2026-11-03.zip) contain four production
Python files for deterministic retrieval intent, optional exact-match boosts,
Postgres RRF and bounded HTTP reranking. Narrow, additive and non-cumulative;
requires the R22–R24/R29–R31 company baseline and earlier evidence/AI/Docling
prerequisites listed inside. Preserves company provider-neutral settings and
newer OpenSearch retrieval; the older snapshot is not a replacement baseline.
Tests are excluded. Stage outside the checkout, compare/merge FILES_TO_COPY.txt
paths, rebuild the shared backend and recreate its consumers. No document
refresh, embedding regeneration or index rebuild is required for R32 alone.
Experiments default off pending benchmark comparison; no live rollout is claimed.

## Current November 2 chat handoff

The [session handover](../archive/sessions/current-session-2026-11-02.md#current-transfer-selection-and-verification)
records symptoms, original screenshot, the user's AI-selection preference and
verification limits. These are two independent revision families:

| Purpose | Current transfer | Earlier state needed |
| --- | --- | --- |
| Session history and browser continuity | [Chat-continuity R1 loose folder](company_chat_continuity_r1_2026-11-02/README.md) (no R1 ZIP) | Existing company application/AI-agent baseline |
| AI-selected short-term-context read | [Chat-continuity R3 ZIP](company_chat_continuity_r3_2026-11-02.zip) | R1 and AI-agent R1–R6; supersedes optional R2 regex overlay |
| Readable saved-chat choices | [Workspace R4 ZIP](company_graph_chat_workspace_r4_2026-11-02.zip) | Workspace R1/R2; supersedes optional R3 CSS-only attempt |

112 backend tests on the documented R5/R6 overlay and 25 frontend tests/build
passed; the R4 fixture-backed Chrome checks are not live company acceptance.
The follow-up symptom does not prove long-term-memory deletion. Stage outside
the checkout and copy/merge only each manifest's production paths. Rebuild the
shared backend image/recreate app consumers for backend changes, and rebuild
only frontend for R4 alone. No new cumulative application bundle or live rollout
is created by this context update; historical folders/ZIPs remain unchanged.

## November 2 consolidated handover and operator scripts — handover R2

**Known transport defect:** R2 preserves CRLF in Linux shell wrappers and
Docling requirements. ZIP integrity passed, but Linux startup can fail and the
requirements bytes can mismatch the retained lock. Follow the
[documented LF repair](../../handover/setup-instructions/04-temporary-docling.md#transfer-line-endings-and-saved-dependency-lock).
The original folder/ZIP are retained unchanged; post-repair live recovery is pending.

[ZIP](company_handover_env_examples_r2_2026-11-02.zip) contain the current handbook,
company operator scripts, consolidated migrations and hierarchical agent guides.
Cumulative within the handover R1 family; incorporates R11 operator layout and
requires compatible Docling R9/R10 infrastructure. No application release or
automatic migration. Includes exact file list, hashes, staged compare/copy steps
and conditional retirement of six old paths. Live installation remains unverified.

## October 29 document-aware ingestion and review — R31

[ZIP](company_evidence_document_review_r31_2026-10-29.zip) add document subtype
review, source-backed proposal approval, FAQ/procedure representations and R30
review invalidation. Nine production files; additive over the R22–R24/R29/R30
company baseline with prior evidence/AI/Docling prerequisites listed inside.
The service/repository retain the newer company OpenSearch and parent paths.
Tests remain outside the transfer. Company rollout remains unverified.
November 2 [manual-copy guidance](../../handover/future-changes.md#r31-manual-file-copy-update)
uses external extraction, then copy/merge of only FILES_TO_COPY.txt paths.
Preserve existing scripts/private Docling configuration and R30 refresh modules.
The original R31 folder and ZIP remain unchanged.

## October 28 graph traversal hang fix — independent R1

[ZIP](company_graph_reachability_r1_2026-10-28.zip) contain three production files
for affected/root-cause reachability, replacing unbounded path enumeration with
one edge read and breadth-first traversal. Direct propagation exceptions and
minimum hop counts are preserved; adds a 15-second query timeout and explicit
100,000-edge safety budget. No earlier family revisions required or incorporated;
requires the existing company Neo4j repository and driver. Stage outside the
checkout, run preflight, compare and copy only FILES_TO_COPY.txt paths. Tests
stay outside the ZIP. 25 offline tests pass; no live deployment is claimed.

ZIP retention update — October 28, 2026: the R30 and R11 ZIPs are retained.
The 13 older ZIPs were removed after byte-for-byte verification against their
preserved extracted folders. Historical ZIP names below identify revisions;
use the corresponding folders. See [cleanup verification](ZIP_CLEANUP_2026-10-27.txt).

## October 28 company migration-command layout Docling R11

[Loose transfer](company_docling_operator_migrations_r11_2026-10-28/README.md)
and matching [ZIP](company_docling_operator_migrations_r11_2026-10-28.zip)
carry five narrow production paths over Docling R9/R10. The three old
`backend/scripts/` locations are conditional cleanup candidates after live
comparison; the setup SQL plan now lives beside the migration files. The
README provides staged file-first copy and exact old-path checks. It does not
deploy R30, change schema/data, or remove folders/volumes. Prepared locally;
live company rollout remains unverified.
The current command guides are [initial setup](../../handover/initial-setup.md)
and [future changes](../../handover/future-changes.md); the archived R11 README
names their earlier locations under `handover/commands/`.

## October 27 stored-document RAG refresh R30

[Loose transfer](company_evidence_rag_refresh_r30_2026-10-27/README.md) and
[ZIP](company_evidence_rag_refresh_r30_2026-10-27.zip) contain eight new production
modules, file-first installation commands, preflight and integrity hashes.
Additive and non-cumulative over R29 and its R22–R24/company Docling baseline;
retain the R25–R28 evaluator. `python -m app.rag_refresh --dry-run` plans changes;
`--apply` refreshes active stored documents and reconciles their document index;
`--reindex` repairs projection only. Version checkpoints and private caches make
retries resumable. Reviewed sections and memory citations are guarded; incompatible
changes stop that source. No tests, private data, settings, schema changes or
container-management commands are deployed. Installing code requires a one-time
shared-image rebuild; routine refresh does not restart containers. Offline-tested
candidate, not a live rollout or measured quality improvement.

## October 22 ingestion and retrieval content quality R29

[Loose transfer](company_evidence_content_quality_r29_2026-10-22/README.md) and
[Extracted files](company_evidence_content_quality_r29_2026-10-22/README.md) contain five production
files plus staged file-first instructions, preflight and integrity/baseline
hashes. Adds filtering of known heading/date/label fragments, conservative
deduplication, grouped Docling prose with source provenance, local heading
context and sentence/word-aware splitting. Preserves the company converter
selection and R23 OpenSearch/RRF path. Additive over the evidence R22–R24 and
Docling R9/R10 application baseline; keep evaluator R25–R28. No tests, JSON
members, private data, dependencies, settings, schema or automatic re-ingestion
are included. Existing chunk filtering takes effect after deployment; new
chunking requires new preparation and identical uploads reuse their old source.
See the package verification record. Company deployment/quality remain unverified.

## October 22 compact AI judge R28

[Extracted files](company_evidence_rag_compact_judge_r28_2026-10-22/README.md) and
[loose transfer](company_evidence_rag_compact_judge_r28_2026-10-22/README.md)
carry a narrow, additive two-file evaluator overlay requiring R27 and its
baseline. Removes the 4,096-token override; the company client inherits the
configured verifier budget. Five-passage batches return only short IDs and
labels. A new rubric separates old cache entries; truncation has its own
sanitized diagnostic. Private cases, human/deterministic metrics and compact
reports remain compatible. 110 local and 116 company tests pass, two checks
skip in each; no tests/private data/settings/JSON members are packaged. Stage
outside the checkout and copy/merge only FILES_TO_COPY.txt paths. The README
includes preflight, shared-image rebuild and a one-case company smoke command.
Live deployment/model success are unverified; prior ZIPs remain unchanged.

## October 22 optional AI evaluator precision R27

[Extracted files](company_evidence_rag_ai_judge_r27_2026-10-22/README.md) and
[loose transfer](company_evidence_rag_ai_judge_r27_2026-10-22/README.md) contain
ten production files as an additive, non-cumulative overlay over R26/R25 and
their documented baseline. Report v22 adds coverage, answer MRR and separate
human/optional AI precision, using the configured verifier and private cached
judge details. No tests, case/report data, dependencies, settings, credentials
or JSON members are included. 101 local and 107 company tests pass; two
private/live checks skip in each. Stage outside the checkout and deploy only
the reviewed FILES_TO_COPY.txt paths. Live deployment/AI quality are unverified.

## October 21 compact evaluator report R26

The additive [R26 transfer](company_evidence_rag_compact_report_r26_2026-10-21/README.md)
requires R25 and its existing baseline. Three evaluator paths introduce compact
report v21: one search up to ten, checks stop on the first complete answer hit,
and hits show only the hit rank. Misses show checked ranks/missing phrases.
Verbose diagnostics remain optional. File output is silent except stderr errors.
No search retries, ranking/provider/deployment changes, tests, private data or
JSON members are included. 62 company tests pass; two private/live checks skip.
Stage outside the checkout and copy/merge only FILES_TO_COPY.txt paths. The R25
ZIP remains unchanged; live company deployment remains unverified.

## October 20 document-retrieval evaluator R25

`company_evidence_rag_answer_hit_r25_2026-10-20.zip` and its matching loose
folder are the narrow, non-cumulative evaluator update. Requires evidence
R5–R19, R22 (which incorporates R20/R21), R23/R24 and their documented
AI-agent/Docling prerequisites, or verified equivalent merged state. Five
production evaluator paths provide report v20, answer-hit/ranking metrics up
to ten results, first complete-answer rank, and backend/fallback/latency
diagnostics. The company adapter preserves existing document retrieval and
provider-neutral embeddings without constructing text or ingestion clients.
50 focused tests pass; two private/live checks skip. No tests, private cases,
reports, dependencies, secrets, app services, deployment files or data are
bundled. Stage outside the live checkout, run preflight, compare and copy/merge
only FILES_TO_COPY.txt paths. The ZIP is transport only; see the
[package README](company_evidence_rag_answer_hit_r25_2026-10-20/README.md).

Latest runtime evidence: [October 20 shared-search recovery](../archive/sessions/current-session-2026-10-20.md)
confirms a live `searchKnowledge` request using OpenSearch for documents and
memories without fallback. Historical rollout limits below describe their dated
checkpoints; exact live revision/worker state and full counts remain unaudited.
No archive or revision is created by this context-only update.

As of October 13, 2026, historical transfer folders are the retained source records. The
21 transport ZIPs were removed after every archived path and SHA256 was checked
against its matching loose folder. See
[the ZIP removal audit](zip-removal-audit-2026-10-13.json). One folder also has
three additional files; all archive contents are preserved. Historical ZIP
names below identify revisions; newer explicitly requested ZIPs are listed below.

## October 20 CSV import preview pagination - independent R1

[Loose folder](company_csv_import_preview_pagination_r1_2026-10-20) and
[Extracted files](company_csv_import_preview_pagination_r1_2026-10-20/README.md) carry three frontend
production files for five-row pages, issue-first ordering, preserved edits and
original CSV row IDs/order. This narrow overlay has no earlier family revisions
and requires the existing editable CSV import flow. Evidence-import and graph/chat
styles are preserved. FILES_TO_COPY.txt, baseline and integrity hashes, read-only
preflight and staging/compare/copy instructions are included. Tests remain outside
the ZIP; no backend files, JSON members, private settings, dependencies or data.
Local build/typecheck and tests passed; company deployment remains unverified.
Deploy the listed individual files after comparison, then rebuild only frontend.

## October 20 handover and environment examples - independent R1

[Loose folder](company_handover_env_examples_r1_2026-10-20) and
[Extracted files](company_handover_env_examples_r1_2026-10-20/README.md) contain the complete handover,
company-ready root `AGENTS.md`, and company environment examples at their correct
repository-relative locations under `COPY_TO_REPO/`. This independent R1 has no
earlier family revisions and does not incorporate/deploy any production-code
overlay. Exact requested paths, hashes, read-only preflight and staged copy
instructions are included. Private env files, tokens, certificates, tests,
JSON members, databases and dependencies are excluded. Preserve existing private
settings; generated Docling config is manager-owned. Docs/examples need no rebuild.

## October 16 single-ZIP OpenSearch implementation - evidence R22

[Loose folder](company_evidence_opensearch_single_compose_r22_2026-10-16) and
[Extracted files](company_evidence_opensearch_single_compose_r22_2026-10-16/README.md) carry all
13 production paths from evidence R20 and R21 in one cumulative transfer.
Use this package instead of applying those two ZIPs separately. R22's Compose
file lets private `backend/.env` select `EVIDENCE_SEARCH_BACKEND`; R21 had
overridden it from root `.env`. AI-agent R6 is confirmed already applied;
evidence R5–R19 and Docling R9/R10 or equivalent remain prerequisites.
The package contains an additive SQL migration, main Compose OpenSearch
service, read-only preflight and file-first rollout instructions. No secrets,
dependencies, image, tests or data are bundled. Live company deployment is
partially exercised: the user reports that the image builds, and supplied logs
show the OpenSearch node reaching green. The captured chat used long-term
memory without `searchUploadedEvidence`; effective backend environment, CA
trust, `evidence-chunks-v1` population, backfill/reingestion, and
OpenSearch-backed retrieval remain unverified.

## October 14 OpenSearch and parent/child passages - evidence R20

[Loose folder](company_evidence_opensearch_parent_chunks_r20_2026-10-14) and
[Extracted files](company_evidence_opensearch_parent_chunks_r20_2026-10-14/README.md) contain 11
production paths, an additive SQL migration, file-first deployment instructions,
read-only preflight, and SHA256 manifest. This non-cumulative overlay requires
evidence R5–R19, AI-agent orchestration R6, and Docling R9/R10 or verified
equivalent behavior. It retains company provider-neutral configuration,
multi-source memory handling and R6 operational queries. No dependencies,
private cases, credentials or data are bundled. Stage outside the live checkout,
compare files, migrate, rebuild the shared backend image, then enable
OpenSearch with the R19 retrieval benchmark. Live company behavior is unverified.

## October 16 amended main-Compose OpenSearch integration - evidence R21

[Loose folder](company_evidence_opensearch_runtime_r21_2026-10-14) and
[Extracted files](company_evidence_opensearch_runtime_r21_2026-10-14/README.md) contain two
production paths: the full company `compose.yaml` with OpenSearch integrated
and a private-runtime `.gitignore`. This amended R21 replaces the previous
optional-overlay version before company deployment; it requires R20. The
Compose file pins the user-shown Nexus Docker-group OpenSearch image at 3.6.0,
adds only a new external index-data volume, and keeps all existing services,
Docling settings and four data volumes. Preflight blocks whole-file copying
when the live Compose baseline differs, requiring manual merge instead.
No image or secret is bundled. Live company pull and Podman behavior remain
unverified.

## October 13 flexible agent data capabilities - R6

[Loose folder](company_ai_agent_tool_orchestration_r6_2026-10-13) and
[Extracted files](company_ai_agent_tool_orchestration_r6_2026-10-13/README.md) contain 24 production
files for model-selected data tools, structured queries/aggregates, capability
discovery, cited passage expansion and completeness verification. Non-cumulative;
requires AI-agent R1-R5 and the current evidence/Docling baseline described in its
README. Company provider setup, diagnostics and JSON parser are preserved.
74 focused tests passed against a company overlay. Tests and unrelated working
tree changes are excluded. This same R6 transport ZIP was recreated after the
earlier duplicate ZIP cleanup; its hash manifest now has a .txt extension so it
can be transferred and optionally renamed back to .json after extraction. Stage outside the checkout, run preflight, compare,
and deploy individual FILES_TO_COPY.txt paths. Prepared locally, not deployed.


## October 13 retrieval-only evidence evaluation — R19

[Loose folder](company_evidence_rag_retrieval_only_r19_2026-10-13) contains five changed evaluator
modules only, plus instructions, file list, preflight and hashes. Additive;
requires R5–R18 or equivalent merged state. Report v19 shows all returned ranks,
removes answer generation and repeated rank-one fields, and measures source
hits, reviewed passage precision/MRR and literal phrase coverage by cutoff.
Missing labels remain unscored; insufficient-evidence cases are inspection-only.
58 focused tests passed, two private/live checks skipped. ZIP bytes and
preflight pass. Stage outside the checkout; deploy FILES_TO_COPY.txt paths
individually after comparison. Tests/private data/secrets excluded; historical
R18 retained. Live company deployment is unconfirmed.

## October 12 evidence-RAG metrics — R18

[Loose folder](company_evidence_rag_precision_coverage_r18_2026-10-12) contains only
three evaluator production files: cases.py, runner.py and new metrics.py.
This is additive, not cumulative; requires R5-R17 or equivalent merged state.
Reviewed passage labels enable Precision@K; unlabelled results remain n/a.
Reports add combined retrieved, Rank-1 context and generated phrase coverage,
macro summaries with scored counts, passage reciprocal rank, and full returned
text/semantic/lexical/hybrid diagnostics. Rank-1 generation/pass-fail remain.
Deploy individual files from FILES_TO_COPY.txt after staging/comparison and
preflight. Rebuild backend and recreate backend and both workers. Tests and
private data/reports are excluded from the ZIP. Prepared locally, not deployed.

## October 12 session JSON correction — independent R1

[Loose folder](company_session_json_serialization_r1_2026-10-12) contains one production
file, backend/app/repositories/postgres_session_repository.py. This new independent
R1 family fixes graph-chat event/state JSON serialization of nested UUID/date
values. It does not supersede Docling R10 or change SQL/data. Existing company
session code is the baseline; compare using its read-only preflight. Deploy only
FILES_TO_COPY.txt, then rebuild backend and recreate backend and both workers.
Original failure reproduced; 18 focused tests pass. Tests are outside the transfer;
company rollout remains unverified.

## October 12 SQL correction — R10 after R9

[R10 loose folder](company_docling_postgres18_r10_2026-10-12) contains exactly two
production files: infra/sql/Dockerfile and infra/sql/postgres-entrypoint.sh.
Requires the R9 cumulative baseline (incorporating R1–R8); R10 is not cumulative.
Live data is confirmed PostgreSQL 18 at `18/docker`. This corrects R7–R9's PG16
assumption and unavailable image tag using the Nexus-listed
`0.8.6-pg18-bookworm`. Retains the same volumes and credentials; no migration,
record clearing or Docling reinstall. Missing/ambiguous/wrong-major stores fail
before initialization. Twelve shell cases pass; live Nexus build and pgvector
compatibility remain to be verified. Stage outside the checkout and copy only
FILES_TO_COPY.txt paths. R1–R9 remain unchanged.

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


Previous October 9 selection (superseded by R9): **R8 additive corrections**, requiring the R6
cumulative app source and R7 SQL folder already merged. R8 contains only six
changed/new files and its updated README; it supersedes the old R6 volume-deleting
reset. Do not blindly apply historical packages over the current source.
The user wants to retain all volumes, manually remove containers/images and
explicitly clear records. Copying/deployment/clearing has not been confirmed.

- [R8 README and loose files](company_docling_retained_volumes_r8_2026-10-09/README.md)
- [Current company progress](../archive/sessions/current-session-2026-10-09.md)


## October 9 R8 — retained volumes, records-only reset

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


## October 9 R7 — missing SQL build context add-on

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


## Historical October 9 R6 — cumulative baseline; reset superseded by R8

October 9 Docling R6 was the cumulative baseline handoff:
`company_docling_temporary_full_r6_2026-10-09.zip` and matching loose folder,
with 44 production paths. It incorporates R1–R5 except the separate Docling
Compose override, whose worker/environment changes are now in compose.yaml.
Copy the production files into the existing company repository; retain private
configuration, certificates, Dockerfiles and the whole live infra/sql directory.
That SQL build context is absent from the reference and is not fabricated here.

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


## October 9 full Docling R5 — low-space deployment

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


## October 9 full Docling R4 — missing frontend API dependency repair

`company_docling_temporary_full_r4_2026-10-09.zip` and its matching folder
supersede R3 for handoff. This cumulative package preserves all R3 production
files and adds `frontend/src/api/aiApi.ts` with `getMemoryJob`, required by
`useEvidenceImport.ts`. R3 omitted this dependency and therefore failed to build
when the live API file lacked the helper. The company snapshot already had it.
35 production paths; no runtime, migration, model or data changes. Users who
already copied R3 can copy/merge only aiApi.ts and rebuild/recreate frontend.
The README retains the short copy-first flow and names this simpler repair.
Typecheck reproduces the R3 missing-export error on an older API file; the R4
overlay passes typecheck, production build and all 12 frontend tests. R1-R3
remain preserved. JSON transport filenames, tests, secrets and data are excluded.

## October 9 full Docling temporary-runtime R3

`company_docling_temporary_full_r3_2026-10-09.zip` and its matching folder contain
the complete Docling R1/R2 source integration plus the new temporary HTTP runtime.
At the user's request, copy everything inside `COPY_TO_REPO/` into the existing
company checkout first, review/edit there, then run `bash scripts/company/docling-deploy.sh`.
The short README has three main steps. `FILES_TO_COPY.txt` lists 34 production
paths; package notes record baseline prerequisites and superseded files.
Docling/Torch/dependency caches stay under `/tmp`; app images, settings, version
records, uploads, saved artifacts and the existing four volumes remain persistent.
No old Docling ZIP must be applied first. This is cumulative for the Docling
family, not a whole-repository bootstrap. No tests, JSON transport filenames,
credentials, weights, dependencies or private data are packaged. PDF/OCR and
company deployment remain unverified; see the October 9 implementation handover.

## October 8 temporary Docling/Torch one-command smoke kit R2

`company_docling_temp_smoke_r2_2026-10-08_txt.zip` and matching folder are a complete
standalone diagnostic kit incorporating smoke R1 and the simpler launcher.
Extract directly into ~/projects/TRIAL_DIR; run start_trial.sh with Bash. It copies
scripts into /tmp, installs through configured company Nexus and tests synthetic
Torch CPU calculations and Docling MD/HTML/DOCX conversion. No earlier ZIP needed;
no app/Podman/data changes. No JSON filenames; MANIFEST.txt needs no rename.
README.md and START_HERE.txt contain updated instructions and limits. Fourteen
files, checksums and archive integrity verified; company installation unverified.

## October 8 standalone temporary Docling/Torch smoke kit R1

A text-extension transport variant is available as
`company_docling_temp_smoke_r1_2026-10-08_txt.zip` and matching folder.
It contains MANIFEST.txt instead of MANIFEST.json, with updated checksums and
rename instructions. Diagnostic scripts are identical; original R1 is preserved.

`company_docling_temp_smoke_r1_2026-10-08.zip` and the matching loose folder are
standalone diagnostics explicitly requested by the user. Extract outside the app,
in /tmp, run preflight, install via the existing HTTPS Nexus configuration, then
run synthetic Torch CPU and Docling MD/HTML/DOCX tests. Optional PDF/model tests
are separate. Runtime venv/downloads/caches stay in temporary storage; no app,
Podman or database changes. Empty FILES_TO_COPY.txt means no production deployment.
This is a new diagnostic family, not production Docling R3. Neither production
R1/R2 is required or changed. GPU-enabled Torch is accepted for a CPU-only trial;
company Linux package availability and model weights remain unverified. See its
README for exact commands and local validation limits.

## October 8 Docling direct Python R2 package

`company_docling_python_r2_2026-10-08.zip` and its matching loose folder contain
nine production files for direct Docling Python conversion in the evidence worker.
This narrow additive overlay requires Docling R1 source and all its documented
prerequisites. Apply R1 files, then R2 files, before building; do not deploy or
pull the R1 Serve service first. The derived worker image uses a separate Python
environment and a read-only local model directory; the API/memory worker retain
the shared backend image. Qwen settings, Postgres, review, confirmation and volumes
are preserved. Models and dependencies are not bundled. Stage outside the checkout,
compare/copy only FILES_TO_COPY.txt paths and follow the R2 README for provisioning,
offline checks, rebuild, migration and recreation. No tests or private files are
packaged. Company Nexus resolution, Linux image build and real PDF/OCR model
loading remain deployment checks. R1 is preserved unchanged as a prerequisite.


R2 verification completed: 79 backend tests passed, including six real offline
DOCX/PPTX/HTML/HTM/MD/Markdown conversions. Preflight passed before and after the
R2 overlay; merged Compose validated with placeholder settings. No frontend files
changed in R2. Tests remain in company_code/backend/tests and outside the ZIP.

## October 8 Docling primary-conversion R1 package

`company_docling_primary_r1_2026-10-08.zip` and the matching loose folder contain
all 22 production paths for the Docling trial on the documented company baseline.
This is an additive overlay, not a full checkout or cumulative historical package.
It retains company multi-source memory behavior and provider-neutral clients,
adds asynchronous preparation and saved conversion artifacts, and uses Compose
additions for the dedicated evidence worker and optional local CPU Docling service.
The existing main Compose file, Dockerfiles, Nexus/TLS configuration, databases
and volumes are preserved. The README names prerequisite revisions and covers
external staging, file comparison/copy, backup, migration, targeted rebuild,
verification, disk use and rollback. Only FILES_TO_COPY.txt paths are deployed;
the ZIP is transport only. Tests, private cases, credentials and data are excluded.
Sixty backend tests, twelve frontend tests, production frontend build, preflight
and static SQL/Compose checks passed. The approved internal Docling URL is pending
user screenshots; no company deployment or live OCR test has been performed.

## October 7 graph chat workspace R2 package

`company_graph_chat_workspace_r2_2026-10-07.zip` and its loose folder contain
only GraphWorkspace.tsx and graph-workspace.css as production files. This is
an additive R2 overlay requiring workspace R1 and its existing prerequisites,
not a cumulative package. It stacks the full-width graph above a full-width,
560px chat panel with pinned input, preserving tabs, sessions and graph actions.
Inspect properties scrolls to Inspector. Preflight checks R1 components at the
exact components/graph path as well as package hashes and provider-neutral
source. Stage outside the checkout; compare/copy FILES_TO_COPY.txt paths and
rebuild/recreate only frontend. No tests, backend, configuration, secrets,
dependencies or data are included. Preparation build/tests and mocked browser
checks passed; live deployment is unconfirmed.

## October 6 graph chat workspace R1 package

`company_graph_chat_workspace_r1_2026-10-06.zip` and its matching loose folder
contain a narrow additive frontend overlay: resizable graph/chat panels, pinned
input, Chat/Inspector tabs, saved-session dropdown, collapsed tool details and
responsive stacking. Node/edge inspection and down selection reconnect after
navigation. It requires AI-agent R1–R5, their existing evidence-classification
R5 baseline, and graph failure-highlighting R1 or verified equivalent merges.
Twelve production paths are listed in FILES_TO_COPY.txt; README, preflight and
manifest stay in staging outside the checkout. The evidence-import compact UI
R3 is a separate package. No tests, backend, secrets, dependencies, configuration
or data are included. Copy or merge the listed files, then rebuild/recreate only
frontend. Candidate build, 11 tests and preflight passed; live deployment is
unconfirmed.

## October 6 compact evidence-review UI R3 package

`company_evidence_compact_review_ui_r3_2026-10-06.zip` is a new transport ZIP
with a matching loose folder. It is a narrow additive evidence-import frontend
R3 overlay requiring evidence-import R1/R2, evidence-memory subject-systems
R1–R4, and evidence-classification R5 (or verified equivalent merged behavior).
Four production files provide compact paginated section summaries, a systems
overview, individual editing, bulk system assignment and collapsed memory
promotion below review. The company panel retains its multi-source memory
API contracts. FILES_TO_COPY.txt lists the only deployable paths; README,
SHA-256 manifest and read-only preflight remain staging artifacts. Tests,
backend code, configuration, secrets, data and generated bundles are excluded.
Stage outside the target checkout, compare and copy or merge individual files,
then rebuild/recreate only frontend. Live deployment is not confirmed.

## Extracted-only storage — October 5, 2026

At the user's request, all 53 ZIPs in this directory were removed after every
archive member was preserved and verified by SHA-256. Twenty archives needed
new extraction folders; twenty-nine already had matching extracted contents.
Four differed from their existing folders, so their original ZIP contents are
preserved separately in sibling folders ending `__zip_original`. Existing
folders and their additional or modified files were retained.

See [the extraction audit](archive-extraction-audit-2026-10-05.json) for each
historical ZIP name, archive hash, exact preserved folder, and member hashes.
ZIP names below are historical revision identifiers, not currently available
files. Open the corresponding extracted folder and its README. Where there is
a `__zip_original` folder, that folder represents the exact historical ZIP.
Historical unzip commands apply only if a transport ZIP is recreated.

For company handoff, transfer the folder to staging outside the target
checkout, compare its individual production paths, then follow its copy and
rebuild instructions. A ZIP can be created again from a selected folder when
needed for transport; it need not be retained here.

## Revision-series policy

For new company-targeted code, use the maintained
[transfer revision ledger](../references/transfer-revisions.md).
Each new change family starts at `R1` and later revisions increase sequentially.
Before creating a revision, read every prior R archive in that family and its
README; later archives are not automatically complete replacements. Record
whether a new revision is cumulative or additive here and in its archive README.
Legacy archive names remain historical and are not renamed retroactively.

Reviewing earlier R archives is mandatory compatibility work, but new transfer
ZIPs should contain only the newest change's necessary files by default. Add
older files only when the user explicitly requests a cumulative/full package or
when a documented tightly coupled dependency makes them necessary. State every
required earlier revision in the new archive README.

## October 5 AI-agent tool orchestration R5 package

`company_ai_agent_tool_orchestration_r5_2026-10-05.zip` is a narrow additive
overlay requiring AI-agent R1–R4 and the existing evidence-first R5 baseline.
It packages eight production files for concise answers, Overview/Systems/
Recommendations presentation, hidden browser verifier status, and confident
model route ownership. Company classifier retries and provider-neutral clients
are preserved. The loose folder includes FILES_TO_COPY.txt, file-first staging
instructions, SHA-256 manifest, and a standard-library preflight. Tests,
secrets, settings, private cases, reports, migrations, and data are excluded.
Deploy only the individual listed paths after comparing the live checkout.

## October 5 evidence-RAG answer-coverage R17 package

`company_evidence_rag_answer_coverage_r17_2026-10-05.zip` is a new transport ZIP
with a matching loose folder. It is additive, not cumulative, and requires the
existing evidence-first R5-R16 baseline. Two production files add per-rank
expected-phrase coverage, passage text, first-full-answer rank, and separate
retrieval/generation diagnostics without changing scoring or requiring
re-ingestion. Tests, private cases, reports, secrets and settings are excluded.
The folder contains FILES_TO_COPY.txt, SHA-256 manifest and read-only preflight.
Extract outside the target checkout, compare, then copy or merge only the listed
paths. Historical extracted-only storage remains unchanged.

## September 30 evidence-RAG evaluator R16 package

`company_evidence_rag_evaluator_only_r16_2026-09-30.zip` is the historical
evaluator-only R16 transfer. It is additive and requires R5–R15 already in the
company checkout. It includes only the R15 evaluator modules and the matching
pytest entrypoint expressly requested for this test, plus file-first handoff,
manifest, and preflight. It is not a substitute for R15 retrieval, filters,
service, API, or repository files; it contains no private cases or reports.

## September 28 graph failure-highlighting R1 package

`company_graph_failure_highlighting_r1_2026-09-28.zip` is the first and current
revision in the graph failure-highlighting family. This narrow frontend-only
overlay gives the investigated failed system an explicit `down` state rendered
in strong red and changes affected systems and possible root causes to amber.
It has no earlier revision prerequisites and leaves graph queries, stable IDs,
API contracts, backend code, configuration, and data unchanged. The ZIP
contains three production frontend files plus README, manifest, and preflight;
focused tests remain in the main repository and are intentionally excluded.

## September 7 graph-chat packages

Read [the session handover](../archive/sessions/current-session-2026-09-07.md)
before using these. The live investigation still failed JSON parsing after
successful graph tools; none of these archives proves that issue resolved.

- `company_ai_led_graph_routing_2026-09-07.zip`: base company routing change;
  eight source/test files, AI routing and four total outer attempts.
- `company_graph_json_parser_fix_2026-09-07.zip`: subsequent parser/test overlay.
- `company_ai_agent_safe_diagnostics_fix_2026-09-07.zip`, its `r2`, and its
  `r3` revisions: successive parser/diagnostics/test overlays. r2 adds container
  import compatibility; r3 attempts offline fixture corrections. r3 supersedes
  those diagnostics revisions but is not a replacement for the base routing
  package. No successful full r3 test run was reported; the handover records
  a remaining stale automatic-memory expectation.

The latest proposed `AITextClient.generate_text` JSON-mode replacement was
provided as a manual live-client edit, not in any ZIP. The September 8 company
snapshot records that candidate and applies JSON mode to evidence memory-draft
notes and synthesis. Do not overwrite the live client/configuration from the
snapshot. The user requested no additional Python test files for the continuing
runtime fix. Retain existing archives unchanged as historical records.

## September 7 evidence-review package

`company_evidence_section_review_resilience_2026-09-07.zip` is an additive
three-file backend/frontend overlay for mixed-DOCX evidence review. It keeps
sections editable when the AI category suggestion is malformed, incomplete, or
the model call fails; it replaces the misleading zero-confidence display with
a neutral unavailable-suggestion message and adds a collapsed 360-character
extracted preview. It does not require JSON-mode support and does not contain
an AI client, configuration, migration, test, or volume change. Compare its
three files against the live checkout, then rebuild `backend` and `frontend`
and recreate `backend`, `memory-worker`, and `frontend` as documented in its
README. This package does not prove the live deployment has been updated.

## September 8 consolidated R5 package

`company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip`
is the current consolidated overlay for R4's evidence-first routing and
document-profile RAG-v1 changes plus resilient mixed-DOCX section
classification. It supersedes R4 for deployments that need both surfaces. It
adds the provider-neutral AI client, evidence service, evidence review panel,
and CSS, and has a preflight that validates those source contracts before a
backend/frontend rebuild. It remains an overlay, not a complete repository or
proof of gateway JSON-mode support.

## September 9 evidence-RAG evaluation R6 package

`company_evidence_rag_evaluation_scope_default_system_report_r6_2026-09-09.zip`
is an additive R6 package requiring R5. It adds a placeholder-only evaluation
dataset, defaults the benchmark to `default-team` without requiring a dataset
`scopeId`, and records/prints `returnedSystemIds` from unfiltered retrieval.
It deliberately excludes the filled `evaluation_cases.json`, uploaded evidence,
and all secrets. Its placeholder sample is named `evaluation_cases.sample.json.txt`
inside the ZIP for transfer-gateway compatibility and must be renamed after
extraction. Its pytest file is included because the user explicitly
requested the updated no-scope test runner; do not replace a newer live test
without merging it first.

## September 10 evidence-RAG optional source assertion R7 package

`company_evidence_rag_optional_source_assertion_r7_2026-09-10.zip` is an
additive R7 package requiring R5 and R6. It lets positive evaluation cases
start with an empty `expectedSourceIds` list, reports retrieved source/system
IDs for review, and excludes those discovery cases from source recall until a
reviewer records the expected source. It intentionally excludes all filled
evaluation cases and uploaded evidence. The tightly coupled pytest runner is
included because it computes the corrected source-recall metric and console
status.

## September 10 evidence-RAG precision R8 package

`company_evidence_rag_precision_p1_p3_r8_2026-09-10.zip` is an additive R8
package requiring R5, R6, and R7. It excludes header-only and non-profile
document-profile chunks from ordinary retrieval, rejects low semantic-only
noise, uses focused-first evidence searches with one bounded empty-result
fallback, limits automatic agent evidence to three chunks, and adds ranking
diagnostics to evaluation results. It contains four Python files, a README,
and a preflight script; it intentionally excludes tests, migrations, data,
`.env`, credentials, certificates, and volumes.

## September 8 evidence-status UI package

`company_evidence_separate_ingestion_summary_status_r1_2026-09-08.zip` is a
frontend-only overlay for the evidence import panel. It separates evidence
ingestion status/error messages from AI draft and memory-promotion status/error
messages, placing each beside its relevant controls. It includes the current
R5-compatible panel file and should be applied after R5 or merged with newer
live panel changes. It requires only a frontend rebuild and does not change
backend services, provider settings, or volumes.

`company_evidence_r5_frontend_status_placement_r2_2026-09-08.zip` supersedes
that standalone status package. It contains the hook, R5-compatible panel, and
the companion R5 CSS together, preventing an incomplete frontend overwrite.

## September 8 evidence memory subject-systems R1 package

`company_evidence_memory_subject_systems_r1_2026-09-08.zip` is the current
additive R1 package for mixed-DOCX reuse and long-term-memory subject-system
assignment. It incorporates the R2 evidence-import frontend files and requires
the existing R5 evidence-classification overlay; it does not replace the AI
client or provider configuration. The package restores the mixed reuse payload,
adds `child_sources` to the repository, and lets reviewers verify or add the
subject systems sent with memory promotion. Run its preflight, then rebuild and
recreate backend, memory-worker, and frontend without replacing `.env` or
named volumes.

## September 9 evidence memory summary-system IDs R2 package

`company_evidence_memory_summary_system_ids_r2_2026-09-09.zip` is the current
additive R2 package in the evidence-memory subject-systems family. It requires
R1 and the existing R5 classification overlay. It passes each confirmed source
association to the editable AI memory-draft prompt, prevents generating a
draft before confirmation, keeps the promotion-system selector synchronized,
and detects both a system's stable ID and display name in uploaded evidence.
It contains only the evidence service, import panel, focused tests, and a
preflight script; it does not alter model configuration, `.env`, certificates,
TLS, migrations, or named volumes.

## September 9 evidence multi-source memory draft R3 package

`company_evidence_multi_source_memory_draft_r3_2026-09-09.zip` is the current
additive R3 package in the evidence-memory subject-systems and mixed-source
reuse family. It requires R1, R2, and the existing R5 classification overlay.
For a mixed document, it shows every detected child evidence source and selects
all of them by default. Reviewers can exclude irrelevant children before one
category-aware draft is generated; promotion retains the selected sources as
evidence references and unions their confirmed system IDs. The ZIP contains
only the current production overlay, README, and preflight script. Its focused
test remains available in the company snapshot but is deliberately excluded
from the ZIP under the transfer package-scope rule.

## September 9 evidence multi-source TypeScript R4 package

`company_evidence_multi_source_memory_types_r4_2026-09-09.zip` is the current
additive R4 frontend correction in this family. It requires R1–R3 and the R5
classification overlay. It converts untyped API values to string-only system-ID
arrays before React state updates, resolving the `unknown[]` TypeScript error
without accepting malformed IDs.

This folder retains dated ZIP archives for the separate company/Linux Coder machine. They are historical overlays and supporting artifacts, not the primary source of truth.

`company_shared_knowledge_search_r23_2026-10-19.zip` and its loose folder are
the additive shared document-and-active-memory search overlay. It requires
evidence R22, AI-agent R6, Docling R9/R10, and their documented earlier
prerequisites. The ZIP is transport only: stage it outside the checkout,
compare each of the 19 production paths in `FILES_TO_COPY.txt`, and copy or
merge those paths individually. It includes no tests, data, secrets, migration,
or volume changes. Company rollout and live search verification are pending.

`company_shared_knowledge_search_hotfix_r24_2026-10-19.zip` and its loose
folder are the narrow, non-cumulative follow-up to R23. The two production
paths break the live memory-backfill import cycle and give `memory-worker` the
same OpenSearch connection and CA mount used by backend and evidence-worker.
Its Compose file is based on R22; compare and merge any newer live edits before
copying. The ZIP carries no tests, secrets, data, migrations, or volumes.

`company_evidence_rag_evaluation_visibility_r9_2026-09-10.zip` is the
additive R9 evaluator visibility extension. It requires R5–R8 in the
evidence-first routing and document-profile RAG family. Its private benchmark
report preserves exactly what was retrieved, while the report makes clear that
the retrieval-only runner does not generate a final assistant answer.

`company_evidence_rag_top1_document_answer_r10_2026-09-10.zip` is the
additive R10 replacement for that retrieval-only evaluator. It retrieves just
Rank 1, produces a configured-model answer from that chunk alone, and excludes
graph/dependency and memory tools from the comparison.

`company_evidence_rag_evaluation_compatibility_r11_2026-09-10.zip` is the
additive R11 repair for R10 in the company container. It fixes the `/app/app`
fixture-path error and the temporary missing-`answer_generator` API mismatch.

`company_evidence_rag_compact_rank1_report_r12_2026-09-14.zip` is the additive
R12 evaluator presentation update requiring R5–R11. It keeps retrieval,
generation, and scoring unchanged while reducing each saved/printed case to
the expected answer, one Rank-1 chunk and source, its scores, and the generated
answer.

`company_evidence_rag_live_cases_path_r13_2026-09-14.zip` is the additive R13
case-file correction requiring R5–R12. The contract test validates the private
`evaluation_cases.json` and no longer requires the optional sample fixture.

`company_evidence_rag_explicit_rank1_diagnostics_r14_2026-09-14.zip` is the
additive R14 report-visibility update requiring R5–R13. Every compact case
explicitly reports its returned source ID and semantic, lexical, and hybrid
scores at the top level; no-result cases retain those fields as null values.
Retrieval, generation, and pass/fail behavior are unchanged. The archive is
prepared; deployment to the live company checkout has not been confirmed.

`company_evidence_rag_topk_filters_r15_2026-09-29.zip` is the additive R15
retrieval-evaluation extension requiring R5–R14. It preserves Rank-1-only
answer generation and strict Rank-1 pass/fail while adding reviewed standalone
retrieval queries, parameterized document type/lifecycle/source-date filters,
Recall@1/3/5, mean reciprocal rank, compact top-K diagnostics, and a
pytest-independent private runner. It contains only production/evaluator
files, README, manifest, and preflight; tests and private evaluation data are
excluded. Its `FILES_TO_COPY.txt` and README now use a file-first deployment:
stage the transfer outside the checkout, compare each listed path, then copy or
merge only those files into the live repository. The ZIP itself never belongs
inside the target checkout.

`company_qwen3_consolidated_schema_2560_r1_2026-09-14.zip` is the independent
R1 fresh-database bootstrap for company Postgres. It provides two ordered,
transactional schemas for session/long-term memory and evidence, already using
`halfvec(2560)`. Check that Postgres is attached to the intended named volume
before applying it; a workspace restart may attach a new empty Compose volume
without deleting the old populated one.

`company_persistent_database_volumes_auth_r1_2026-09-14.zip` is the
superseded R1 company deployment hardening package. Its exact external-volume
pinning remains valid, but its fresh-Neo4j password path calls an admin launcher
that cannot discover Java under the confirmed rootless Podman environment.
Do not use R1 to initialize a fresh Neo4j volume.

`company_persistent_database_volumes_auth_r2_2026-09-28.zip` is the current
cumulative replacement for that family. It retains the four exact external
volume names and direct-Java Neo4j runtime, adds durable-graphroot and volume
preparation for a new machine, and bootstraps fresh Neo4j authentication once
through interactive Cypher Shell instead of the failing `neo4j-admin` path.
It includes the matched company Nexus Dockerfile and direct shell wrapper plus
preflight and full deployment instructions. It contains no secrets, `.env`
files, database contents, migrations, tests, or application code.

`company_ai_agent_tool_orchestration_r1_2026-09-14.zip` is the independent,
additive R1 backend overlay for the AI agent tool-orchestration family. It uses
the company OpenAI Python SDK boundary for a separately configured `AI_AGENT`,
keeps the main model as the tool-free answer writer, and always sends normal
pipeline answers to the verifier. It includes the matched LangGraph workflow,
nodes, and edges; provider-neutral client/configuration files; trace and
verification helpers; a placeholder-only `.env.example`; README, manifest,
and preflight. It contains no tests, secrets, certificates, migrations, data,
or volume changes. The live `.env` must be merged, never replaced. Later
user-reported logs show that an R1-style `AI_AGENT` stage reached the live
backend, but they do not confirm that the complete R1 archive was applied as a
matched set.

`company_ai_agent_tool_orchestration_r2_2026-09-15.zip` is the additive R2
reporting and routing-compatibility overlay for that family. It requires R1
and the current R5 routing baseline. It restores detailed operator answers,
passes full recalled-memory and authoritative graph data to the tool-free
reasoning model, expands representative graph evidence to ten items, verifies
material completeness, and logs AI-agent response/failure metadata without
printing answer content or tool arguments. It also supplies the matched
five-argument service/router contract that retains backend safety overrides.
It contains no tests, `.env`, settings, secrets, certificates, migrations,
data, or deployment changes.

`company_ai_agent_tool_orchestration_r3_2026-09-15.zip` is the narrow
additive presentation-compatibility overlay for the same family. It requires
R1 and R2. It keeps AI_AGENT as the improved registered-tool selector and
evidence-brief author while restoring the exact established UI roles:
`answer` under Summary, structured `data` under Results, and `aiExplanation`
with Impact Analysis Summary, Key Observations, and Recommended Next Steps.
The verifier can revise the summary or explanation independently. It contains
only four production files plus README, manifest, and preflight; no tests,
configuration, `.env`, secrets, certificates, migrations, frontend files,
data, or deployment changes.

`company_ai_agent_tool_orchestration_r4_2026-09-30.zip` is the current narrow
additive answer-adaptivity overlay. It requires R1–R3. Simple chat and agent
questions can receive concise answers, while complex investigations retain
detailed reports. Recommended Next Steps may conditionally reuse a previously
successful fix when supported by retrieved history. The ZIP is transport only:
stage it outside the company checkout, compare live files, then copy or merge
only the three production paths in `FILES_TO_COPY.txt`. It includes README,
manifest, and preflight, but no tests, `.env`, settings, secrets, certificates,
migrations, frontend files, data, or deployment changes.

Before using an archive:

1. Read [the company context guide](../archive/sessions/README.md).
2. Compare its dated files with [the current company code snapshot](../company_code/README.md) and with the live company checkout.
3. Apply only the newer, missing changes that are compatible with the company provider-neutral setup.
4. Never replace `.env`, certificates, credentials, named volumes, or a complete company AI client/configuration directory from a transfer.

The verified loose folders are the preserved source records. Do not remove them merely because a historical ZIP name appears in this guide. Recreate a transport ZIP from a folder only when one is needed.

`company_evidence_rag_actual_cases_2026-09-01.zip` is the current additive overlay for the evidence-RAG evaluation harness. It removes the obsolete template-file test, normalizes whitespace in answer-span comparisons, and deliberately excludes the company-local `evaluation_cases.json`.

`company_langgraph_workflow_edge_fix_2026-09-01.zip` corrects an incomplete historical provider-neutral overlay that supplied the LangGraph workflow but omitted its companion edge mixin. Apply it when graph chat reports that `LangGraphInvestigationAgentRunner` lacks `_should_start_with_evidence`.

Do not reuse `company_provider_neutral_ai_cleanup_2026-09-01.zip` as a
standalone graph-chat overlay: its `workflow.py` is incomplete without a
matching `edges.py`. The corrective archive contains only the current
`edges.py`, plus instructions and a manifest; it must be applied as that one
file, followed by the documented backend and worker recreation.

`company_qwen3_embedding_4b_2560_2026-09-03.zip` is the additive embedding
storage migration. It requires pgvector 0.7.0 or newer, replaces the three
retrieval columns with `halfvec(2560)`, preserves text and identifiers, clears
only derived vectors, and provides a resumable re-embedding script. It does
not include `.env`; set the live Qwen model and dimension there before running
the script.

Do not use the `config.py` included in the Qwen embedding archive as a
standalone provider configuration replacement. The 2026-09-03 live graph-chat
diagnosis showed that the company OpenAI-compatible `AITextClient` requires
settings absent from that stale snapshot shape, including model base URL,
request timeout, and main/verifier output-token limits. Reconcile
`ai_clients.py` and `config.py` as a matched pair from the live company
checkout, while preserving its `.env`, credentials, and TLS settings.
# November 2 HTML saved-chat chooser — graph workspace R4

[ZIP](company_graph_chat_workspace_r4_2026-11-02.zip) replace the native saved-chat
popup with app-rendered text buttons after the reported R3 color fix remained
blank. Two frontend files; requires workspace R1/R2, superseding optional R3.
Build/typecheck and 25 tests pass. Fixture-backed Chrome checks verified visible
labels, keyboard/mouse IDs, focus/closing, disabled state and narrow layout;
screenshots were inspected. Company deployment remains unverified. Copy both
listed files and rebuild/recreate only frontend. Chat-continuity is separate.

## Historical November 2 CSS-only attempt — workspace R3, superseded by R4

[ZIP](company_graph_chat_workspace_r3_2026-11-02.zip) carry one stylesheet setting
explicit select/option colors and a light native color-scheme for readable saved
chat labels. Requires graph-workspace R1/R2, preserving their layout. Independent
of chat-continuity R1–R3; no memory/backend change. Build/typecheck and 22 frontend
tests pass; company browser visual acceptance remains pending. Copy the single
listed CSS file and rebuild/recreate only frontend.

# November 2 AI-selected context — chat continuity R3

[R3 ZIP](company_chat_continuity_r3_2026-11-02.zip) replace R2's phrase matcher with
an AI boolean decision before short-term-memory retrieval. Normal routing then
uses the selected session context; independent questions skip context exposure.
Requires R1 and AI-agent R1–R6; R2 is superseded and need not be installed.
Five backend files, no frontend/database/provider-setting change. 112 tests pass
on the documented company routing baseline; live selection quality and deployment
remain unverified. Stage outside the checkout and copy only listed files.

## Historical November 2 regex fallback — chat-continuity R2, superseded by R3

[R2 ZIP](company_chat_continuity_r2_2026-11-02.zip) addresses
`what will happen if aps is down` followed by `what to do next`. Four backend
files update contextual prompts and recover a misrouted next-step question only
with a recent investigation answer and grounded session IDs. Requires chat
continuity R1 plus AI-agent R1–R6; preserves R6 prompt behavior and R1 service
changes. 118 offline tests pass with the documented company routing prerequisites.
[Verified R2 ZIP](company_chat_continuity_r2_2026-11-02.zip) accompanies the loose
folder. No live deployment or long-term-memory data recovery is claimed.

# November 2 company chat continuity — independent R1

[Loose transfer](company_chat_continuity_r1_2026-11-02/README.md) contains four
production files addressing session-history eviction, general-chat saving,
assistant metadata loading and browser chat restoration. Requires the company
AI-agent R1–R6 baseline, especially R5 routing policy; no earlier revision in
this new family exists. File-first comparison/preflight instructions and hashes
are included; tests and private data are excluded. 94 backend tests pass on the
company snapshot plus its documented R5 prerequisite, and frontend build/typecheck
and 22 tests pass. No ZIP or live rollout was performed. Existing inactive-session
expiry and live long-term-memory data/search status remain separate concerns.
