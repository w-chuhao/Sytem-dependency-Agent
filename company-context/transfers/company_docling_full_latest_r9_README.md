# Final compiled Docling changes — R9

This includes **all 50 latest Docling production files**: frontend, backend,
conversion/runtime scripts, three SQL schema files, SQL/Neo4j infrastructure and
the single Compose configuration. It incorporates Docling R1–R8 with R8's final
retained-volume behavior. You do not need to copy any earlier Docling ZIP first.
This is an overlay for your existing company app, not an entire repository.

## 1. Check the correct repository FIRST

Open a terminal in the actual company repository you intend to run. Check:

```bash
pwd
git rev-parse --show-toplevel
```

Confirm the reported checkout is the correct project. Do not assume a folder
named `systems` is the right one just because it has backend/frontend folders.
It must contain your existing backend/frontend Dockerfiles, frontend package.json,
company source and private configuration. If it is not a Git checkout, verify
its exact path manually before copying. Keep the correct checkout's `.env`,
backend/.env, infra/sql/postgres.env, certificates and Nexus configuration.

## 2. Copy the compiled files

Extract the ZIP outside the checkout. Copy **everything inside `COPY_TO_REPO/`**
into the CORRECT repository, merging folders and replacing matching files.
Do not put the COPY_TO_REPO folder itself inside the repository. Merge any newer
company edits when replacing files. FILES_TO_COPY.txt lists the exact 50 paths.
This package includes the missing aiApi.ts API helper and the extensionless
import confirmed working by you.

The included compose.yaml is the combined configuration. Remove/archive the old
compose.docling.yaml if present; future commands use only compose.yaml.

If infra/sql/postgres.env is missing, copy postgres.env.example to postgres.env
and replace its placeholder. Use the EXISTING stored Postgres password, matching
backend POSTGRES_DSN for postgres/postgres at localhost:5434. Keep the existing
Neo4j password in root .env. Environment changes do not reset stored passwords.
Do not transfer private env files or real passwords back in a ZIP.

## 3. Your requested rebuild and records-only reset

Run while nobody is importing. Manually remove this project's containers/images
to free space, but **keep every volume**. The project containers are backend,
memory-worker, evidence-worker, frontend, postgres and neo4j. Do not remove/prune
volumes, use down -v, or run a host-wide Podman reset.

From the CORRECT repository root:

```bash
bash scripts/company/fresh-setup.sh --check
bash scripts/company/fresh-setup.sh --clear-databases
```

This keeps the same four named volumes, rebuilds the images, checks existing
database stores, clears application SQL records and the Neo4j graph, applies
the schemas and starts/checks the app. **Records are permanently erased**;
there is no automatic backup. Passwords, schema/category seeds and uploaded
files remain. Reimport your systems/documents afterward; no automatic re-ingestion
runs. If it fails, fix the issue and rerun the same command; retry state skips
clearing after that stage has completed. Never use the obsolete --reset-project.

Plain `bash scripts/company/fresh-setup.sh` rebuilds with retained volumes WITHOUT
clearing records. Setup requires existing stores and will stop rather than create
new empty volumes. It supports PostgreSQL 16 only; missing/ambiguous/different-major
data needs investigation. More details are in OPERATION_DETAILS.md.

## 4. Normal updates and workspace restarts

Frontend updates:

```bash
docker compose build frontend
docker compose up -d --force-recreate --no-deps frontend
```

Backend/worker updates:

```bash
docker compose build backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
```

When /tmp disappears or the workspace restarts:

```bash
bash scripts/company/docling-runtime.sh start
docker compose up -d
```

Docling runs directly on the host under /tmp, not inside a Compose container.
Its small private .runtime-records configuration stays persistent. PDF/OCR needs
approved weights; MD/HTML/DOCX are the initial supported company trial formats.

Existing app/database images, retained data and build layers still need to fit.
Graph clearing does not necessarily shrink Neo4j files, and upload files retain
their space. Actual company Nexus image availability and deployment are unverified.
