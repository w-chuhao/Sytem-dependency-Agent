---
name: company-code-context
description: Work safely with the company/Linux Coder source snapshot, version ledger, temporary transfer packages and handover context. Use for company-targeted code, new company context, snapshot upkeep, transfer preparation or transfer cleanup.
---

# Company code context

Use this skill for work that targets the separate company/Linux Coder environment, not for ordinary local Windows-only changes.

## Default delivery format

Use the accepted `workflow-opencode.zip` layout as the packaging default: a
small ZIP containing only the requested files in their exact destination paths.
The user unzips locally and copies/pastes files into remote NGINe Coder manually.
Do not add FILES_TO_COPY.txt, checksum files, manifests, generic installers,
preflight helpers or export tooling unless explicitly requested or essential to
the particular change. Perform integrity checks locally without shipping helpers.
Add a concise README.md only when commands or setup/prerequisite instructions are
needed. State which commands run locally versus in Coder, their working directory,
required prior revisions and any transport filename conversions. Put the exact
included production paths in that README or the local ledger, not a separate list.

For an OpenCode skill export, use `.opencode/skills/<requested-name>/SKILL.md`
and only its required references/scripts/assets. Adapt explicit invocation wording
for OpenCode and omit Codex-only `agents/openai.yaml`. Export only the named
skill from an existing directory, not this company-code-context skill by default.
Do not include company context, snapshots, handover or unrelated skills unless
explicitly requested. This local skill remains the company work/packaging guide;
editing it does not request exporting it or rebuilding earlier ZIPs.

## OpenCode and workflow portability

Paths in this skill are relative to the workspace root containing
`company-context/` and `handover/`, not the skill directory. In OpenCode, install
the complete skill directory at `.opencode/skills/company-code-context/` and ask
"Use the company-code-context skill". Keep the context hub beside the skill's
workspace. This skill-only package does not contain that hub or source snapshot;
check which reference paths exist in Coder and report missing context rather than
inventing revision history or copying the Windows application as company source.

For workflow installation and packaging, read
[references/workflow-export.md](references/workflow-export.md). Default to the
skill folder and its supporting files only. Include context, source snapshots or
tests in a workflow export only when explicitly requested. Never apply a snapshot
over a live checkout as part of installing a skill.
Other Codex skills are optional aids; if unavailable in OpenCode, perform their
relevant documentation and evidence-first cleanup steps directly.

Start at `company-context/README.md` and follow `company-context/AGENTS.md`.
The consolidated hub contains `environment/` (company setup and model rules),
`references/` (snapshot and retrieval guidance), `transfers/` (the version ledger and temporary packages),
and `archive/` (sessions, raw evidence, plans, legacy artifacts and audits).
The code snapshot is in `company-context/company_code/`; operator procedures remain in
`handover/`. Historical archives and raw notes can contain former paths; use
the hub's relocation map without rewriting those preservation copies.

## Meaning of “refer to company code”

When the user asks to refer to company code, consult both sources before answering or changing company-targeted code:

1. `company-context/company_code/` — the primary current source snapshot. Read `company-context/company_code/README.md` and then the relevant source files.
2. `company-context/transfers/versions.md` — the authoritative version ledger: revision families, prerequisites, changed paths, verification, snapshot synchronization and delivery/deployment status. Read `company-context/transfers/README.md` for the temporary-package workflow. Inspect any relevant package still present; deleted historical packages are expected and do not block work.

For a company-targeted change, also read the maintained revision ledger at
`company-context/transfers/versions.md`. It identifies the complete R-series
for a change family and its currently cumulative revision.

Compare the ledger with current snapshot source and any available package. For older decisions, consult relevant session records, retained package metadata or verified Git history when available. The latest snapshot alone cannot reproduce every old revision. Do not require retired archives or infer that their absence means missing source. Transfers may be additive; compare the live checkout too when available.

## Transfer revision series

Every new company-targeted code transfer must belong to an ascending revision
series. Use `R1` for the oldest package in a new change family and `R2`, `R3`,
and so on for later packages in that same family. Do not reuse or skip a
revision number. Existing historical archives keep their names; do not rename
them solely to fit this rule.

Before generating, revising, or packaging company code:

1. Find the relevant family in `company-context/transfers/versions.md`.
2. Review its full recorded R-series and dependencies, relevant session evidence,
   current `company-context/company_code/` source and any available package.
   Use retained metadata or verified Git history for retired packages when needed;
   do not insist on recovering deleted archives before proceeding.
3. Compare paths and contents. A later revision may be a partial overlay, not
   a replacement for all earlier code.
4. Create the next revision number only after establishing what prior revisions
   it must preserve, supersede, or explicitly depend on.

### Review broadly; package narrowly by default

Always review relevant context, recorded revision history and available transfers before making a new
company change. That review prevents regressions and identifies dependencies;
it does **not** authorize copying all earlier transfer files into the new ZIP.

By default, a new ZIP contains only the newest production-code files, plus a
README when commands/setup are needed; include preflight only when essential
to that particular change or explicitly requested. **Do not include test
files in a transfer ZIP unless the user explicitly asks to include them.**
Tests may still be created or updated in `company-context/company_code/` and used for local
verification; describe their availability in the transfer README rather than
packaging them. Its README must name the earlier R revisions that the live
checkout must already contain. Create a cumulative ZIP containing earlier
changes only when the user explicitly asks for a cumulative/full package, or
when the newest change cannot work without including a tightly coupled earlier
file. In that exceptional case, state why each carried-forward file is
required.

A new revision README must name every earlier R revision it incorporates or
requires, state whether it is cumulative, and list its exact included files.
If a package is intentionally additive, state the exact prerequisite revisions
and never imply it is standalone. Update `company-context/transfers/versions.md`
whenever a revision is created; keep `README.md` as the short workflow guide,
not a second version history.

### File-first deployment handoff

Treat a ZIP as a transport artifact, not as something to place inside or
extract over the live repository. Future transfer packages must support this
workflow:

1. Unzip on the user's local computer into a separate local folder, outside any
   project checkout. The company development environment is remote NGINe Coder;
   the user cannot copy a ZIP into it. Do not require ZIP upload or remote unzip.
2. Copy/paste the extracted individual files or file contents into Coder,
   preserving relative paths. If needed, create matching directories in the
   Coder editor and paste each complete file. For production transfers, first
   stage loose files outside the live checkout in Coder when practical.
3. Compare the listed change files with the live checkout and merge conflicting
   edits. Keep local extraction paths distinct from remote Coder paths.
4. Apply only the requested repo-relative paths shown in the extracted folder
   structure and README when present. For skills, copy only the requested
   `.opencode/skills/<name>/` tree. Leave any package README locally.
5. Run verification and any application rebuild from the remote Coder checkout,
   never the local extraction folder. Skill-only changes need no app rebuild.

Do not instruct the user to copy a ZIP into the target repository. Do not use
an archive extraction command whose destination is the target repository.

Do not generate a separate copy-list file by default. Keep production files at
their repo-relative paths; document prerequisites, scope and required commands
in the README when needed. Existing historical packages may have FILES_TO_COPY.txt
or preflight instructions; honor their documented scope without making those
extra files a requirement for new packages.

Company transfer attachments can block `.json` filenames. Before creating a
transfer ZIP, carry required JSON files with a `.txt` suffix at the same
repo-relative path (for example, `package.json.txt`, `package-lock.json.txt`,
or `MANIFEST.txt`) and preserve their contents. In the README, identify which
files the recipient must rename to `.json` before using or deploying them.
Verify locally that the ZIP has no `.json` members. If a requested/essential
preflight uses a manifest, accept its transported `.txt` name; do not generate
either helper merely to satisfy a packaging convention.
When pasting a transported `.json.txt` file into Coder, create its final `.json`
filename there; keep the extracted local transport file unchanged.

Include comparison and copy instructions in the transfer README tailored to
the package's actual files and target environment. Check for conflicting live
edits before overwriting files.

If a comparison shows newer or conflicting live edits, instruct the user to
merge that file instead of overwriting it. Tailor rebuild and
verification commands to the copied files: backend/worker changes require the
shared backend rebuild described below; frontend-only changes should rebuild
and recreate only the frontend unless a documented dependency requires more.

When handing off a completed transfer, link both the loose transfer directory
and its ZIP when available. State clearly that deployment uses the individual
files at their preserved relative paths. Unzip locally, then copy/paste those
files into remote Coder; the ZIP itself stays outside Coder.

## Required context

Start with `company-context/README.md`. Paths below are relative to
`company-context/` unless explicitly prefixed with `docs/`. Read the relevant
maintained guide first; consult dated history or original evidence when needed:

- Coder/Podman, Dockerfile, Compose, TLS, volume, or deployment work: `environment/coder-environment.md` and relevant original evidence in `archive/raw/other_machine_environment.md`.
- Model clients, provider migration, Qwen, GPT-OSS, MXBai, embedding dimensions, or AI settings: `environment/ai-provider-and-models.md` and relevant original evidence in `archive/raw/context.md`.
- RAG quality, evidence ingestion, citations, or evaluation cases: `references/rag-and-evaluation.md` and repository-root `docs/future-rag-improvements.md`.
- Snapshot provenance or current working-tree changes: `references/current-company-code.md` and the relevant latest dated session linked from `archive/sessions/README.md`.
- Transfer packaging or revision selection: `transfers/versions.md`; review the
  full recorded family history, dependencies and any relevant package still present.
- Graph-chat retries, DeepSeek JSON failures, or September 7 transfers: `archive/sessions/current-session-2026-09-07.md`. It distinguishes verified runtime code from the pending JSON-mode client replacement and records test limitations.
- Historical design plans: `archive/plans/`; original other-machine artifacts: `archive/legacy/README.md`; folder-move and deduplication evidence: `archive/maintenance/README.md`. These are historical references, not routine setup instructions.

Raw Markdown files are verbatim preservation copies. Do not simplify, overwrite, or use their historical commands as instructions without checking the current live environment.

## Company invariants

- **Never generate, copy, or preserve Gemini-specific code for the company machine.** Company code must use only the provider-neutral `AITextClient` and `AIEmbeddingClient` interfaces, `AI_*` settings, and the OpenAI-compatible client path. Before packaging or deploying company code, scan the live target source for `GeminiTextClient`, `GeminiEmbeddingClient`, `GEMINI_`, `google-genai`, and `langchain-google-genai`; resolve every active-source match before rebuilding. Historical raw handovers and data-migration literals are the only exceptions and must be clearly isolated from deployable code.
- Preserve live text-model assignments (September 7: DeepSeek main, Qwen verifier). The current documented embedding target is Qwen3-Embedding-4B with 2560 dimensions; MXBai/1024 notes are historical. Do not infer embedding deployment from text-model logs.
- Preserve TLS verification, company Nexus configuration, `.env` files, credentials, and CA certificates. Never copy secrets into the snapshot, transfer artifacts, or Git.
- Preserve named Postgres, Neo4j, and evidence-upload volumes. Do not use `-v`, volume pruning, `podman system reset`, or host-wide destructive cleanup without explicit user authorization.
- For company backend or memory-worker source changes, rebuild the shared backend image and recreate both consumers:

  ```text
  docker compose build --no-cache backend
  docker compose up -d --force-recreate --no-deps backend memory-worker
  ```

  Check the relevant Coder chapter for exceptions and verification commands. The `docker compose` wrapper is Podman Compose 1.0.6, not full Docker Compose.

## Maintaining the reference

### Required upkeep during company work

Whenever company-targeted code is generated or changed, a transfer is prepared
or revised, or new company context/evidence is received, review the relevant
maintained context and update every affected guide as part of the same task.
Do not wait for a separate request to refresh context or the source snapshot.
This applies to company work covered by this skill; ordinary Windows-only
changes do not automatically become company changes.

- Review `company-context/environment/` for changes to setup, Coder/Podman,
  Docling, OpenSearch, databases, storage, TLS/Nexus, configuration, providers,
  models or recovery. Update the relevant environment chapter when affected,
  even if the task primarily changes application code.
- Review `company-context/references/` for affected snapshot provenance,
  retrieval/evaluation behavior and revision dependencies. Update the owning
  references, relevant operator instructions under `handover/`, and navigation
  or agent guides when their instructions or paths change. Update the revision
  single ledger at `company-context/transfers/versions.md` whenever a revision
  is created or its synchronization/delivery/deployment status changes.
- Record new decisions, incident evidence, verification and pending live checks
  in the dated session handover and link it from the session index. Preserve
  original raw notes and recorded historical evidence; correct maintained guidance instead.
  Old transport packages are disposable under the cleanup workflow below.
  Update only relevant context, keeping current guidance concise and historical
  observations clearly dated. Source preparation and local tests never establish
  live deployment or recovery.
- For code changes, **update `company-context/company_code/` as well as the
  transfer files**. Keep the snapshot's affected production files, necessary
  dependencies, tests, configuration examples and documentation consistent with
  the final company candidate. Merge with existing snapshot edits; do not leave
  the implementation only in staging or a ZIP. Preserve company adaptations,
  private configuration and unrelated work.
- Build the narrow transfer from that reconciled candidate. Verify its deployed
  file contents agree with the snapshot after documented transport conversions
  such as `.json.txt` renaming and Linux line-ending normalization. Keep tests
  in the snapshot and exclude them from packages unless explicitly requested.
  Run relevant checks against the updated company source, update its README's
  provenance/status when changed, and report the code and context paths updated
  plus any unverified live behavior. Do not claim completion while required
  snapshot or context synchronization remains outstanding; state any blocker.

### Full snapshot refresh

When asked to refresh the complete company reference:

1. Confirm which source is the latest company candidate; do not assume the local working tree is current.
2. Create or refresh `company-context/company_code/` from that source, including backend, frontend, Dockerfiles, Compose files, migrations, tests, and documentation. Exclude `.git`, `.codex`, `output`, the root `company-context/` archive hub, dependency directories, caches, `.env`, and other credentials.
3. Update the snapshot README with date, provenance, scope, and exclusions.
4. Preserve raw context as exact Markdown copies under `company-context/archive/raw/`; maintain current environment guidance under `company-context/environment/` and implementation guidance under `company-context/references/`.
5. Update `company-context/archive/sessions/current-session-YYYY-MM-DD.md` with the authority decision and relevant code-change areas, and link it from the session index. Keep future packages under `company-context/transfers/`; do not recreate the former `notes/`, `legacy/`, or `maintenance/` roots or the old roots under `docs/` and `output/`.

## Transfer cleanup

`company-context/company_code/` owns current company source;
`company-context/transfers/versions.md` owns version metadata. The transfers
folder is temporary delivery space, not a historical code archive.

- For each new revision, synchronize and test the company snapshot first, record
  purpose, exact production paths, prerequisites, additive/cumulative status,
  verification, artifact name/hash and snapshot provenance in the local ledger;
  do not add checksum artifacts to the ZIP for this bookkeeping. Record
  an existing verified Git commit/tag when available; otherwise say not recorded.
  Do not automatically commit unrelated work. Never promise historical rollback
  from a latest-only snapshot without preserved source history.
- Continue ascending R numbers within each existing family after cleanup. New
  code revisions use the next number; status/policy updates do not consume one.
- Maintain a delivery summary in `versions.md`: family, latest prepared revision,
  latest confirmed-sent revision/date, pending or delivery-unknown revisions,
  deployment evidence and retained ZIP path. Preserve earlier revision metadata.
- Keep one ZIP of the latest confirmed-sent revision per family, without duplicate
  loose delivery folders after verification. Preserve newer unsent packages until
  sent, explicitly cancelled or superseded by a recorded decision. A newer prepared
  revision must not displace the last confirmed-sent ZIP.
- Mark sent only from explicit user confirmation or delivery evidence, recording
  the date when known. Prepared, sent and confirmed deployed remain separate.
  Missing artifacts or snapshot reconciliation do not establish delivery. Mark
  historical gaps unknown, not sent or definitely unsent.
- After a newer revision is confirmed sent, retain its verified ZIP and retire
  that family's older sent ZIP/duplicate staging after recording scope, hashes
  and prerequisites. Preserve unique diagnostics and unresolved differences.
  An additive ZIP is not a complete company backup.
- Already retired exact packages remain absent unless original source can be
  recovered and verified. Never reconstruct a supposedly sent revision from the
  latest candidate. If the user removes the retained ZIP, record its absence
  without erasing confirmed delivery history.
- Do not create a second maintained ledger or repopulate old transfer folders.
  Generate a new package from current snapshot paths when requested, clearly
  stating its current baseline; do not call that an exact historical package
  unless the original revision's source was recovered and verified.

Use the repository cleanup and documentation workflows when they apply. Never replace live company code, push changes, run deployment commands, or remove data without the user's authority.
