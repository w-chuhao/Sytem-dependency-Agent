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

Compare file contents and dates. Transfers may be historical or additive; do not treat a ZIP as automatically newer or as a full replacement for the snapshot. If the live company checkout is available, compare it too before applying files.

## Required context

Start with `docs/company-context/README.md`. Read only the relevant focused chapter and raw note under `docs/company-context/raw/`:

- Coder/Podman, Dockerfile, Compose, TLS, volume, or deployment work: `coder-environment.md` and `raw/other_machine_environment.md`.
- Model clients, provider migration, Qwen, GPT-OSS, MXBai, embedding dimensions, or AI settings: `ai-provider-and-models.md` and `raw/context.md`.
- RAG quality, evidence ingestion, citations, or evaluation cases: `rag-and-evaluation.md` and `docs/future-rag-improvements.md`.
- Snapshot provenance or current working-tree changes: `current-company-code.md` and `current-session-2026-09-01.md`.

Raw Markdown files are verbatim preservation copies. Do not simplify, overwrite, or use their historical commands as instructions without checking the current live environment.

## Company invariants

- Company code uses provider-neutral `AITextClient` and `AIEmbeddingClient`, Qwen/GPT-OSS text routing, and native 1024-value MXBai embeddings. Do not reintroduce Gemini names, settings, labels, migrations, UI text, or clients.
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
