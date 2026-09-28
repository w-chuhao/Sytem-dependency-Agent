# Company code snapshot — 2026-09-01

September 7 status: this base now includes targeted routing/parser/diagnostic
edits; it is not a new full live snapshot. The live OpenAI-compatible text
client differs from `backend/app/services/ai_model/ai_clients.py` here. Do not
copy that stale client to company. The JSON-mode method supplied in chat is
pending verification and is not in the snapshot or transfer ZIPs. Read the
[session handover](../docs/company-context/current-session-2026-09-07.md).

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
