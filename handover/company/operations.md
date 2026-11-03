# Company operation and troubleshooting runbook

[Back to handbook](../README.md)

The [future changes and recovery guide](../future-changes.md)
groups code rebuilds, RAG updates, Docling recovery, backfills and clearing.

For first setup, use the [ordered setup guide](../setup-instructions/README.md). Detailed temporary converter installation, models and recovery are in [Docling setup](../setup-instructions/04-temporary-docling.md); [maintenance](../setup-instructions/07-recovery-and-maintenance.md) covers change-specific restart decisions.

These procedures are for a verified company checkout with its private configuration and retained volumes. They are instructions for the incoming operator, not actions executed during preparation of this handbook. Do not run historical reset scripts as a routine startup step.

## 1. Read-only starting inventory

From the actual checkout root:

```sh
pwd
git status --short
git rev-parse HEAD
docker compose version
podman ps -a
podman volume ls
curl --fail http://127.0.0.1:8000/health
```

Record source identity, local changes, image/container identity, required service presence, actual mounts, backend health, converter status and available disk. Use targeted `podman inspect` formats for IDs/mounts rather than exporting complete container environments, which may expose secrets. `docker compose config` can expand secrets; if used for validation, redirect output to `/dev/null`.

Podman Compose 1.0.6 does not support every modern Compose command, including documented problems with `ps -q SERVICE`. An empty wrapper result is not proof a consumer is stopped. Inspect the actual named container with Podman.

## 2. Routine code updates

Review live diffs and dependencies before copying any candidate file. For backend or worker source changes, build the shared image and replace all current consumers:

```sh
docker compose config >/dev/null
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
docker compose logs --tail=100 backend memory-worker evidence-worker
curl --fail http://127.0.0.1:8000/health
```

Then verify image identity and one feature-specific request. A simple restart does not load source baked into a newer image. On older layouts without evidence-worker, use the documented consumers for that verified revision; the current candidate has all three.

For frontend-only source changes:

```sh
docker compose build frontend
docker compose up -d --force-recreate --no-deps frontend
```

Check the actual browser/API proxy path and behavior afterward. Schema changes require their reviewed migration/backup sequence; a rebuild alone cannot create missing tables.

## 3. Environment changes and stale containers

Changing private `.env` values does not require an image build, but does require replacing affected consumers. Recreate stateless services one at a time under the old wrapper, verifying non-secret effective values and mounts. If `--force-recreate --no-deps` merely restarts the old container, stop and remove only that verified stateless container and start its service again. Do not improvise a full-stack/volume reset.

Keep existing database credentials. Initialization variables do not reset passwords already stored in Neo4j/Postgres. Confirm model/gateway settings independently from embedding settings; a text-model log does not prove the embedding route/dimension.

## 4. Restore the temporary converter

From the verified company checkout:

```sh
bash scripts/company/docling-runtime.sh status
bash scripts/company/docling-runtime.sh start
```

Use the current script help and runtime plan for required approved dependency/model assets. Verify one representative conversion and evidence-worker connectivity. Ordinary Compose startup is separate. Rebuilding containers or clearing database records does not restore missing `/tmp` dependencies.

## 5. Repair OpenSearch projections

First verify that R22/R23 code and the R24 hotfix are present or equivalently merged. Compare R24's Compose changes with live edits; its packaged file is based on R22, not a live snapshot. Rebuild/recreate consumers after source changes.

Check certificate file mounts without printing certificate contents or passwords:

```sh
docker compose exec -T backend test -f /app/opensearch-root-ca.pem
docker compose exec -T evidence-worker test -f /app/opensearch-root-ca.pem
docker compose exec -T memory-worker test -f /app/opensearch-root-ca.pem
docker compose exec -T backend python -c 'import app.services.memory.long_term.opensearch_backfill; print("memory backfill imports")'
```

Read-only backfill counts:

```sh
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill
```

After confirming the configured destination and active records, apply projection repair:

```sh
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill --apply
docker compose exec -T backend python -m app.services.memory.long_term.opensearch_backfill --apply
```

These reuse Postgres chunks/embeddings; they do not rerun conversion or restore lost Postgres rows. Memory backfill reconciles inactive/expired entries; evidence backfill does not purge every stale document. A zero-source apply may create an empty index.

After refresh, inspect counts with the approved account; `--user admin` below prompts for the private password rather than placing it in command history:

```sh
CA=scripts/company/opensearch_runtime/.runtime-records/root-ca.pem
curl --fail --cacert "$CA" --user admin https://localhost:9200/evidence-chunks-v1/_count
curl --fail --cacert "$CA" --user admin https://localhost:9200/memory-chunks-v1/_count
```

Use actual configured index names/account. Equal counts are not sufficient acceptance: test scoped retrieval and inspect citations. Request errors can silently reach the documented Postgres fallback, so require diagnostics for the intended backend.

## Stored-document refresh (R30)

Requires installed R29 plus the additive R30 modules and the earlier company
application baseline. Install from staging using the exact paths in the
[R30 manifest/instructions](../../company-context/transfers/versions.md#company_evidence_rag_refresh_r30_2026-10-27).
Installing new Python needs the shared-image build/recreation in section 2;
the routine commands below do not restart any container.

After current imports/promotions finish, preview the default team's active documents:

```sh
docker compose exec -T backend python -m app.rag_refresh --dry-run
```

Trial one source printed by the preview, then apply to other eligible sources:

```sh
docker compose exec -T backend python -m app.rag_refresh --source-id SOURCE_UUID --apply
docker compose exec -T backend python -m app.rag_refresh --apply
```

Add `--scope-id YOUR_SCOPE` where needed. `--source-id` accepts an active document
child, not a mixed-document parent. Dry-run performs no conversion/model calls
or writes; final chunk/selection/reference blockers may appear only during apply.
Avoid starting uploads/promotions while applying. Read-only chat may continue,
with a possible temporary retrieval gap during source projection replacement.

For document-index repair only, using the existing Postgres text/vectors:

```sh
docker compose exec -T backend python -m app.rag_refresh --reindex --dry-run
docker compose exec -T backend python -m app.rag_refresh --reindex --apply
```

This recreates a missing configured document index and reconciles stale entries
for selected active sources; it does not repair the memory index. Use the existing
memory backfill above for that separate projection.

The first automatic run establishes version tracking. Later completed unchanged
sources skip; extraction/chunking/embedding changes select the necessary processing.
The first run can reconvert stored originals because old `.conversion.json`
artifacts contain normalized output, not raw Docling structure. Successful raw
conversion and per-text vectors are cached privately under `.rag-refresh/` in
the upload volume. Keep the converter/provider available; no reinstall is implied.

Source IDs and confirmed associations remain. Exact unchanged text/location keeps
chunk IDs and citation labels. Changed chunks with memory/promotion/job references,
ambiguous selected sections, missing originals or incompatible vector dimensions
fail safely rather than erasing references or inventing a migration. Original
review artifacts/drafts remain unchanged; review chunk-based evaluator labels.

Postgres replacement/checkpoint commits before search reconciliation. A search
failure reports a saved pending checkpoint; rerun the same command to retry it
without repeating completed preparation/embeddings. Successful sources stay
committed when another fails. Exit 1 is not a rollback of earlier sources.
Private before-change snapshots aid inspection but do not implement automatic
restore. R30 does not migrate vector dimensions or recover source records that
were already cleared from Postgres.

Run the [v22 evaluator](../quality/verification-and-evaluation.md) before and after
one-source trials, keeping corpus/query/K/model/rubric fixed where comparable.
Check direct search/citations and backend diagnostics as well as quality scores.
R30 has offline verification; company runtime acceptance remains pending.

## 6. Direct functional search

A fictional query can be replaced with a phrase from an approved known document:

```sh
curl --fail -X POST http://127.0.0.1:8000/api/evidence/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"payment runbook","scopeId":"default-team","limit":5}'
curl --fail -X POST http://127.0.0.1:8000/api/knowledge/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"payment incident","scopeId":"default-team","limit":5}'
```

For document search, require `searchBackend=opensearch` and `rankingMethod=rrf` in returned diagnostics when qualifying OpenSearch. Shared search has separate document/memory backend diagnostics. Inspect support for the claim, scope and stable source/chunk IDs. Then test chat separately: document-only lookup should use the relevant evidence tool; R23 historical/documented questions should show `searchKnowledge`. A graph-only or memory-only chat is not search-engine acceptance.

## 7. Symptom guide

| Symptom | Check first |
| --- | --- |
| Upload job remains queued | evidence-worker process, queue/stage, upload mount, converter status |
| Memory backfill import cycle | R24 lazy evidence export; do not clear data or reupload |
| `IsADirectoryError` at CA path | Host bind source and container target must be regular files |
| Index search HTTP 404 | Exact configured index, creation/backfill and environment |
| Index exists but empty | Active Postgres count and projection result |
| Search returns Postgres backend | OpenSearch errors, TLS, settings, dimensions and selected mode |
| Correct document, wrong passage | Rank inspection, chunk coverage, query/filters; not automatically extraction failure |
| API 200 but blank browser | Response contract, UI exception, trace, image/source version |
| JSONB UUID/date error | Session JSON R1 compatibility patch |
| Gateway rejects JSON or returns prose | Matching client/settings, JSON parsing/schema checks and bounded retries |
| Neo4j authentication error | Stored credentials and actual attached volume; env changes do not rotate password |

## 8. Stop, rollback, and storage

Routine stop/start should retain all named volumes. Do not use `down -v`, volume prune or `podman system reset`. Low disk can prevent builds even while services run; distinguish temporary pip/npm caches, runtime scratch, application images and durable data. The [dedicated-store full reset](../future-changes.md#1-code-changes-with-limited-disk) is an explicit low-space exception; it removes every Podman container and image in that store. For a shared store, scope cleanup to reviewed project resources.

For code rollback, restore the backed-up reviewed files, rebuild the relevant image, recreate consumers and rerun functional checks. Database migrations and data loss need their own restore/compatibility plan; reverting Python does not undo SQL. Historical Docling R6 volume-deleting reset is superseded. `--clear-databases` is explicit record destruction and is not part of normal handover acceptance.
