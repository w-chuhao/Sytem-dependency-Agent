# Company Docling — fresh setup R6

This is the cumulative Docling R1–R6 source package for your **existing company
repository**, not an entire repository. One `compose.yaml` now contains all six
container services. Docling runs separately on the Coder host under `/tmp`.

## 1. Keep these files before cleaning

Do not delete your repository. Keep these existing company files:

- Root `.env` (including `NEO4J_PASSWORD` and company Compose settings).
- `backend/.env` (database connections, existing AI models/2560-dimension embeddings).
- The whole `infra/sql/` directory, including `Dockerfile`, initialization files
  and `postgres.env`. It is absent from our snapshot and is NOT supplied here.
  Its PostgreSQL image must include pgvector with halfvec support (0.7+).
- Backend/frontend Dockerfiles, package manifests, company CA files and Nexus
  configuration. Keep their current company settings.
- `backend/app/evaluation_test/evidence_rag/evaluation_cases.json`, if present:
  the existing Compose mount still uses it; do not put private data in this ZIP.
- Any source/data/configuration you want to retain or back up outside Podman.

Resetting the project volumes permanently deletes graph data, sessions, memories,
ingestion jobs and uploads. There is NO automatic backup in reset mode. Export
anything you want to keep first. Other projects are outside this script's scope.

## 2. Copy and replace

Extract the ZIP outside your repository. Copy **everything inside `COPY_TO_REPO/`**
into your existing repository, keeping the folder structure and replacing the
matching files. Do not copy the enclosing `COPY_TO_REPO` folder itself.
Review any newer company edits when merging. `FILES_TO_COPY.txt` lists every path.

This replaces `compose.yaml` with the combined configuration. Keep the exact
four `cs-innovation_...` external volume names. If your live Compose has additional
company settings, merge them into this combined file before running anything.
The former `compose.docling.yaml` is no longer needed: remove/archive that one
file after copying. Do not pass it to future Compose commands.

If you already copied R5, changed/new paths are:

- `compose.yaml`
- `scripts/company/compose.sh`
- `scripts/company/docling_runtime/deploy.py`
- `scripts/company/fresh-setup.sh`
- `scripts/company/docling_runtime/setup.py`
- `backend/migrations/company_backend_memory_schema_2560.sql`
- `backend/migrations/company_frontend_evidence_schema_2560.sql`
- `infra/neo4j/Dockerfile`
- `infra/neo4j/bootstrap-fresh-volume.sh`
- `infra/neo4j/neo4j-direct-entrypoint.sh`
- `infra/neo4j/cypher-shell-direct.sh`

## 3. Check, then clean and install

Run these from your repository root (for example `~/projects/systems`):

```bash
bash scripts/company/fresh-setup.sh --check
```

This checks retained files/tools and persistent Podman storage without starting
services or deleting data. Fix missing files before continuing.

For your intentional fresh start, run:

```bash
bash scripts/company/fresh-setup.sh --reset-project
```

**This command permanently deletes this project's database/upload volumes.**
Use it only for the initial reset. It checks the converter and Compose configuration
first, refuses unexpected mounts/shared image or volume users, stops/removes the
six named project containers, removes their captured images and four exact volumes,
then creates fresh volumes and builds Postgres, Neo4j, backend and frontend.
Both workers reuse the backend image. It performs no host-wide pruning/reset.

Neo4j's company bootstrap will ask you to choose a password. Enter the **same
private password already set as `NEO4J_PASSWORD` in your root `.env`**. The bootstrap
starts a temporary server because this company's direct Java entrypoint needs a
one-time fresh-volume initialization.

The script starts the databases, applies the full memory schema, full evidence
schema and Docling migration in that order, then starts/checks the app and workers.
The graph is empty; reimport systems/dependencies and reupload documents.

If you already removed the project containers/images/volumes, install without
another reset:

```bash
bash scripts/company/fresh-setup.sh
```

If installation fails after `RESET COMPLETE`, inspect the reported issue and retry
**without `--reset-project`**. If cleanup stops before that message, inspect and
finish the initial reset first; a plain install does not finish deleting old data.
The private progress marker allows unfinished setup to resume. Do not use fresh
setup for normal source updates. The remaining data/new images and build layers
still need to fit; a fresh reset cannot guarantee enough capacity.

## 4. Check the result

```bash
docker compose ps
bash scripts/company/docling-runtime.sh status
bash scripts/company/docling-runtime.sh smoke
```

Import systems/dependencies, then upload a new MD/HTML/DOCX, review it, confirm
indexing and ask for an answer with a citation. PDF/images need approved model
weights; they remain unavailable until those are supplied and verified.
To supply weights later: `bash scripts/company/docling-runtime.sh models /actual/model/path`.

## 5. Later frontend/backend changes

Frontend only:

```bash
docker compose build frontend
docker compose up -d --force-recreate --no-deps frontend
```

Backend or worker source:

```bash
docker compose build backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
```

These retain all database/upload volumes. New schema changes still need their
specific migrations. Old images may accumulate; do not reset data for code updates.
For another low-space app rebuild that retains databases/uploads, use
`bash scripts/company/docling-deploy.sh --reclaim-app-images` (app downtime;
it needs space for a Postgres backup). That helper now uses only `compose.yaml`.

## 6. When /tmp is cleared or the workspace restarts

```bash
bash scripts/company/docling-runtime.sh start
docker compose up -d
```

This reinstalls missing converter dependencies through the existing company
Nexus/TLS setup and starts the existing containers. It reuses the saved small
private runtime configuration under `.runtime-records/`; keep that directory.
Dependencies/caches/models/scratch live in `/tmp`. Lost model weights must be
copied again. If only the converter was lost, the first command alone is enough.

If Podman images were also lost but volumes remain, rebuild the images before
`up`; that is a different event from clearing `/tmp`. Losing database volumes
requires restoring a backup or starting empty and reimporting. Do not run
`--reset-project` on each restart.

Tests and archive checks passed locally; actual company installation, password
setup, SQL execution, Nexus downloads and end-to-end ingestion are not yet verified.
