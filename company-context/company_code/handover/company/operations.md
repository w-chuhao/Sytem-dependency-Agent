# Troubleshoot and operate the company application

[Back to handbook](../README.md)

The [code changes and recovery guide](../code-changes.md)
groups code rebuilds, RAG updates, Docling recovery, backfills and clearing.

For first setup, use the [ordered setup guide](../setup-instructions/README.md). Detailed temporary converter installation, models and recovery are in [Docling setup](../setup-instructions/04-docling-installation-and-recovery.md); [maintenance](../setup-instructions/07-recovery-and-maintenance.md) covers change-specific restart decisions.

These procedures are for a verified company checkout with its private configuration and retained volumes. They are instructions for the incoming operator, not actions executed during preparation of this handbook. Do not run historical reset scripts as a routine startup step.

## 1. Check the checkout, containers, volumes, and health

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

## 2. Deploy a frontend or backend code change

Use [code update commands](../code-changes.md#1-rebuild-after-code-changes-including-when-disk-space-is-limited)
for frontend or shared backend-image rebuilds. Compare live diffs and dependencies
before copying candidate files; preserve company build configuration.

After recreation, verify image identity using the [startup check](../setup-instructions/06-testing-and-first-use.md#1-verify-prerequisites-and-start-backend-workers-and-frontend)
and test one changed feature through the actual browser/API proxy path. A restart
alone does not load code baked into a new image. Schema changes require their own
reviewed migration and backup sequence.

## 3. Apply configuration changes and replace stale containers

Changing private `.env` values does not require an image build, but does require replacing affected consumers. Recreate stateless services one at a time under the old wrapper, verifying non-secret effective values and mounts. If `--force-recreate --no-deps` merely restarts the old container, stop and remove only that verified stateless container and start its service again. Do not improvise a full-stack/volume reset.

Keep existing database credentials. Initialization variables do not reset passwords already stored in Neo4j/Postgres. Confirm model/gateway settings independently from embedding settings; a text-model log does not prove the embedding route/dimension.

## 4. Restore the host Docling converter

Use [Docling recovery](../setup-instructions/04-docling-installation-and-recovery.md#6-recover-a-stopped-or-unavailable-converter)
for stopped or lost temporary runtimes, then verify [worker connectivity](../setup-instructions/04-docling-installation-and-recovery.md#5-verify-the-evidence-worker-can-reach-docling).
Compose startup is separate; rebuilding app images does not restore missing host dependencies.

## 5. Repair document or memory search indexes

First check [all consumer CA mounts and settings](../setup-instructions/05-opensearch.md#4-verify-backend-and-worker-certificate-mounts-and-settings).
Then choose [document reindex or evidence/memory backfill](../code-changes.md#repair-missing-or-stale-document-and-memory-search-indexes)
according to the missing projection. Finally [inspect index counts](../setup-instructions/05-opensearch.md#6-check-index-counts-and-verify-the-selected-search-backend)
and run the functional search checks below. Use actual configured index names;
equal counts alone do not prove scoped retrieval or citation correctness.

## Understand stored-document refresh and handle failures

Use stored-document refresh after compatible processing changes or saved
document reviews. Installing changed code requires an image rebuild; routine
refresh runs use the running application without restarting consumers.

Use the [section 2 refresh commands](../code-changes.md#reprocess-existing-documents-after-processing-or-review-changes)
for preview and one-source apply. Use [reindex commands](../code-changes.md#repair-missing-or-stale-document-and-memory-search-indexes)
only to reconcile existing document text/vectors; memory uses its separate backfill.

Wait for imports/promotions to finish and avoid starting new ones during apply.
Read-only chat may continue, with a possible temporary retrieval gap during source
projection replacement. Dry-run performs no conversion/model calls or writes;
final chunk/selection/reference blockers may appear only during apply.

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
restore. Stored-document refresh does not migrate vector dimensions or recover source records that
were already cleared from Postgres.

Use the [retrieval comparison procedure](../quality/testing-and-search-evaluation.md#compare-search-quality-before-and-after-a-change)
before and after one-source trials.

## Apply document review changes or adjust search ranking

For document review, use [document processing update commands](../code-changes.md#reprocess-existing-documents-after-processing-or-review-changes).
Saving an active document review updates metadata. Dry-run then apply stored-document refresh for
that indexed child source to update representations, inspecting any quotation,
section or protected-citation blocker. Do not force `--reindex` as a substitute
for generating changed chunks: it copies existing Postgres text/vectors only.

For ranking-only changes, keep a default-off baseline and alter one optional ranking switch
at a time. Recreate affected consumers for private environment changes; no
conversion, SQL migration, mapping change or database clearing is required.
Inspect reranker latency/order and `applied`/`fallback`/`disabled` diagnostics.
Failure of an optional reranker should retain deterministic search results;
it does not imply that OpenSearch must be rebuilt.

## 6. Test document and memory search directly

Run the [direct document and shared-search checks](../setup-instructions/06-testing-and-first-use.md#5-test-document-and-memory-search-before-testing-chat)
with a phrase from an approved known source. Test chat separately and inspect the
actual tool trace: a document-only lookup should use an evidence tool, while a
documented/historical question should use shared knowledge as appropriate. A
graph-only or memory-only chat does not qualify the document search engine.

## 7. Find the next check for a specific problem

| Symptom | Check first |
| --- | --- |
| `/tmp` runtime vanished | Re-export approved host CA/Nexus settings; run Docling `start`, `smoke`, and restore models |
| Converter busy/not ready | Inspect owned process/log and resource limits; managed stop/start; check job attempts |
| Port 5001 occupied | Identify owner; do not kill arbitrary Python processes |
| Saved dependency lock mismatch | Compare interpreter/source/requirements; preserve records and obtain reviewed compatible state |
| Pip TLS/auth/wheel failure | Restore company trust/auth or request missing pinned wheel; do not disable TLS/change registry |
| OpenSearch CA `IsADirectoryError` | Stop affected consumer, repair exact host regular-file bind source, recreate consumer |
| OpenSearch missing index/HTTP 404 | Verify configured name; count active Postgres data; run projection backfill |
| Memory backfill import cycle | Verify lazy evidence export and import dependencies; rebuild shared consumers before retrying |
| Search silently uses Postgres | Inspect mode and OpenSearch error/CA/dimension settings; require intended diagnostics |
| Job stays queued | Inspect evidence-worker, shared upload path, converter readiness, queue/stage/attempt and claim/retry state |
| Wrong/absent PostgreSQL cluster | Inspect actual retained volume/graphroot/version; restore known data instead of initializing empty replacement |
| Neo4j password rejected | Confirm attached store and stored credential; env edit does not rotate password |
| Nested UUID/date JSONB error | Verify session JSON serialization patch/version; no data clearing |
| Chat 200 but empty UI | Correlate payload, browser errors, trace and source/image identity |
| Follow-up loses subject or old topic overrides new one | Inspect session-history normalization and context selection; do not clear memory |
| Blank saved-chat options | Verify saved-chat selection HTML chooser, CSS and browser bundle; do not infer deleted sessions |
| Impact query runs for minutes | Compare bounded reachability repository/helper and real query status; preserve graph data |
| Reranker unavailable | Inspect `reranker=fallback`; deterministic results should remain usable |
| Index exists but empty | Active Postgres count and projection result |
| Correct document, wrong passage | Rank inspection, chunk coverage, query/filters; not automatically extraction failure |
| Gateway rejects JSON or returns prose | Matching client/settings, JSON parsing/schema checks and bounded retries |

## 8. Stop services, roll back changes, or handle low disk space

Use [workspace stop/start](../setup-instructions/07-recovery-and-maintenance.md#stop-and-restart-the-workspace-without-deleting-data),
[storage pressure guidance](../setup-instructions/07-recovery-and-maintenance.md#handle-storage-pressure-without-deleting-application-data),
and [backup and rollback](../setup-instructions/07-recovery-and-maintenance.md#back-up-data-and-roll-back-code-or-search-settings).
The [dedicated-store full reset](../code-changes.md#1-rebuild-after-code-changes-including-when-disk-space-is-limited)
is a separate low-disk procedure affecting every container/image in that Podman store.
