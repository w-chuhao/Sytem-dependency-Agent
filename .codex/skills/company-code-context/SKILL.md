---
name: company-code-context
description: Work safely with this repository's separate company/Linux Coder code reference, snapshots, transfers, and handover context. Use when the user asks to refer to company code, prepare company-targeted changes, refresh company context, or reconcile company transfer archives.
---

# Company code context

Use this skill for work that targets the separate company/Linux Coder environment, not for ordinary local Windows-only changes.

Start at `company-context/README.md` and follow `company-context/AGENTS.md`.
The consolidated hub contains `environment/` (company setup and model rules),
`references/` (snapshot, retrieval and revision ledger), `transfers/` (packages),
and `archive/` (sessions, raw evidence, plans, legacy artifacts and audits).
The code snapshot is in `company-context/company_code/`; operator procedures remain in
`handover/`. Historical archives and raw notes can contain former paths; use
the hub's relocation map without rewriting those preservation copies.

## Meaning of “refer to company code”

When the user asks to refer to company code, consult both sources before answering or changing company-targeted code:

1. `company-context/company_code/` — the primary current source snapshot. Read `company-context/company_code/README.md` and then the relevant source files.
2. `company-context/transfers/` — dated ZIP archives and any remaining non-duplicate source folders. Read `company-context/transfers/README.md`, identify the relevant archive, and inspect its README and files. ZIP-only packages are intentional; inspect their members or extract into review staging outside the live checkout.

For a company-targeted change, also read the maintained revision ledger at
`company-context/references/transfer-revisions.md`. It identifies the complete R-series
for a change family and its currently cumulative revision.

Compare file contents and dates. Transfers may be historical or additive; do not treat a ZIP as automatically newer or as a full replacement for the snapshot. If the live company checkout is available, compare it too before applying files.

## Transfer revision series

Every new company-targeted code transfer must belong to an ascending revision
series. Use `R1` for the oldest package in a new change family and `R2`, `R3`,
and so on for later packages in that same family. Do not reuse or skip a
revision number. Existing historical archives keep their names; do not rename
them solely to fit this rule.

Before generating, revising, or packaging company code:

1. Find the relevant family in `company-context/references/transfer-revisions.md`.
2. Read every available revision from `R1` through the latest revision, plus
   each archive README and the current `company-context/company_code/` counterpart.
3. Compare paths and contents. A later revision may be a partial overlay, not
   a replacement for all earlier code.
4. Create the next revision number only after establishing what prior revisions
   it must preserve, supersede, or explicitly depend on.

### Review broadly; package narrowly by default

Always review all relevant context and R-tagged transfers before making a new
company change. That review prevents regressions and identifies dependencies;
it does **not** authorize copying all earlier transfer files into the new ZIP.

By default, a new ZIP contains only the newest production-code files, plus a
README and preflight needed to apply those files safely. **Do not include test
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
and never imply it is standalone. Update both the revision ledger and
`company-context/transfers/README.md` whenever a new R revision is created.

### File-first deployment handoff

Treat a ZIP as a transport artifact, not as something to place inside or
extract over the live repository. Future transfer packages must support this
workflow:

1. Transfer the ZIP or loose transfer folder to a staging directory outside
   the target checkout.
2. Extract there when a ZIP is used.
3. Compare the listed change files with the live checkout.
4. Copy or manually merge only those repo-relative change files into the
   target repository.
5. Run rebuild and verification commands from the target repository.

Do not instruct the user to copy a ZIP into the target repository. Do not use
an archive extraction command whose destination is the target repository.

Every new transfer must include `FILES_TO_COPY.txt`. It must contain only the
repo-relative production files intended for the target checkout, one path per
line. Do not put `README.md`, manifests, preflight helpers, tests, private case
files, reports, secrets, or transfer-only artifacts in this list unless the
user explicitly asked to deploy one of them.

Company transfer attachments can block `.json` filenames. Before creating a
transfer ZIP, carry required JSON files with a `.txt` suffix at the same
repo-relative path (for example, `package.json.txt`, `package-lock.json.txt`,
or `MANIFEST.txt`) and preserve their contents. In the README, identify which
files the recipient must rename to `.json` before using or deploying them.
Make preflight accept the transported `.txt` manifest, and verify the ZIP has no
`.json` members. Keep transfer-only manifests out of `FILES_TO_COPY.txt`.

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
paths from `FILES_TO_COPY.txt`; the ZIP is only for carrying the folder to the
company computer.

## Required context

Start with `company-context/README.md`. Paths below are relative to
`company-context/` unless explicitly prefixed with `docs/`. Read the relevant
maintained guide first; consult dated history or original evidence when needed:

- Coder/Podman, Dockerfile, Compose, TLS, volume, or deployment work: `environment/coder-environment.md` and relevant original evidence in `archive/raw/other_machine_environment.md`.
- Model clients, provider migration, Qwen, GPT-OSS, MXBai, embedding dimensions, or AI settings: `environment/ai-provider-and-models.md` and relevant original evidence in `archive/raw/context.md`.
- RAG quality, evidence ingestion, citations, or evaluation cases: `references/rag-and-evaluation.md` and repository-root `docs/future-rag-improvements.md`.
- Snapshot provenance or current working-tree changes: `references/current-company-code.md` and the relevant latest dated session linked from `archive/sessions/README.md`.
- Transfer packaging or revision selection: `references/transfer-revisions.md`, then every
  R revision in the selected family from `R1` through its latest revision.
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

When asked to refresh company tracking:

1. Confirm which source is the latest company candidate; do not assume the local working tree is current.
2. Create or refresh `company-context/company_code/` from that source, including backend, frontend, Dockerfiles, Compose files, migrations, tests, and documentation. Exclude `.git`, `.codex`, `output`, the root `company-context/` archive hub, dependency directories, caches, `.env`, and other credentials.
3. Update the snapshot README with date, provenance, scope, and exclusions.
4. Preserve raw context as exact Markdown copies under `company-context/archive/raw/`; maintain current environment guidance under `company-context/environment/` and implementation guidance under `company-context/references/`.
5. Update `company-context/archive/sessions/current-session-YYYY-MM-DD.md` with the authority decision and relevant code-change areas, and link it from the session index. Keep future packages under `company-context/transfers/`; do not recreate the former `notes/`, `legacy/`, or `maintenance/` roots or the old roots under `docs/` and `output/`.

## Transfer cleanup

Do not delete a transfer merely because its contents look similar. First compare every file path and byte hash between an extracted transfer folder and its corresponding ZIP. Only with user authorization may you delete an extracted folder proven exactly identical to its ZIP; retain the ZIP and document that it is historical. Keep any non-identical folder until reconciled.

Use the repository cleanup and documentation workflows when they apply. Never replace live company code, push changes, run deployment commands, or remove data without the user's authority.
