---
name: company-code-context
description: Work safely with this repository's separate company/Linux Coder code reference, snapshots, transfers, and handover context. Use when the user asks to refer to company code, prepare company-targeted changes, refresh company context, or reconcile company transfer archives.
---

# Company code context

Use this skill for work that targets the separate company/Linux Coder environment, not for ordinary local Windows-only changes.

## Meaning of “refer to company code”

When the user asks to refer to company code, consult both sources before answering or changing company-targeted code:

1. `company_code/` — the primary current source snapshot. Read `company_code/README.md` and then the relevant source files.
2. `output/transfers/` — dated ZIP archives and any remaining non-duplicate source folders. Read `output/transfers/README.md`, identify the relevant archive, and inspect its README and files.

For a company-targeted change, also read the maintained revision ledger at
`docs/company-context/transfer-revisions.md`. It identifies the complete R-series
for a change family and its currently cumulative revision.

Compare file contents and dates. Transfers may be historical or additive; do not treat a ZIP as automatically newer or as a full replacement for the snapshot. If the live company checkout is available, compare it too before applying files.

## Transfer revision series

Every new company-targeted code transfer must belong to an ascending revision
series. Use `R1` for the oldest package in a new change family and `R2`, `R3`,
and so on for later packages in that same family. Do not reuse or skip a
revision number. Existing historical archives keep their names; do not rename
them solely to fit this rule.

Before generating, revising, or packaging company code:

1. Find the relevant family in `docs/company-context/transfer-revisions.md`.
2. Read every available revision from `R1` through the latest revision, plus
   each archive README and the current `company_code/` counterpart.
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
Tests may still be created or updated in `company_code/` and used for local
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
`output/transfers/README.md` whenever a new R revision is created.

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

The transfer README must provide concrete commands based on its actual file
list. Use explicit staging and target variables and show both comparison and
copy steps. A suitable Linux/Coder pattern is:

```sh
TRANSFER_DIR=/path/to/extracted-transfer
TARGET_REPO=/home/coder/projects/cs-innovation

while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

If a comparison shows newer or conflicting live edits, instruct the user to
merge that file instead of running the copy loop unchanged. Tailor rebuild and
verification commands to the copied files: backend/worker changes require the
shared backend rebuild described below; frontend-only changes should rebuild
and recreate only the frontend unless a documented dependency requires more.

When handing off a completed transfer, link both the loose transfer directory
and its ZIP when available. State clearly that deployment uses the individual
paths from `FILES_TO_COPY.txt`; the ZIP is only for carrying the folder to the
company computer.

## Required context

Start with `docs/company-context/README.md`. Read only the relevant focused chapter and raw note under `docs/company-context/raw/`:

- Coder/Podman, Dockerfile, Compose, TLS, volume, or deployment work: `coder-environment.md` and `raw/other_machine_environment.md`.
- Model clients, provider migration, Qwen, GPT-OSS, MXBai, embedding dimensions, or AI settings: `ai-provider-and-models.md` and `raw/context.md`.
- RAG quality, evidence ingestion, citations, or evaluation cases: `rag-and-evaluation.md` and `docs/future-rag-improvements.md`.
- Snapshot provenance or current working-tree changes: `current-company-code.md` and the latest dated session note linked by the context README.
- Transfer packaging or revision selection: `transfer-revisions.md`, then every
  R revision in the selected family from `R1` through its latest revision.
- Graph-chat retries, DeepSeek JSON failures, or September 7 transfers: `current-session-2026-09-07.md`. It distinguishes verified runtime code from the pending JSON-mode client replacement and records test limitations.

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
2. Create or refresh `company_code/` from that source, including backend, frontend, Dockerfiles, Compose files, migrations, tests, and documentation. Exclude `.git`, `.codex`, `output`, dependency directories, caches, `.env`, and other credentials.
3. Update the snapshot README with date, provenance, scope, and exclusions.
4. Preserve raw context as exact Markdown copies under `docs/company-context/raw/`; add/update concise navigation chapters rather than losing historical detail.
5. Update `docs/company-context/current-session-YYYY-MM-DD.md` with the authority decision and relevant code-change areas.

## Transfer cleanup

Do not delete a transfer merely because its contents look similar. First compare every file path and byte hash between an extracted transfer folder and its corresponding ZIP. Only with user authorization may you delete an extracted folder proven exactly identical to its ZIP; retain the ZIP and document that it is historical. Keep any non-identical folder until reconciled.

Use the repository cleanup and documentation workflows when they apply. Never replace live company code, push changes, run deployment commands, or remove data without the user's authority.
