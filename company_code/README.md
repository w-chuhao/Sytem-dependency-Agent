# Company code snapshot — 2026-09-01

This folder is a point-in-time, source-only mirror of the user-designated latest company code: the repository working tree on 2026-09-01.

It includes the current backend, frontend, Compose files, Dockerfiles, migrations, tests, and documentation. It intentionally excludes `.git`, `.codex`, `output`, dependency directories, caches, and `.env` files so no secrets or generated artifacts are copied.

Use this folder as the primary code reference when preparing a change for the company Coder machine. Before copying anything to that machine, compare the target file with its live version because this snapshot is not proof of what is currently deployed.

Read [the company context guide](../docs/company-context/README.md) before applying changes. Historical, additive overlays are retained as ZIP files in `output/transfers/`; they are references, not automatic replacements for this snapshot.
