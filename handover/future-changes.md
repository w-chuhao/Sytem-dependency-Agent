# Future changes and recovery

## Quick command guide

Run these from the verified company checkout root. Choose the scenario below,
then follow its detailed section before applying a command.

| When | Concrete example | Main commands |
| --- | --- | --- |
| Frontend code changed | You changed a button or graph panel, but the browser still shows the previous UI. | Build and recreate `frontend`. |
| Backend or worker code changed | You changed an API service or evidence worker, but the running containers still use the old Python image. | Build `backend`; recreate backend and both workers. |
| Disk cannot hold old and new images | A build stops with `no space left on device`, and this Podman store belongs only to this app. | Use the full container/image reset in section 1; retain named volumes. |
| Document processing changed | You changed how PDF sections are split, but already uploaded PDFs still have old passages. | Rebuild backend/worker image; preview and apply `app.rag_refresh`. |
| Host Docling code or dependencies changed | You updated the converter code or its pinned packages, but the running host process still uses the old version. | Restart and smoke test Docling; use `rebuild` for a dependency change. |
| Document search index is stale | A document is present in Postgres, but search misses it or shows an old passage. | Preview and apply `app.rag_refresh --reindex`. |
| New document index is empty | After creating a fresh OpenSearch index, old active uploads do not appear in search. | Preview and apply the evidence `opensearch_backfill`. |
| Memory search index is empty | Reviewed memories are present in Postgres, but memory search returns nothing. | Preview and apply the memory `opensearch_backfill`. |
| Workspace refresh cleared `/tmp` | After a workspace restart, uploads cannot convert because the temporary Docling installation disappeared. | Run Docling `start`, `status`, `smoke`; restore PDF/OCR models if needed. |
| Clear only Postgres rows | You need a clean, approved test run but want to keep the database schema and upload files. | Run the reviewed `clear_postgres_tables.sql` against the selected test database. |
| Clear only Neo4j nodes | You need to reimport a test dependency graph from scratch while leaving Postgres alone. | Use the bounded Cypher delete below, then recount nodes. |
| Normalize or re-embed data | You must update a legacy graph shape or regenerate vectors after a reviewed model change. | Audit the graph migration or run the targeted re-embedding helper after review. |

Confirm the live source, private settings, mounted volumes and running image
identities first. The
[initial setup guide](initial-setup.md) covers new workspaces.
Company `docker compose` delegates to Podman Compose 1.0.6; recreate app
consumers individually for routine updates. The full reset below rebuilds and
starts the whole stack.

## R31 manual file copy update

R31 is a nine-file application overlay requiring R30 and the company baseline
listed in its transfer README. The user prefers manual extraction and copy/paste:

1. Extract the R31 ZIP into a separate folder on the local computer. ZIPs cannot
   be copied into remote NGINe Coder. Copy/paste loose files or their contents
   into matching paths in Coder; if practical, stage them first under
   `/home/coder/transfer-staging/company_evidence_document_review_r31_2026-10-29/`.
2. In Coder, compare each path in `FILES_TO_COPY.txt` with the live file and back up the
   original. Manually copy or merge only those nine paths into the repo,
   preserving the `backend/` and `frontend/` folder structure and newer live edits.
3. Leave README, preflight and metadata in staging. Preserve existing scripts,
   private runtime records, configuration, certificates and named volumes.

R31 adds no scripts, schema or dependency changes. Existing Compose loads
`scripts/company/docling_runtime/.runtime-records/runtime.env` for backend and
both workers. The host Docling scripts generate that file and manage conversion
under `/tmp`. R30's `app.rag_refresh` is a backend module and must already exist.
The separate handover R2 bundle supplies operator tooling, not the R31 app files.

Before copying, run the staged preflight without `--installed`; investigate
baseline mismatches and missing prerequisites.

Run these commands in the remote Coder terminal. Copy/paste the loose preflight
helper into the remote staging folder as well if using it; it is not an
application file and should not be placed in the live source tree.

After manual copying, run:

```sh
cd /home/coder/projects/cs-innovation
TRANSFER_DIR=/home/coder/transfer-staging/company_evidence_document_review_r31_2026-10-29
python3 "$TRANSFER_DIR/preflight.py" --target "$PWD" --installed
```

Resolve reported differences before rebuilding. Manually merged files can
legitimately differ from package hashes and need individual review. Verify the
live service names and company provider-neutral source before building.
If transferred wrappers or saved-lock checks fail, follow the
[documented LF repair](setup-instructions/04-temporary-docling.md#transfer-line-endings-and-saved-dependency-lock)
first; retain the saved dependency lock for the confirmed CRLF-only mismatch.

```sh
bash scripts/company/docling-runtime.sh start &&
bash scripts/company/docling-runtime.sh status &&
bash scripts/company/docling-runtime.sh smoke &&
docker compose build --no-cache backend frontend &&
docker compose up -d --force-recreate --no-deps backend &&
docker compose up -d --force-recreate --no-deps memory-worker &&
docker compose up -d --force-recreate --no-deps evidence-worker &&
docker compose up -d --force-recreate --no-deps frontend
```

```sh
docker compose ps
curl --fail --show-error http://127.0.0.1:8000/health
docker compose logs --tail=100 backend memory-worker evidence-worker frontend
docker compose exec backend python -m app.rag_refresh --help
```

Hard-refresh frontend port 8080. For new uploads, inspect proposals, accept or
reject them, save review, then confirm ingestion. For an existing active source,
save review in the UI, then dry-run one source:

```sh
SOURCE_ID='REPLACE_WITH_SOURCE_UUID'
docker compose exec backend python -m app.rag_refresh --source-id "$SOURCE_ID" --dry-run
```

Inspect the result before applying. Add the source's scope options shown by
`--help` when outside the default scope. Then apply and check stability:

```sh
docker compose exec backend python -m app.rag_refresh --source-id "$SOURCE_ID" --apply
docker compose exec backend python -m app.rag_refresh --source-id "$SOURCE_ID" --dry-run
```

Saving review alone does not replace existing indexed chunks. Start with selected
documents; confirm conversion and citation guards before a whole-corpus refresh.
These are deployment instructions, not evidence that R31 or Docling recovery
succeeded live. See the [November 2 checkpoint](../company-context/archive/sessions/current-session-2026-11-02.md).

## 1. Code changes with limited disk

For frontend-only changes, such as changing a graph button or page layout:

```sh
docker compose build frontend
docker compose up -d --force-recreate --no-deps frontend
```

For backend or worker Python, such as changing an API route or evidence
processing service, build the shared image once and recreate all three
consumers:

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
curl --fail http://127.0.0.1:8000/health
```
The routine backend rebuild above uses `--no-cache` to rebuild without cached
layers. It does not remove old images. For example, if the build fails with
`no space left on device` because old and new images cannot fit together, use
the full reset below after checking the Podman store's scope.

### Persistent disk space: request to NGINE

The last recorded company storage check (9 October 2026) showed `/home/coder`
on a **9.8 GB filesystem with 433 MB free**. The recorded Podman graphroot was
`/home/coder/.local/share/containers/cs-innovation-storage`, on that same
filesystem. Images, builds and named database/upload volumes compete for this
persistent space. The much larger reported `/tmp`/root overlay is temporary
shared backing space, so it does not increase persistent build capacity.
These figures and the graphroot path are historical; check the live host:

```sh
podman info --format '{{.Store.GraphRoot}}'
df -h /home/coder "$(podman info --format '{{.Store.GraphRoot}}')" /tmp
podman system df
```

If `/home/coder` is still the constrained filesystem, send NGINE the current
command output and ask: **Please expand the persistent filesystem or workspace
quota backing `/home/coder`, including the Podman graphroot, enough to retain
the existing named volumes and hold the required images plus rebuild headroom.**
Ask for an approved persistent storage/migration plan if that filesystem cannot
be expanded. Increasing only a directory or offering more temporary `/tmp`
space will not solve a `/home/coder` capacity limit. If Docling installation
itself fails under `/tmp`, report that as a separate temporary-space issue.

The full reset below removes every container and image in the Podman store, including pulled base and OpenSearch images. Use it only when that store is dedicated to this application, no build is running, and you can pull the required images again. Check your named database and upload volumes and private settings before starting. The commands do not use `--volumes`, so named volumes remain.

Before starting Compose again, start the host Docling runtime if it is stopped. After `docker compose up`, check service health and the retained volume mounts.

```sh
docker compose down --remove-orphans
podman rm --all --force
podman rmi --all --force
podman system prune --all --force --build
podman system df
df -h
docker compose up -d --build --force-recreate
docker compose ps
```

Check `podman volume ls` and `podman ps -a` before the reset. `--remove-orphans`
also removes old containers belonging to this Compose project but absent from
the current file. The all/force Podman commands affect every workload in the
same Podman store. If `up` fails or starts consumers before their dependencies
are ready, use the [ordered restart](setup-instructions/07-recovery-and-maintenance.md#ordinary-workspace-restart)
to bring up stores, backend, workers and frontend in sequence. Verify mounts,
image identities, health and one feature request after startup. Do not add
`down -v`, `podman system prune --volumes`, volume prune or `podman system
reset`; those can delete retained data.

An env-only change needs recreation of affected stateless consumers, not an
image build. An SQL change needs a reviewed backup and migration; rebuilding
cannot create missing tables. The historical
`bash scripts/company/docling-deploy.sh --reclaim-app-images` helper has
identity/mount guards but also applies the v6 migration; it is **not** a
general-purpose code update command.

## 2. Document processing and search changes

An uploaded document is converted into text, split into passages, stored in
Postgres and made searchable in OpenSearch. Choose the commands for the step
that changed or failed. Run them from the company checkout after the relevant
services are healthy.

### Document processing code changed

If conversion, passage splitting or embedding code changed, first rebuild the
backend image and recreate backend, memory-worker and evidence-worker using
section 1. Wait for active uploads and memory jobs to finish. Then preview how
the new processing would affect documents already stored. For example, after a
PDF heading-splitting fix, old uploaded PDFs still have their previous passages:

```sh
docker compose exec -T backend python -m app.rag_refresh --dry-run
```

Choose an active document `sourceId` shown by the preview. Trial one document
before refreshing all eligible documents:

Dry run is optional: it inspects the plan without conversion or embedding calls.
To match an ID to a filename, list all document sources with this read-only query
(uses the documented company Postgres connection; adapt if yours differs):

```sh
docker compose exec -T postgres psql -p 5434 -U postgres -d postgres -c \
  "SELECT id AS source_id, original_filename, status, scope_id FROM evidence_sources ORDER BY original_filename;"
```

Refresh selects active sources in the chosen scope. If there is only one active
document, the unfiltered `--apply` command below is sufficient for that scope.

```sh
docker compose exec -T backend python -m app.rag_refresh --source-id SOURCE_UUID --dry-run
docker compose exec -T backend python -m app.rag_refresh --source-id SOURCE_UUID --apply
docker compose exec -T backend python -m app.rag_refresh --apply
```

Add `--scope-id YOUR_SCOPE` if the documents are outside `default-team`.
`--dry-run` only shows the plan. `--apply` may reconvert the retained original,
split passages and regenerate embeddings; it does not require re-uploading.
Unchanged documents are skipped on later runs. Review any blocked document
individually, especially if its passages already have durable citations. If
search indexing fails after a document is prepared, rerun the same command;
completed preparation is retained.

Read the per-source status and final totals. `failed: 0` in dry run means the
preview succeeded, not that conversion ran. With apply, distinguish completed
and skipped documents; zero failures alone does not prove new chunks were made.
`failed: 3`, `apply: true`, exit code 1 means three refreshes failed. If conversion
is unavailable or rejects a file, check host Docling `status` and `smoke` first;
the message alone cannot distinguish a stopped service, authentication,
connectivity or unsupported input. See [Docling troubleshooting](setup-instructions/04-temporary-docling.md#transfer-line-endings-and-saved-dependency-lock).

If the host Docling converter's source changed but its dependency lock did not,
restart and check the host process separately from the backend image:

For example, do this after correcting the converter's table extraction code.

```sh
bash scripts/company/docling-runtime.sh stop
bash scripts/company/docling-runtime.sh start
bash scripts/company/docling-runtime.sh smoke
```

For example, if the approved Docling package versions changed, use
`bash scripts/company/docling-runtime.sh rebuild` followed by `smoke` instead;
rebuilding needs extra temporary space. For new approved
PDF/OCR model files, run
`bash scripts/company/docling-runtime.sh models /path/to/approved/models`
and check `status`. A typical case is a newly supplied OCR model needed for
scanned PDFs. If converter settings or its token changed, recreate the
backend and both workers so they load the new settings.

### Search index needs repair

If documents still exist in Postgres but document search is missing or stale,
repair the OpenSearch copy without reconverting files or regenerating
embeddings. For example, use this when a known uploaded PDF's current passage
is absent from search although the source is active. Preview first, then apply:

```sh
docker compose exec -T backend python -m app.rag_refresh --reindex --dry-run
docker compose exec -T backend python -m app.rag_refresh --reindex --apply
```

If a new or empty document index needs all active Postgres passages copied into
it, use the backfill. It writes active passages but does not remove stale
entries already in the index; use `--reindex` above for that repair. For
example, run this after replacing an empty document index while old uploads
remain in Postgres.

```sh
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill --apply
```

The memory search index is separate. If reviewed memories exist in Postgres
but cannot be found in search, use the commands below. For example, a reviewed
incident lesson is visible in the memory review UI but a relevant search
returns no memory result:

```sh
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill --apply
```

These index commands copy existing Postgres text and vectors into OpenSearch;
they do not fix missing Postgres records or a changed embedding dimension.
Afterward, try a scoped search and check its citations and `searchBackend`
diagnostic. See the [search operations guide](company/operations.md#6-direct-functional-search)
for detailed checks.

## 3. Workspace refresh: restore Docling

A workspace refresh can clear `/tmp`, where the host Docling converter and its
dependencies live. If the checkout, uploaded files and named database volumes
are still present in persistent storage, restore the converter before starting
the app. For example, after a Coder workspace replacement, `status` reports
that the converter is stopped although the database volumes still exist:

```sh
bash scripts/company/docling-runtime.sh start
bash scripts/company/docling-runtime.sh status
bash scripts/company/docling-runtime.sh smoke
```

`start` restores the converter under `/tmp` using its saved configuration.
It does not clear uploads or databases. If PDF/OCR model files were also lost,
restore the approved copies and confirm `pdfReady=true` in `status`. For
example, use this when ordinary text uploads work after a refresh but scanned
PDFs cannot be converted:

```sh
bash scripts/company/docling-runtime.sh models /path/to/approved/models
bash scripts/company/docling-runtime.sh status
```

Then start the database/search services, backend, workers and frontend in the
[workspace restart order](setup-instructions/07-recovery-and-maintenance.md#ordinary-workspace-restart).
If the converter's token or settings changed, recreate the backend and both
workers to load them. If a named volume is missing, restore that volume from
the approved backup; restarting Docling cannot recreate its data. Use
`rebuild` only for a reviewed converter update, since it needs more `/tmp`
space than ordinary recovery.

## Deliberate data clearing and graph migration

These are separate from code updates and RAG repair. Stop writes and verify
the target and backup first:

- Local Postgres rows only, for example when resetting an approved test run
  while keeping its tables and upload files:
  `psql -v ON_ERROR_STOP=1 "$POSTGRES_DSN" -f backend/migrations/clear_postgres_tables.sql`
  (PowerShell: `$env:POSTGRES_DSN`). The SQL uses `CASCADE`, retains schema and
  does not remove upload files.
- Neo4j only, for example before reimporting a test dependency graph from a
  corrected CSV: open interactive Cypher Shell with
  `podman exec -it neo4j cypher-shell -a bolt://127.0.0.1:7687 -u neo4j -d neo4j`.
  Count with `MATCH (n) RETURN count(n) AS nodes;`, then repeat
  `MATCH (n) WITH n LIMIT 5000 DETACH DELETE n RETURN count(*) AS deleted;`
  until zero. Recount and `:exit`. This keeps the volume/schema but leaves
  Postgres references untouched; coordinate reimport or restore.
- Neo4j schema normalization, for example when an older graph still has legacy
  relationship fields that the current code no longer uses: run
  `python backend/migrations/migrate_simplified_graph_schema.py` for an audit,
  then `--apply` only after confirming the live company branch does not need
  legacy protocol fields. See [graph rules](data/neo4j.md).

For example, if existing rows still use older embeddings and the approved
Qwen3-Embedding-4B model must be applied, the re-embedding helper is
`python backend/migrations/reembed_qwen3_embedding_4b.py --table TABLE`.
It is a deliberate data migration after model/schema compatibility review,
not a response to an OpenSearch outage.
