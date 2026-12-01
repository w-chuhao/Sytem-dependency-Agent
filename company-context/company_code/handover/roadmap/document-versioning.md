# Whole-document replacement and version retention plan

[Back to handbook](../README.md) | [Platform roadmap](future-platform.md)

Status: planned work, not implemented. This is an implementation handover for
updating an entire uploaded document. The retention choices below are proposed
defaults from the design discussion, not an existing deletion policy.

## Goal and current behavior

Let a contributor select an existing document, upload its complete updated file,
review it, and explicitly confirm replacement. Backend code handles conversion,
passage generation, embeddings, search updates, and retention. Users do not need
to identify changed paragraphs or run maintenance commands for each update.

Today, uploads reuse matching file checksums within a scope; changed bytes create
a separate source, even with the same filename. There is no content-version
family, replacement UI, automatic supersession, or historical-version cleanup.
The company refresh command is a different capability:

| Operation | Input and purpose | Processing |
| --- | --- | --- |
| Upload new version (planned) | New file contents replacing a selected document | Build a linked version, then switch current search content |
| Refresh RAG (existing company command) | Stored original after processing/configuration or saved-review changes | Reconvert/rechunk/re-embed as needed, with fingerprints and cached vectors; retain source identity |
| Refresh RAG with `--reindex` | Existing Postgres passages and embeddings | Reconcile OpenSearch without conversion or embedding calls |

See [existing refresh safeguards](../company/operations.md#understand-stored-document-refresh-and-handle-failures).
Refresh caches and before-change snapshots do not constitute user document history.

## User flow and version model

1. In a document list/detail view, select a document and choose **Upload new version**.
2. Upload the whole file. Display the selected current version and the replacement
   filename; filenames may change and never determine identity automatically.
3. Show the normal extraction/category preview. Preselect existing confirmed system
   associations for review. Review proposals belong to the new version; do not
   silently copy old passage summaries or reviewed fields onto changed content.
4. Require **Confirm replacement** before ingestion/activation. Show durable job
   progress for conversion, passages, embeddings, indexing, and activation.
5. Keep the old version current while preparing the new one. Activate only after
   its durable content and configured search projection are ready. Show success
   and version history, or an actionable failure/retry state.

Introduce a stable document-family identity in Postgres, separate from immutable
per-version source IDs. Store version order, current-version pointer, predecessor,
uploader, timestamps, processing status, and retry checkpoints. Historical source
IDs and chunk IDs must never resolve to different text. Keep processing refresh
fingerprints separate from content version numbers.

Add scoped document listing/history, replacement-preview, confirm, and retry API
capabilities using the existing upload/job conventions. Carry document ID, version
ID, expected current version, and job state in frontend types. Thin routes delegate
to evidence services; repositories own transactions and constraints. No AI write
tool is introduced. Enforce existing scope checks and integrate the handbook's
planned backend permission model; browser IDs alone are not trusted authorization.

Compare identical uploads against the selected current version: return an unchanged
result without a new version or embedding work. A matching source elsewhere must
not redirect this replacement to another document. Reject stale confirmations or
competing replacement attempts; use a family lock/current-pointer check and
idempotent job identity so retries cannot activate two current versions.

Initial scope is a standalone document. Reject replacement of mixed-document
parents or indexed child sources with a clear explanation until a separately
designed whole-parent/child-family replacement flow exists. Telemetry files,
automatic filename matching, paragraph diffs, and rollback UI are outside v1.

## Processing, activation, and OpenSearch

- Reuse backend-owned conversion, chunk hierarchy, embedding clients, validation,
  and durable worker jobs. Reprocess the complete replacement; generate embeddings
  for all searchable new-version passages. Keep the configured model/dimensions.
  Retries reuse completed preparation/vectors only when their processing identity
  matches. Provider availability, processing time, and embedding costs still apply.
- Store staged passages in Postgres under the new version. Keep them out of normal
  Postgres search/fallback, AI tools, parent/neighbor expansion, and backfill until
  activation. Scope/version checks apply to every candidate hydration path.
- When OpenSearch is configured, bulk-index new chunk IDs, verify per-item success
  and search visibility, then commit the current-pointer switch and supersession
  together in Postgres. Persist projection checkpoints for retries. A configured
  index failure leaves the old version current; Postgres-only deployments use
  durable-content readiness as the activation gate.
- There is no distributed transaction across the two stores. Authoritative
  Postgres checks must suppress staged/superseded candidates even during crashes
  or stale-index windows. After activation, remove old-version entries from the
  search index with retryable, scope/source-bounded cleanup. Filter candidates
  before ranking where practical and refill bounded candidate batches if stale
  entries crowd out current results. A brief cross-store retrieval gap remains
  possible; do not promise atomic visibility across both stores.
- Reuse the existing evidence index and its source/chunk identity fields. Ordinary
  replacement needs document-level writes/deletes, not a full index rebuild.
  Keep version history in Postgres; no OpenSearch mapping change is required by
  this design. Its strict mapping requires an explicit update if future work adds
  indexed version fields. Changing embedding model/dimensions is a separate
  compatibility/migration project, not a document replacement operation.
- Ensure refresh, reindex, and backfill select only current eligible versions and
  cannot reactivate or reindex historical sources. Reuse safe processing/projection
  helpers where appropriate; do not invoke the operator CLI from request handlers.

## Retention, citations, and memory

Default to **one current version plus two historical versions per document**.
Make the historical count a backend configuration with default `2`; current and
in-progress versions do not count toward it. After successful v4 activation,
retain v4 current and v3/v2 historical; v1 becomes eligible for cleanup. Failed
updates never evict successful history. Retry the same failed job rather than
creating additional successful versions; abandoned drafts need a separate policy.

Run idempotent retention cleanup after activation, with a durable retry queue.
Remove eligible versions' originals, conversion/refresh caches, passage hierarchy,
and vectors; retain a minimal audit tombstone (identity, dates, actor, reason).
Verify no retained source shares a file/artifact before deleting it. Limit file
operations to verified upload-store paths. Cleanup failure must not roll back
the current version or delete artifacts belonging to another version.

Preserve versions referenced by durable saved-chat citations, memories, legacy
promotions, reviews, or pending jobs, including records retained but excluded
from ordinary recall. Show **retained because referenced** when this exceeds the
normal history limit. Reference creation and cleanup need a shared transactional
guard so cleanup cannot race with a new citation. Inventory actual reference
storage before implementing deletion; if references cannot be reliably checked,
block cleanup for that version rather than assuming it is unreferenced.

Historical versions remain outside ordinary RAG search. Authorized direct citation
access can open their exact original passage, clearly marked historical with a
link to the current version. Expired unreferenced versions return an explicit
expired/unavailable result, never substitute text from the latest document.
Invalidate version-sensitive retrieval/session caches on activation; reused chat
evidence must recheck currency instead of presenting an old passage as current.

Document replacement does not rewrite, delete, or approve durable memories.
Flag affected memory support for human review and carry superseded-source status
to retrieval/writer/verifier context. Preserve the company policy that document
overviews are temporary and reusable learning requires explicit review; do not
restore the removed document-to-memory promotion feature.

## Delivery and acceptance checks

Implement in stages: Postgres identity/current-pointer migration and invariants;
worker staging/activation/retry and search guards; replacement/history UI;
citation access and cache invalidation; then guarded retention cleanup. Backfill
each existing independent source as its own initial family without inferring
families from filenames. Leave existing mixed-document groups unchanged and
ineligible for replacement until supported. Review migrations and backups before
applying them. This documentation transfer runs no migration or data cleanup.

Required verification for implementation:

- Changed whole-file upload creates one linked version; identical current bytes
  are a no-op; filename changes, cross-scope requests, and checksum matches to
  unrelated sources cannot replace the wrong document.
- Old content stays current through conversion, embedding, and partial bulk-index
  failures. Retry/crash recovery is idempotent, including failure immediately
  before/after the pointer switch and during obsolete-index deletion.
- Concurrent/stale confirmations cannot produce two current versions. Current-only
  checks hold for OpenSearch, SQL/vector fallback, context expansion, saved-chat
  reuse, refresh, reindex, and backfill. Test bounded candidate refill as well.
- After v4, ordinary search returns only v4; history retains v3/v2; eligible v1
  artifacts are removed. Referenced v1 is retained with an explanation. Test
  citation-creation races, shared artifacts, and cleanup retry after failure.
- Historical citations return their exact old text with a warning. Purged versions
  report expiry. Memory support becomes reviewable without automatic rewriting.
- UI tests cover selection, preview/confirm, progress, failure/retry, history,
  mixed-document rejection, and retention exceptions. Run focused backend tests,
  frontend tests/typecheck/build, and a company end-to-end replacement/search trial.

Expose version/job IDs and processing/index/cleanup status in operator diagnostics,
without logging document text or secrets. Roll out with destructive cleanup
disabled until reference checks and a dry-run inventory are reviewed; then enable
the configured retention policy explicitly. Source preparation and offline tests
do not establish live rollout.
