# November 3: company snapshot reconciled with transfer history

## Final accepted delivery format and local skill update

The user confirmed `workflow-opencode.zip` as the correct export: the requested
`workflow` skill's SKILL.md and five references under `.opencode/skills/workflow/`,
without OpenAI agents metadata, company context, copy lists or checksum artifacts.
The earlier company-code-context exports and full-context preparation below were
scope mistakes, not the accepted skill. No company-side installation is confirmed.

The user then asked to update the LOCAL company-code-context skill to make this
format the default. The local skill and its packaging reference/helper now select
the named skill explicitly, preserve destination-relative paths, omit transfer
extras and add a README only for necessary commands/setup. It retains company
source reconciliation, local integrity checks, revision bookkeeping, JSON
transport conversion and remote NGINe Coder manual-copy safeguards. Historical
copy-list/preflight instructions remain applicable to their original packages.

Updated the owning transfer/environment/handover navigation to agree. No company
production source or snapshot refresh is needed for this packaging preference.
The accepted workflow ZIP was not changed by the local skill update. Validation
passed for skill frontmatter, a six-file workflow export, reference-byte equality,
optional README inclusion and rejection of a missing explicit skill selection.
Verification exports stayed in local temporary workspace; no new delivery or
runtime acceptance was claimed.

## Later request: move the complete workflow to OpenCode

Final installation clarification: company coding is in remote NGINe Coder, not
the local company computer, and ZIPs cannot be copied into that environment.
Unzip locally into a separate folder, then copy/paste only listed individual
files or their complete contents into matching Coder project paths. Do not
require remote ZIP upload/extraction. Run later checks/builds in Coder; installing
the skill requires no application rebuild. Preserved historical commands below
do not override this current transfer procedure.

The skill, portable-export reference/helper, environment guides, hub navigation,
transfer instructions, handover/manual-copy runbook and ledger were updated.
Workflow R2 replaces the existing skill-only ZIP with four skill files plus a
local README, copy inventory and hashes. It supplies no company source/context
trees. No production code, model/provider configuration, raw evidence, runtime
records, credentials or volumes changed. Company-side copying/loading remains
unverified. Local packaging checks are recorded in the workflow R2 ledger entry.

Scope correction: the user clarified that only the workflow skill was needed.
The final handoff is `company-code-context-skill-only.zip` (four skill files,
12,445 bytes) under transfers, without the company snapshot, history or handbook.
At the user's request, the previous full ZIP, loose directory and checksum were
deleted. The full-export account below records the superseded preparation;
it is not the final requested deliverable. Referenced company context must
already exist in the destination project. Sending/installing remain unverified.

The user requested a ZIP containing the company-code-context workflow and all
supporting context. Workflow R1 exports the whole skill under OpenCode's
`.opencode/skills/`, the company hub including snapshot/tests and retained
history, the handover handbook and supporting docs. It excludes private runtime
configuration, certificate/key files, dependencies, build outputs, caches and
nested transport packages. Historical bytes are preserved; JSON names travel
with a `.txt` suffix and are restored by a hash-verifying helper after extraction.

The canonical local skill now documents workspace-relative paths and portable
usage, with a repeatable export script. Installation uses a separate reference
workspace outside the live application checkout. FILES_TO_COPY.txt is empty;
the snapshot is for comparison, not a full production replacement. No source
refresh, new environment/model assignment, rebuild or data operation is implied.
The [workflow R1 ledger entry](../../transfers/versions.md#company_workflow_opencode_r1_2026-11-03)
owns scope, artifact names, prerequisites and status. ZIP/member integrity and
JSON restoration are packaging checks; company-side discovery, delivery and
live behavior remain unverified. Earlier application test results below retain
their original scope and were not rerun for this packaging-only change.

Packaging verification passed: skill validation, 829 ZIP members with CRC/byte
checks, 822 reference files matched to local sources, all 11 JSON names restored,
repeat restoration, deliberate changed-file rejection and ZIP SHA-256 sidecar.

## Later decision: temporary transfers and one version ledger

The user authorized retiring already reconciled transfer code copies and keeping
version context instead. `company-context/transfers/` now contains README.md,
AGENTS.md and the single maintained `versions.md`. Historical family decisions,
package READMEs, file inventories and hashes are preserved as metadata, not
another maintained ledger or a hidden production-code archive.

Before retirement, all 152 refreshed-path hashes matched. All 244 backend/app
and frontend/src file hashes remained unchanged after removing 105 transport
entries. Eleven unique diagnostic/tool/audit entries were relocated and their
bytes verified; see the [retirement audit](../maintenance/transfer-retirement-2026-11-03.md).
The company skill now requires recorded revision review rather than recovering
deleted archives. New packages must agree with the synchronized source snapshot.

The user can manually delete a new ZIP after sending it. Preparation, sending,
removal and confirmed deployment remain separate states. No sending or live
deployment was inferred from this retirement. No Git commit was created; the
latest snapshot and historical hashes alone cannot reproduce all old revisions.
Environment setup did not change; environment links were checked and relevant
version/navigation references were updated. No application behavior changed.

## Authority and scope

The user moved the source reference to `company-context/company_code/` and
requested updating it from the available transfers. The existing user-designated
snapshot is the base; transfer manifests and revision-family dependencies supply
the later candidate code. The live company checkout was not accessed. No live
deployment, database change, index repair, model request or container operation
was performed.

## Selection and reconciliation

All 101 available package references were inventoried, including R1-through-latest
family history and earlier alternatives. Pre-September-8 references establish
the already-patched baseline; diagnostic smoke kits and `__zip_original` variants
remain history. For applicable overlays, production manifests (or older explicit
source layouts) determine the included paths. Later additive files preserve their
earlier prerequisites; latest means the combined source, not the highest R number
alone.

The candidate includes evidence R5–R19 and R20–R32, AI-agent R1–R6, Docling
R9/R10/R11, persistent-volume R2, handover R2, session JSON R1, chat-continuity
R1/R3, graph-workspace R1/R2/R4, reachability R1 and CSV pagination R1.
Superseded R2 regex follow-up and workspace R3 CSS-only behavior do not override
their replacements. R32 experiments retain their off-by-default settings.

The loose R11/R30 copies and their ZIPs have no differences after normalizing
CRLF to LF. Shell wrappers and requirements use LF in the refreshed snapshot,
avoiding the known Docling dependency-fingerprint mismatch without changing the
dependency lock. All original packages remain untouched.

The newer snapshot evaluator README and compatible sample were retained rather
than overwritten by older transfer versions. Existing snapshot files outside
the applicable overlays were preserved. No private configuration, build outputs,
dependency directories or transfer helpers were copied into production source.

## Tests and verification

The assembled candidate passed **615 backend tests, 9 skipped**, **25 frontend
tests**, TypeScript checking, a Vite production build, Python compilation, and
the R32 installed-source preflight/provider scan.

Three existing test files needed reconciliation: tool-loop units isolate R23's
knowledge-search preparation (tested independently by the added shared-search
suite), prompt assertions follow the transferred R5/R6 browser formatting, and
the memory pipeline fixture injects an offline evidence repository. The latter
failure also reproduced before this refresh: the old fixture reached a real
repository and returned `automatic_evidence_linking_failed`. Production behavior
was not changed to satisfy obsolete tests. Existing shared-search, OpenSearch
and V4-ranking suites were added to the company tests; Windows provider code
was not copied.

Vite's runner config loader was used to avoid the sandbox's config-bundling
directory restriction. Frontend dependencies/build artifacts remain outside the
snapshot. Live gateway/TLS, Podman, database, index population, Docling recovery
and company-browser acceptance remain unverified.

## Provenance and next use

Read the [snapshot README](../../company_code/README.md) and
[exact package origins and hashes](../maintenance/snapshot-refresh-2026-11-03.json).
The local reversible backup is kept outside the snapshot under `.codex-work/`.
This refresh creates no transfer revision or ZIP for deployment. Compare live
files and verify private settings before any later rollout.

## Repository and handover documentation audit

The user requested an updated root README, then an audit of the codebase and
all maintained handover chapters using the update-doc and workflow skills.
The audit compared local backend/frontend source, registered API routes,
service/repository domains, workers, migrations, public configuration examples,
Compose and company operator scripts with the November 3 reconciled snapshot
and single revision ledger. Private runtime configuration was not read.

The root README is the repository entry point. The top-level `handover/` is the
maintained operator handbook; dated handbook copies inside source snapshots or
historical artifacts were not blanket-overwritten. Chapters now describe the
reconciled provenance, retired transfers, bounded reachability, R31 review and
refresh, R32 default-off ranking, company R3 session selection, R4 HTML saved-chat
chooser, provider/build differences and feature-specific acceptance checks.
The current-company-code reference's remaining post-reconciliation contradiction
was corrected without rewriting its dated historical findings.

Application source, snapshot composition, private settings, raw evidence,
revision families and live runtime state were unchanged. No new transfer ZIP,
deployment, SQL, clearing, model call or application test run is implied.
Historical snapshot test counts retain their original scope. Documentation checks passed: all 34 maintained handover Markdown files, 315
local links/anchors, balanced code fences, key route/module/test/settings/Compose
contracts and `git diff --check`. Application tests were not rerun for these
documentation-only edits; company live acceptance remains unverified.

## Company-context second pass

The user requested a second check using company-code-context and explicit
integration with the company context. Rechecked the snapshot status, selected
revision families, handbook navigation and source-contract anchors. Found that
the snapshot README still routed operators to its October bundled handbook.
Changed that entry point to the maintained top-level handbook, and added clear
reference-copy notices to the bundled README/agent guide. Company hub and
implementation references now link the current audit and operator procedures.

The snapshot's production baseline, historical inventories and raw records were
preserved. Documentation navigation changes do not create a production transfer
revision or establish deployment. Current commands still require live approved
build files, private settings and functional acceptance. Application tests and
live operations were not run for this documentation follow-up.

## Latest-sent revision retention preference

The user requested continued R numbering and one retained copy of the latest
sent revision. The company skill and transfer guide now interpret this per
existing revision family: one latest confirmed-sent ZIP, with newer unsent work
preserved until disposition. The single ledger now has a delivery summary;
unknown historical sending stays unknown. No new application revision, transfer,
deployment or artifact deletion occurred. Existing retired archives were not
recreated. Sending confirmation remains necessary to identify the first retained
latest-sent baseline; this request itself did not confirm a particular revision.

## User-reported priority deliveries

The user named "workflow opencode, companyevidence retrieval v4" as the latest
important items, adding "I think". Record final workflow-opencode.zip as
user-reported sent and evidence V4/R32 as tentative sent; exact sending dates
and installation/deployment remain unverified. The existing workflow ZIP passed
CRC/hash verification. The R32 original was already retired and was not recreated.
Continue evidence with R33 and the existing workflow R1/R2 family with R3;
status bookkeeping itself consumes no revision. Other families remain unknown.
