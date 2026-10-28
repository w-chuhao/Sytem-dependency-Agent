# Company migration-command layout — Docling R11

Prepared 28 October 2026. This is a **narrow, additive, non-cumulative**
company transfer. It requires the Docling **R9 cumulative baseline** and its
**R10 PostgreSQL 18 correction**, or verified equivalent merged live code.
R9 incorporates applicable Docling R1–R8; all R1–R10 references were reviewed.
It does not incorporate R1–R10 production files or replace R29/R30 evidence
work. Compare the live checkout first: the local `company_code/` reference is
not a verified copy of today's company machine. No company deployment or
database operation was performed while preparing this package.

## Exact files to deploy

The ZIP is only transport to an **external staging directory**. Copy or merge
only the five repo-relative production paths in `FILES_TO_COPY.txt`:

```text
backend/migrations/clear_postgres_tables.sql
backend/migrations/company_setup_migrations.py
backend/migrations/migrate_simplified_graph_schema.py
backend/migrations/reembed_qwen3_embedding_4b.py
scripts/company/docling_runtime/setup.py
```

The first, third and fourth paths **move** existing operator scripts from
`backend/scripts/` into `backend/migrations/`. The new
`company_setup_migrations.py` groups the backend/memory, evidence and Docling
SQL inputs already in that folder. Updated `setup.py` imports that helper.
It keeps the established `fresh-setup.sh` command and SQL filenames. Frontend
has no SQL migration. R11 does **not** change database schema, backend app
code, Compose, models, Dockerfiles, private configuration or data. There are
no tests, JSON members, credentials, CA files or `.env` files in this ZIP;
the local `company_code/backend/tests/test_docling_fresh_setup.py` test is
available outside it. No JSON rename is required.

## Stage, inspect, compare, then copy

Extract the ZIP outside the target checkout. Set these to the **actual** paths
on the company host (the historical checkout path is only an example):

```sh
TRANSFER_DIR=/home/coder/transfer-staging/company_docling_operator_migrations_r11_2026-10-28
TARGET_REPO=/home/coder/projects/cs-innovation

python3 "$TRANSFER_DIR/preflight.py" --target "$TARGET_REPO"

while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Preflight checks the transfer hashes and syntax, the R9/R10 source-path
prerequisites, and whether the old script files match the packaged moves. It
is read-only. If it reports `DIFFERS` or a comparison shows newer/conflicting
live edits, **merge that file**; do not run the copy loop unchanged. When the
five destinations have been reviewed:

Before any later company backend rebuild, scan the live active source and
dependency files for forbidden provider-specific clients/settings; resolve any
active match. The packaged `setup.py` itself intentionally contains those
names only in its rejection regex.

```sh
rg -n 'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' \
  "$TARGET_REPO/backend/app" -g '*.py'
rg -n 'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' \
  "$TARGET_REPO/backend" -g 'requirements*.txt'
```

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

This copy loop is for the clean-match case. Merge individually when needed.
Do not copy the ZIP or extract it into the repository. `README.md`, preflight,
hashes and the file list are transfer-only.

## Old paths to retire after comparison

The three old paths below are stale **only after** their new copies work and
their live contents have been compared. Preflight prints whether each old
file matches the packaged move. If any old file differs, preserve its live
edits and merge them into the new path before removal.

| Old path | New path | Special check |
| --- | --- | --- |
| `backend/scripts/clear_postgres_tables.sql` | `backend/migrations/clear_postgres_tables.sql` | The command-path comment changes; verify the SQL body is identical |
| `backend/scripts/migrate_simplified_graph_schema.py` | `backend/migrations/migrate_simplified_graph_schema.py` | Compare all Python content |
| `backend/scripts/reembed_qwen3_embedding_4b.py` | `backend/migrations/reembed_qwen3_embedding_4b.py` | Compare all Python content and any live model adaptations |

After successful comparison/merge, remove **only those three old files**, one
by one, from the verified target checkout. Skip a path already absent:

```sh
rm -- "$TARGET_REPO/backend/scripts/clear_postgres_tables.sql"
rm -- "$TARGET_REPO/backend/scripts/migrate_simplified_graph_schema.py"
rm -- "$TARGET_REPO/backend/scripts/reembed_qwen3_embedding_4b.py"
```

Keep the `backend/scripts/` folder: it can contain the retrieval evaluator or
company-local scripts. Keep `scripts/company/docling_runtime/` (including
`common.py`, `deploy.py`, `manager.py`, `database_clear.py` and private
`.runtime-records/`), `fresh-setup.sh`, all existing SQL schema files, company
Dockerfiles, Compose, private env/CA files and **all named volumes**. R1–R10
transfer folders are historical records and are not cleanup targets. Old
`compose.docling*.yaml` or `Dockerfile.evidence-worker` files may be historical
in a particular live checkout, but this transfer does not prove they are
unused there; inspect live references before archiving any of them. No folder
or volume removal is part of R11.

## Commands after installation

R11 only moves host/operator scripts. It does **not** require an image rebuild
or container recreation to keep the currently running app working. Confirm
the new command paths and read-only setup check from the target root:

```sh
cd "$TARGET_REPO"
python3 -m py_compile backend/migrations/company_setup_migrations.py \
  backend/migrations/migrate_simplified_graph_schema.py \
  backend/migrations/reembed_qwen3_embedding_4b.py \
  scripts/company/docling_runtime/setup.py
python backend/migrations/migrate_simplified_graph_schema.py
bash scripts/company/fresh-setup.sh --check
```

The graph command is an **audit**; do not add `--apply` as an installation
step. `fresh-setup.sh --check` inspects retained files/tools/volumes only; it
will fail if a prerequisite is absent. Do not run plain `fresh-setup.sh` or
`--clear-databases` just to install this layout change. The Qwen re-embedding
script and Postgres clear SQL are deliberate data operations, not smoke tests.

For the complete scenario commands, use the repository's
`handover/commands/initial-setup/README.md` and
`handover/commands/future-changes/README.md` if those docs are present in the
live checkout. Otherwise use the staged instructions from this transfer and
the maintained company runbooks. If a later backend code change is applied,
build the shared image and recreate backend, memory-worker and evidence-worker
separately as documented there. R30 refresh is a separate evidence transfer;
it is not installed or run by R11.

## Verification boundary

The moved graph and re-embedding Python files are byte-equivalent to the
previous `company_code/backend/scripts/` versions after newline normalization.
The clear SQL changes only its documented command path. Local Python syntax,
setup import/ordered SQL reads, manifest scope and ZIP integrity are checked
before handoff. Pytest is unavailable in this Windows interpreter; no live
Coder, Postgres, Neo4j, OpenSearch or Docling test was run. Keep live file
comparisons and the read-only preflight as the company acceptance gate.
