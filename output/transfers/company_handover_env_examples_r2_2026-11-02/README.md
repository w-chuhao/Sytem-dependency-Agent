# Company handover, scripts and agent directory — R2

Prepared 2 November 2026. Cumulative within the handover/environment-example
family: incorporates and supersedes R1 (20 October). R1 need not be installed.
This includes the entire current handover, its configuration examples, all
current scoped backend/frontend/docs/handover AGENTS.md guides, a company root
guide, and the consolidated company operator scripts and migration directory.
Company-specific guides replace local-provider guidance where necessary.
Snapshot-only company_code/ and historical output/transfers/ agent guides are
not deployed: their corresponding live paths are mapped to the checkout root.
Tests/AGENTS.md is documentation; no test code is included.

The operator script set carries forward Docling R9 cumulative (applicable
R1–R8), R10 PostgreSQL 18 correction and R11 migration layout. These revisions
were reviewed; only their current operator scripts are included, not their
Dockerfiles, Compose, application code or infrastructure. Requires that compatible
R9/R10 company runtime/infrastructure already exists. R11's five operator files
are included, so it need not be separately copied. Fresh SQL is included for
reference/setup, never automatically executed. The parent-passage SQL is from
the R20/R22 schema baseline; apply only after checking the existing database.

RAG refresh, parent/evidence/memory backfills and evaluation are commands in the
application, not moved scripts. This ZIP does not install or replace them.
Refresh requires R30 plus R29, R22 (incorporates R20/R21), R23/R24, evidence
R5–R19, AI-agent R1–R6 and Docling R9/R10 or equivalent merged code. Retain R31
review/invalidation changes if installed; never replace newer app code with
the older snapshot. Run command --help against the live code before use.

## Stage, compare and copy

Extract outside the company checkout. Change paths to your actual locations:

```sh
mkdir -p "$HOME/transfer-staging"
unzip /path/to/company_handover_env_examples_r2_2026-11-02.zip -d "$HOME/transfer-staging"
TRANSFER_DIR="$HOME/transfer-staging/company_handover_env_examples_r2_2026-11-02"
TARGET_REPO=/home/coder/projects/cs-innovation
(cd "$TRANSFER_DIR" && sha256sum -c SHA256SUMS.txt)
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Review every difference. Merge newer or conflicting live edits individually;
use the following loop only when all listed replacements have been reviewed.
Existing private .env files are retained; .env.example files are templates.

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
cd "$TARGET_REPO"
bash -n scripts/company/fresh-setup.sh scripts/company/docling-runtime.sh
python3 -m py_compile backend/migrations/company_setup_migrations.py scripts/company/docling_runtime/setup.py
bash scripts/company/fresh-setup.sh --check
```

The check requires the existing company tools, private files and retained
volumes. Installing this documentation/operator layout needs no image rebuild,
container recreation, SQL execution or data clearing. Do not run plain setup,
re-embedding, migration --apply or clearing as an installation test. Future
backend/worker changes use the rebuild instructions in handover/future-changes.md.
Shell wrappers can be invoked with bash; the copy loop intentionally uses 0644.

## Moved files and old paths to retire

Only remove each old file after comparing/merging its live edits and confirming
the destination works. These paths are relative to TARGET_REPO:

| Old path | Current destination |
| --- | --- |
| handover/commands/initial-setup/README.md | handover/initial-setup.md |
| handover/commands/future-changes/README.md | handover/future-changes.md |
| handover/commands/README.md | handover/README.md plus the two command guides above |
| backend/scripts/clear_postgres_tables.sql | backend/migrations/clear_postgres_tables.sql |
| backend/scripts/migrate_simplified_graph_schema.py | backend/migrations/migrate_simplified_graph_schema.py |
| backend/scripts/reembed_qwen3_embedding_4b.py | backend/migrations/reembed_qwen3_embedding_4b.py |

The SQL clearing script's command-path comment changed; compare its SQL body.
Compare all Python content, including any company model adaptations. Update
local automation and links pointing to old paths before removing them. Example
comparison (repeat for each row):

```sh
diff -u "$TARGET_REPO/backend/scripts/reembed_qwen3_embedding_4b.py" "$TARGET_REPO/backend/migrations/reembed_qwen3_embedding_4b.py" || true
rg -n 'backend/scripts/(clear_postgres_tables|migrate_simplified_graph_schema|reembed_qwen3_embedding_4b)|handover/commands/' "$TARGET_REPO" -g '*.md' -g '*.py' -g '*.sh'
```

After reviewing all six rows and repairing active references, remove only the
listed old files if present. Run from the verified checkout:

```sh
cd "$TARGET_REPO"
rm -f -- handover/commands/initial-setup/README.md handover/commands/future-changes/README.md handover/commands/README.md
rm -f -- backend/scripts/clear_postgres_tables.sql backend/scripts/migrate_simplified_graph_schema.py backend/scripts/reembed_qwen3_embedding_4b.py
rmdir -- handover/commands/initial-setup handover/commands/future-changes handover/commands 2>/dev/null || true
```

rmdir removes only empty directories. Keep backend/scripts/: evaluators or
company-local scripts can still live there. Keep scripts/company/docling_runtime/
and its private runtime records, SQL files, Compose, Dockerfiles, certificates,
private env files, uploads, model assets, all named volumes and historical ZIPs.
Do not delete another folder merely because it is absent from this bundle.

## Where to start and verification boundary

Open handover/README.md, then initial-setup.md or future-changes.md. Each has a
scenario summary and examples. Agents start at AGENTS.md and follow scoped maps.
docs/ AGENTS.md maps existing design documents: those documents must already
exist in the live checkout; this is not a complete docs/ or application export.
Snapshot/history references in handbook chapters are contextual and may be
absent on the company laptop. Use the live source as authority.

No credentials, private environment files, certificates, model weights, test
code or JSON archive members are packaged. No JSON rename is needed. Local
packaging verifies exact file inventory and SHA256 ZIP contents. Live company
deployment, script execution, databases and service health remain unverified.

FILES_TO_COPY.txt lists every requested deployment path, including handbook
READMEs and agent guides. This README, file list and SHA256SUMS.txt remain in
staging. The ZIP only transports the folder; deploy individual listed files.

## Exact included deployment files

- `.env.example`
- `AGENTS.md`
- `backend/.env.example`
- `backend/AGENTS.md`
- `backend/app/AGENTS.md`
- `backend/app/api/AGENTS.md`
- `backend/app/repositories/AGENTS.md`
- `backend/app/services/AGENTS.md`
- `backend/app/services/ai_agent/AGENTS.md`
- `backend/app/services/evidence/AGENTS.md`
- `backend/app/services/memory/AGENTS.md`
- `backend/migrations/20261008_docling_preparation.sql`
- `backend/migrations/20261014_evidence_chunk_parents.sql`
- `backend/migrations/AGENTS.md`
- `backend/migrations/clear_postgres_tables.sql`
- `backend/migrations/company_backend_memory_schema_2560.sql`
- `backend/migrations/company_frontend_evidence_schema_2560.sql`
- `backend/migrations/company_setup_migrations.py`
- `backend/migrations/migrate_simplified_graph_schema.py`
- `backend/migrations/README.md`
- `backend/migrations/reembed_qwen3_embedding_4b.py`
- `backend/tests/AGENTS.md`
- `docs/AGENTS.md`
- `docs/ai/AGENTS.md`
- `docs/app/AGENTS.md`
- `docs/architecture/AGENTS.md`
- `docs/company-context/AGENTS.md`
- `docs/database/AGENTS.md`
- `frontend/.env.example`
- `frontend/AGENTS.md`
- `frontend/src/AGENTS.md`
- `frontend/src/api/AGENTS.md`
- `frontend/src/components/AGENTS.md`
- `frontend/src/graph/AGENTS.md`
- `frontend/src/hooks/AGENTS.md`
- `handover/AGENTS.md`
- `handover/ai/investigation-workflow.md`
- `handover/ai/memory-and-review.md`
- `handover/architecture/product-and-status.md`
- `handover/architecture/system-design.md`
- `handover/company/AGENTS.md`
- `handover/company/environment.md`
- `handover/company/operations.md`
- `handover/company/source-and-revisions.md`
- `handover/data/AGENTS.md`
- `handover/data/neo4j.md`
- `handover/data/postgres.md`
- `handover/data/rag-and-opensearch.md`
- `handover/development/AGENTS.md`
- `handover/development/backend.md`
- `handover/development/frontend.md`
- `handover/environment-examples/.env.example`
- `handover/environment-examples/backend/.env.example`
- `handover/environment-examples/frontend/.env.example`
- `handover/environment-examples/infra/sql/postgres.env.example`
- `handover/environment-examples/README.md`
- `handover/environment-examples/scripts/company/docling_runtime/runtime.env.example`
- `handover/future-changes.md`
- `handover/initial-setup.md`
- `handover/quality/verification-and-evaluation.md`
- `handover/README.md`
- `handover/reference/glossary-and-source-map.md`
- `handover/roadmap/future-platform.md`
- `handover/setup-instructions/01-prerequisites-and-ca.md`
- `handover/setup-instructions/02-configuration.md`
- `handover/setup-instructions/03-company-containers-and-databases.md`
- `handover/setup-instructions/04-temporary-docling.md`
- `handover/setup-instructions/05-opensearch.md`
- `handover/setup-instructions/06-testing-and-first-use.md`
- `handover/setup-instructions/07-recovery-and-maintenance.md`
- `handover/setup-instructions/08-local-development.md`
- `handover/setup-instructions/09-setup-history.md`
- `handover/setup-instructions/AGENTS.md`
- `handover/setup-instructions/README.md`
- `infra/sql/postgres.env.example`
- `scripts/company/AGENTS.md`
- `scripts/company/compose.sh`
- `scripts/company/docling_runtime/AGENTS.md`
- `scripts/company/docling_runtime/common.py`
- `scripts/company/docling_runtime/database_clear.py`
- `scripts/company/docling_runtime/deploy.py`
- `scripts/company/docling_runtime/install.py`
- `scripts/company/docling_runtime/manager.py`
- `scripts/company/docling_runtime/probe.py`
- `scripts/company/docling_runtime/requirements.txt`
- `scripts/company/docling_runtime/runtime.env.example`
- `scripts/company/docling_runtime/service.py`
- `scripts/company/docling_runtime/setup.py`
- `scripts/company/docling_runtime/smoke.py`
- `scripts/company/docling-deploy.sh`
- `scripts/company/docling-runtime.sh`
- `scripts/company/fresh-setup.sh`
