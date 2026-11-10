# Apply code changes and recover the application

Use this guide when application code or configuration changes after installation,
or when processing, search, or the workspace needs recovery.

## Choose the procedure for your change or problem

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

## 1. Rebuild after code changes, including when disk space is limited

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

Then [verify image identities](setup-instructions/06-testing-and-first-use.md#1-verify-prerequisites-and-start-backend-workers-and-frontend),
inspect logs, and test the changed feature. A successful build alone does not
show that every consumer is running the new image.

The routine backend rebuild above uses `--no-cache` to rebuild without cached
layers. It does not remove old images. For example, if the build fails with
`no space left on device` because old and new images cannot fit together, use
the full reset below after checking the Podman store's scope.

### Check persistent disk space and request more from NGINE

Images, builds, and named database/upload volumes share persistent storage.
Check `/home/coder` and the actual Podman graphroot before rebuilding. Temporary
`/tmp` space does not increase persistent build capacity. Inspect usage with:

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
are ready, use the [ordered restart](setup-instructions/07-recovery-and-maintenance.md#stop-and-restart-the-workspace-without-deleting-data)
to bring up stores, backend, workers and frontend in sequence. Verify mounts,
image identities, health and one feature request after startup. Do not add
`down -v`, `podman system prune --volumes`, volume prune or `podman system
reset`; those can delete retained data.

An env-only change needs recreation of affected stateless consumers, not an
image build. An SQL change needs a reviewed backup and migration; rebuilding
cannot create missing tables. The historical
`bash scripts/company/docling-deploy.sh --reclaim-app-images` helper has
identity/mount guards but also applies the Docling preparation migration; it is **not** a
general-purpose code update command.

## 2. Refresh stored documents or repair search indexes

An uploaded document is converted into text, split into passages, stored in
Postgres and made searchable in OpenSearch. Choose the commands for the step
that changed or failed. Run them from the company checkout after the relevant
services are healthy.

### Reprocess existing documents after processing or review changes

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
For saved active-source review changes, use the same flow on the indexed child
source ID, not a mixed-document parent; saving metadata alone does not update chunks.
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
connectivity or unsupported input. See [Docling troubleshooting](setup-instructions/04-docling-installation-and-recovery.md#fix-windows-line-endings-without-changing-the-saved-dependency-lock).

Host converter changes are separate from the backend image. Follow the
[Docling lifecycle table](setup-instructions/04-docling-installation-and-recovery.md#6-recover-a-stopped-or-unavailable-converter)
for source updates, [managed rebuild](setup-instructions/04-docling-installation-and-recovery.md#7-rebuild-only-for-reviewed-dependency-changes)
for reviewed dependency changes, and [model installation](setup-instructions/04-docling-installation-and-recovery.md#4-install-approved-pdf-and-ocr-model-files)
for new approved PDF/OCR weights. Recreate backend and both workers if converter
settings or its token changed.

For reference guards, processing caches, and pending-index recovery, read the
[stored-document refresh safeguards](company/operations.md#understand-stored-document-refresh-and-handle-failures).

### Repair missing or stale document and memory search indexes

If documents still exist in Postgres but document search is missing or stale,
repair the OpenSearch copy without reconverting files or regenerating
embeddings. Reindexing recreates a missing configured document index and reconciles
stale entries for selected active sources; it does not repair the memory index. For example, use this when a known uploaded PDF's current passage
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

Memory backfill also reconciles inactive/expired entries. A zero-source apply
may create an empty index; it does not prove records were ingested.

These index commands copy existing Postgres text and vectors into OpenSearch;
they do not fix missing Postgres records or a changed embedding dimension.
Afterward, try a scoped search and check its citations and `searchBackend`
diagnostic. See the [search operations guide](company/operations.md#6-test-document-and-memory-search-directly)
for detailed checks.

## 3. Restore document conversion after a workspace refresh

A workspace refresh can remove the temporary converter while leaving persistent
uploads and database volumes intact. Follow [Docling recovery](setup-instructions/04-docling-installation-and-recovery.md#6-recover-a-stopped-or-unavailable-converter),
restore [approved PDF/OCR models](setup-instructions/04-docling-installation-and-recovery.md#4-install-approved-pdf-and-ocr-model-files)
if needed, then use the [workspace restart order](setup-instructions/07-recovery-and-maintenance.md#stop-and-restart-the-workspace-without-deleting-data).
If a named volume is missing, locate or restore it; converter recovery cannot
recreate application data.

## Clear test data or migrate the graph deliberately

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
  then `--apply` only after a clean audit and confirming the live company branch
  does not need legacy protocol fields. See [graph rules](data/neo4j.md).

For example, if existing rows still use older embeddings and the approved
Qwen3-Embedding-4B model must be applied, the re-embedding helper is
`python backend/migrations/reembed_qwen3_embedding_4b.py --table TABLE`.
It is a deliberate data migration after model/schema compatibility review,
not a response to an OpenSearch outage.

## Return to V5 after the withdrawn V6 candidate

RAG V6 is a suggestion only. The claim-level gate, status/advisory labels,
feedback UI/API, feedback-table creation and separate investigation evaluator
have been removed from the local/company candidate. V5 conversational retrieval,
evidence sufficiency, original citations and the existing answer verifier remain.

If V6/R34 was copied into Coder, compare the reviewed rollback files against the
live checkout, merge unrelated later edits, and replace only the listed paths.
Remove the withdrawn feature files listed in the rollback package README; a
replacement-only overlay would leave dead V6 modules/tests in the checkout.
The company snapshot preserves provider-neutral clients, JSON handling, session
context selection and the later V5 historical-incident prompt amendment.

After applying source files, build the shared backend image and recreate backend,
memory-worker and evidence-worker individually using section 1. Build/recreate
frontend too. Test a graph answer, a document paraphrase, a historical-memory
question, session replay, graph highlighting and CSV preview/apply. There should
be no V6 verification/advisory badges or feedback buttons.

No SQL rollback, database clearing, document refresh, backfill, re-embedding or
search-index rebuild is required. Do not delete feedback records if the earlier
migration was applied: its table can remain unused. The removed migration is
not needed for new installs, and the fresh schema no longer creates that table.
Existing saved response JSON may retain older V6 fields; the restored UI does
not render those controls and no history data needs to be rewritten.

`RAG_GROUNDING_MODE` is obsolete and may be removed from private env files.
An old leftover value is ignored by the restored Settings class. Keep all model,
key/URL, token-budget, embedding, database and runtime settings unchanged. The
minimal environment examples remain valid. Live deployment/quality must be
verified separately; local source tests do not establish a Coder rollback.

See [the optional V6 suggestion](../docs/ai/claim-grounding.md).
