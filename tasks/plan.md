# Implementation Plan: Production Document Replacement and Version History

Date: December 1, 2026. Status: proposed; no implementation or production operation performed.

Source design: [whole-document replacement roadmap](../handover/roadmap/document-versioning.md),
with the [platform production prerequisites](../handover/roadmap/future-platform.md).
Detailed work items and checkpoints: [todo.md](todo.md). That file is the task-status authority.

## Objective and scope

Let an authorized contributor select an existing standalone document, upload its
complete replacement, review the extraction and associations, and confirm the
update. Prepare the replacement in the background, keep the previous version
current until readiness checks pass, and expose progress, retry and history.
Ordinary retrieval uses only the current version. Authorized historical citations
continue to resolve to the exact passage originally cited.

The user selected **whole-document replacement and version history** as the main
scope. Stored-original refresh and projection repair are compatibility paths,
not substitutes for uploading changed content. This plan makes the November 27
roadmap implementable; it does not supersede its retention or safety rules.

V1 supports standalone incident reports, system profiles and general documents.
Reject mixed-document parents, their indexed children, and event/metric files.
Also reject a replacement that becomes a mixed document during classification;
leave the existing document current. Filename matching, paragraph diffs,
whole-mixed-family replacement, rollback UI, embedding-model/dimension changes,
and a platform-wide identity implementation are outside this feature's scope.
Production identity is an external prerequisite, not optional deferred security.

## Evidence inspected and current gaps

The editable local app and company source are different baselines. Findings below
are from the company candidate in `company-context/company_code/`, compared with
the top-level handbook and local evidence service layout. R12 is a documentation
handoff; the snapshot describes R44 runtime changes as prepared, with deployment
unverified. No live checkout, database, gateway or mounted volume was available
to verify. Existing unrelated working-tree edits are preserved.

| Inspected evidence | Existing behavior | Consequence for implementation |
| --- | --- | --- |
| `backend/app/services/evidence/service.py`: `preview_upload`, `confirm` | Scope-wide checksum reuse; changed bytes become a separate source; confirm queues ingestion | Add an explicit selected-family path; preserve ordinary upload behavior |
| `backend/migrations/company_frontend_evidence_schema_2560.sql`: `uq_evidence_sources_active_checksum` | Active content is unique by `(scope_id, checksum)` | Revise deduplication deliberately for independent version families, including return to older bytes |
| `backend/app/repositories/evidence_repository.py`: `finish_indexing`; `services/evidence/opensearch_trial.py`: `try_index_completed_source` | Postgres activation precedes a best-effort search projection; projection errors are logged | Replacement must use a strict readiness gate before switching current version |
| `backend/app/evidence_worker.py`; repository job methods | Job claiming, heartbeats and stalled recovery already exist | Reuse durable jobs; add attempt fencing and persisted replacement checkpoints |
| `backend/app/services/evidence/service.py`: `_process_job`; repository insert methods | New UUIDs are generated per processing attempt; chunk inserts conflict by source/index | Persist stable prepared chunk/parent identities and verify resumed manifests instead of assuming retries are safe |
| `backend/app/services/evidence/refresh/`; `repositories/evidence_refresh_repository.py` | Existing CLI refresh locks a source, preserves matching IDs, blocks some memory references, caches work and checkpoints projection failures | Reuse processing helpers, not its in-place replacement semantics or long transaction around external calls |
| `backend/app/services/evidence/retrieval.py`; repository search/context/backfill methods | Hydration and SQL/context queries rely on source `active` status; one bounded search candidate request | Add authoritative family-current checks and bounded refill for stale-index crowding |
| `backend/app/repositories/postgres_session_repository.py` | Saved events have JSON payloads; session state is persisted separately | Inventory citation shapes; retention cannot rely on memory foreign keys alone |
| `backend/app/services/memory/long_term/source_evidence.py` | Approved memory support is resolved through active original chunks and a per-run cache | Separate historical support from current evidence and revalidate cached references |
| `frontend/src/api/evidenceApi.ts`, `hooks/useEvidenceImport.ts`, import components | Upload/review/job polling exists; no family selection/history/replacement flow | Reuse interactions, add focused document components and explicit typed contracts |
| `handover/roadmap/future-platform.md` | Browser user/scope IDs are attribution, not authenticated identity | Block wider production rollout until backend identity/permissions are verified |

Paths in that table are relative to the company candidate root. The matching
runtime files are not proof of live deployment. The existing refresh tests cover
no-op repeats, cached retries, scoped projection cleanup and some reference
blockers; they do not establish whole-document replacement or historical safety.

## Acceptance contract

1. Replacing document A creates a new immutable source/version within A's family;
   no filename or checksum collision can redirect it to document B. Confirming the
   current identical bytes is a no-op with no ingestion/embedding job. A stale
   expected-current ID is a conflict, including on an otherwise identical upload.
2. Until the new durable content and configured search projection are ready, the
   previous version remains current. One transaction switches the family pointer,
   source/version visibility and activation audit. Failed or stale work cannot
   publish, delete the current version, or produce a second current version.
3. Current-only rules cover OpenSearch hydration, SQL/vector fallback, source
   filters, parent/neighbour context, AI tools, chat reuse, memory support,
   refresh, reindex and backfill. Historical access is an explicitly authorized
   citation/history path, never an implicit expansion of ordinary search.
4. Durable citations resolve their exact old text, with historical labeling and
   a current-version link. Default history is one current plus two successful
   historical versions, with reference-protected exceptions. Cleanup starts
   disabled and never substitutes current text for expired historical content.

## Architecture decisions

### Identity and migration

Use Postgres `evidence_documents` for stable family identity, owning scope,
current-version pointer and a monotonically increasing activation revision.
Use `evidence_document_versions` for ordered attempts, predecessor version,
immutable `source_id`, original checksum, actor, timestamps and processing state.
Keep existing source/chunk IDs usable by existing APIs and saved citations.
Distinguish content versions from refresh fingerprints and pipeline versions.
Attempt numbers may have gaps; history retention counts successful superseded
versions, not failed attempts or preview drafts.

Enforce unique `(document_id, version_number)`, unique version-to-source mapping,
same-family predecessor/current-pointer constraints and one live confirmed
replacement per family. Scope and current pointer must be database-enforced,
not frontend promises. Give historical/purging/purged sources explicit lifecycle
states through an additive migration; do not overload business document metadata
such as `lifecycleStatus` to determine currency.

Backfill each independent existing supported source into its own initial family;
do not infer families from names or identical content. Existing active sources
become the current version; non-active sources have no published current pointer
until successful activation. Leave mixed groups and telemetry on their existing
path. Make the backfill restartable and verify no current/chunk IDs change.
New ordinary standalone uploads must also receive their own initial family/version
through repository creation/preparation helpers. Their initial completion sets
the first current pointer in the source/job completion transaction; a generic
initial-upload completion must refuse to publish a replacement version. This
keeps the library complete after migration without converting ordinary upload
into an implicit replacement or silently changing its existing projection policy.

Replace the scope-wide active-checksum rule for managed standalone documents with
family identity/current-pointer invariants. Preserve the legacy checksum rule
for unmanaged/mixed/telemetry sources. Ordinary upload may continue reusing an
eligible current checksum match; replacement only compares with its selected
family's expected current version. Identical bytes in another family never cause
cross-family reuse. Returning to a historical checksum creates a new version
with new passage IDs; it does not resurrect the historical source.

### Durable workflow and bounded execution

Proposed version flow:

```text
preview preparation -> awaiting confirmation -> queued -> preparing content
  -> embedding -> projecting -> ready to activate -> current -> superseded
                   failures -> retry same version/job
superseded -> retention candidate -> purging -> purged tombstone
```

Preview conversion/classification is allowed before confirmation; search
ingestion, embeddings and activation require explicit confirmation. Use separate
job purpose/version state rather than forcing every detail into current job
stage strings. Extend the constrained stage enum only through migrations where
necessary. Publish typed DTOs for document/version IDs, expected current ID,
job ID/stage, retryability and sanitized error codes.

Bind each confirmation to family, draft checksum, expected-current ID, saved
review digest and an idempotency key. Exact request replay returns the same
operation; changed payload with the same key conflicts. Two drafts may preview,
but only one confirmed replacement may run for a family. Reserve and compare
under a short family transaction. Recheck current pointer and review digest
before activation. A saved review change invalidates prepared work; never
publish content prepared against another review.

Perform conversion, embeddings and indexing outside row-lock transactions.
Persist manifests/checkpoints for original hash, conversion, chunk/parent IDs,
embedding model/dimensions, review digest and projection completion. Reuse
compatible completed work only within the intended version/security boundary.
Workers need bounded retries/backoff, time and concurrency limits, and a claim
token/lease generation checked on every durable stage write and final publish.
A worker recovered after timeout cannot overwrite a newer attempt. Record the
initiating actor and revalidate effective permission before activation/retry;
revocation leaves old content current and the draft in a reviewable blocked state.

### Activation across Postgres and OpenSearch

Reuse the configured evidence index and its existing source/chunk fields; do not
require version fields or a global rebuild. Add an explicit internal projection
reader for the selected staged version: current-only backfill selectors must
not be loosened to index drafts. Validate finite vectors/model/dimensions,
per-item bulk responses, exact expected chunk IDs/content identity and search
visibility before marking projection ready. A count alone is insufficient.

When OpenSearch is configured, its outage or partial failure blocks activation;
do not silently treat the deployment as Postgres-only. A deliberately configured
Postgres-only deployment gates on durable content/vector readiness. Persist the
required projection target/processing contract so a configuration change cannot
accidentally bypass readiness on retry.

After readiness, a short Postgres transaction performs expected-current
compare-and-swap, promotes the new source/version, supersedes the old, increments
family revision and records audit plus durable reconciliation work. Crash after
commit must be distinguishable from failure before commit; retry recognizes
already-activated work and does not switch again.

There is no distributed transaction. Preindexed drafts and stale superseded
hits must fail authoritative Postgres hydration. Keep SQL fallback current-only.
Overfetch/refill with an explicit total-candidate budget, deduplication and a
termination condition so historical hits cannot permanently fill the top result
window. Expose underfilled/partial results when the budget is exhausted. Search
visibility can briefly lag; do not promise atomic cross-store search results.
Currency is checked at authoritative hydration; do not promise a previously
hydrated in-flight answer is linearizable with a concurrent activation.

### Citations, refresh and memory

Separate current retrieval from exact citation resolution. History/citation
access checks current permissions, source/chunk ownership and immutable text.
Retained historical content returns `historical` plus the current version link;
purged content returns an authorized expired/unavailable result (for example
HTTP 410). Unauthorized callers receive no existence/content disclosure.

Introduce a durable reference registry keyed by owner record and version/chunk,
backed by a shared version lock/transaction protocol. Inventory and backfill saved
session events/state, memory admission cases/details, evidence links, legacy
promotions, reviews and pending/failed retryable jobs. Keep pins for retained
owners even when excluded from ordinary recall. New writers persist their
reference and owner atomically; owner deletion/expiry releases pins atomically.
Unknown/unparseable legacy references conservatively block deletion.

Invalidate/revalidate version-sensitive session evidence and per-run support
caches using family revision. Old transcript citations remain historical facts;
future answers cannot reuse them as current passages. Activation records affected
memory support for review without rewriting, deleting or auto-approving the
memory. Existing reviewed-learning admission remains unchanged; retired document
promotion remains retired. Historical support can be opened through bounded,
authorized citation access with explicit superseded-source status.

Refresh/reindex/backfill operate on current eligible versions only. Refresh must
honor the same reference guard before changing/removing cited chunks; keep its
conservative refusal when safe preservation cannot be proven. Citation remapping
and full immutable processing-generation history are separate future work.
Coordinate replacement with refresh on the family lock and processing revision:
concurrent review/refresh changes invalidate the pending replacement or are
rejected, rather than silently racing activation. Never call the operator CLI
from an API route or use it to turn old bytes into a new content version.

### Retention and resource control

Default historical count is `2`, as proposed in the roadmap. Only successful
superseded versions count; current, confirmed in-progress work and references
are always protected. A failed update never evicts successful history. Surface
why a version is retained beyond the default.

Ship replacement with destructive retention disabled. First deliver a paged
dry-run inventory and prove reference coverage. For deletion, lock the version,
recheck currency/pins/jobs, mark it purging, and enqueue idempotent work. New
references serialize with that transition and cannot pin a purging version.
Delete only bounded owned index entries, chunk/vector/hierarchy records and
unshared artifacts within verified upload-root paths; handle shared conversion
artifacts and symlinks explicitly. Maintain a minimal scoped audit tombstone.
Persist each cleanup step so process death resumes safely without rolling back
the active document. Retry failed index/artifact cleanup; do not claim space was
reclaimed while work is pending.

Preview expiry/abandoned draft cleanup needs an explicit age policy separate
from successful-version retention; v1 reports abandoned storage and enforces
quotas rather than silently deleting it. Capacity preflight must reserve room
for old+new originals, conversion, vectors, staging and backups, including
reference-protected exceptions. Under low space, reject new preparation without
damaging current content; do not prune database/upload volumes.

## Task List and dependency graph

The checklist and full per-task acceptance criteria are in [todo.md](todo.md).
Each item targets a focused session and at most five likely files. New modules
listed there are proposed boundaries, not existing implementations. Foundational
schema/reader tasks are deliberate exceptions to UI-first vertical slicing;
they keep later working slices behind a disabled replacement feature flag.

| Phase | Ordered tasks | Checkpoint |
| --- | --- | --- |
| Foundation | T01 access/release contract; T02 family identity/history API and initial-upload compatibility; T03 current-only readers | Existing upload/search still works, no replacement exposed |
| Prepare | T04 selected-family preview; T05 confirmed operation; T06 resumable staged worker | Old content remains current through preparation failures |
| Publish | T07 strict activation; T08 maintenance compatibility; T09 reconciliation | Retry/concurrency/search-failure trial passes |
| Preserve references | T10 historical citation access; T11 saved-chat references; T12 memory support | Old citations work; new answers do not treat them as current |
| Product flow | T13 document browser; T14 replacement review; T15 progress/retry/history details | Authorized end-to-end replacement works with cleanup disabled |
| Retention | T16 reference audit/dry run; T17 guarded cleanup | No deletion until coverage and race tests pass |
| Release | T18 integration failure drills; T19 rollout/restore runbook | Canary acceptance recorded, retention separately enabled |

```text
T01 -> T02 -> T03 -> T04 -> T05 -> T06 -> T07
                         T07 -> T08 -> T09
                         T07 -> T10 -> T11 -> T12
T02 + T03 + T10 -> T13; T04 + T05 + T13 -> T14
T07 + T09 + T10 + T12 + T14 -> T15
T08 + T09 + T10 + T11 + T12 -> T16 -> T17
T15 + T16 + T17 -> T18 -> T19
```

Use the numbered order by default. Backend citation work and the document browser
can proceed independently after their contracts stabilize, with coordinated
edits to shared routes/repositories. This plan does not start parallel agents.

## Verification and rollout

Commands in `todo.md` are **future implementation checks**, not tests run for
this planning task. Run backend checks from the intended implementation root
(`company-context/company_code/` for the company candidate), frontend checks
from its `frontend/`. Unit tests use fixtures/stubs; integration drills need
disposable real Postgres and OpenSearch plus a controlled converter/provider
fixture. Use approved non-sensitive canary documents for company trials.

Required scenarios include ordinary uploads, renamed replacements, identical
current bytes, another-family checksum collisions, A->B->A content, cross-scope
access, permission revocation, stale confirms, competing jobs and stale workers.
Inject death/failure during embeddings, partial bulk indexing, immediately before
and after the pointer switch, stale-index cleanup and physical retention. Test
all current-only paths, historical reference races, unknown legacy references,
shared files and insufficient disk. Preserve graph actions, CSV preview/apply
and normal document review behavior.

Release gates:

1. Verify the live checkout, ordered migrations, mounts, free space, identity and
   permissions, provider/TLS settings and index dimensions; rehearse an actual
   backup restore including Postgres and upload/artifact storage. OpenSearch is
   rebuildable, not an authoritative backup. Preserve approved 2560-dimensional
   company embedding configuration unless live evidence establishes otherwise.
2. Apply additive migration/backfill with replacement and destructive retention
   disabled. Require version-aware readers/workers on all replicas before enabling
   writes; an older worker must not claim replacement jobs it cannot handle.
3. Enable a limited authorized canary with cleanup disabled. Compare fixed-corpus
   retrieval results, exact citations, failure recovery and latency/resource use.
   Confirm current-only behavior through real chat and SQL fallback as well as API.
4. Enable replacement more broadly only after the release owner reviews evidence.
   Separately review retention dry-run output and restore evidence before enabling
   destructive cleanup. Pinned history may exceed the configured count.

Feature rollback disables new replacements/cleanup and keeps version-aware
readers plus the existing current pointer. Do not downgrade to pre-versioning
code after activation or drop new tables as a routine rollback. An operational
content reversal is a separately audited guarded action or a new replacement,
not a v1 rollback UI. Disaster restoration follows the rehearsed recovery plan.

Diagnostics expose document/version/job IDs, stage durations, lease/retry state,
pending projection/cleanup age, stale-candidate drops, failed activation,
retention blockers and disk pressure. Error responses/logs must not expose
document text, credentials, storage paths or provider response bodies. Numeric
latency, throughput, storage and recovery targets are release inputs to measure
and agree, not guarantees invented by this plan.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Live company source differs from snapshot | High | T01 live inventory; preserve newer changes; do not deploy local Gemini adaptations |
| Client-spoofed identity/scope | High | Shared backend policy, deny by default, API/tool/worker tests; production release gate |
| Stale worker publishes after retry | High | Lease fencing, manifest identity and final current-pointer compare-and-swap |
| Cross-store partial success | High | Strict projection readiness, authoritative hydration, durable reconciliation |
| Global checksum policy conflicts with families | High | Managed-family migration, explicit target identity, A->B->A and collision tests |
| JSON references missed by cleanup | High | Reference inventory/backfill, transactional pins, unknown means protected |
| Refresh changes text behind a citation | High | Current-only maintenance, stable-ID checks, reference blockers; no automatic remapping |
| Scarce persistent storage | High | Capacity/quota preflight, deletion disabled initially, protected-history accounting |
| Old binaries bypass new invariants | High | Disabled feature rollout, compatible job routing, all-replica deployment gate |
| Full platform auth expands feature scope | Medium | Named external prerequisite; integrate at shared boundary instead of building feature-local identity |

## Open decisions and review status

- Company-approved identity integration, role mapping and owner of the external
  platform authorization milestone are not established. Proposed permissions:
  read current, read history/citations, replace, retry, administer retention.
- Confirm production corpus/maximum file size, volume headroom, worker budget,
  retry/backoff limits and recovery/latency objectives using live measurements.
- Confirm audit/tombstone lifetime, abandoned preview age policy, and any company
  retention constraints. The two-history default remains a proposal until enabled.
- Assign implementation/release owners and approve the canary corpus and rollout
  window. Plan review is pending; no implementation, migration, transfer package
  or deployment is authorized by the existence of these files alone.

This planning change creates only `tasks/plan.md` and `tasks/todo.md`. Existing
roadmap, snapshot, transfer ledger and prepared packages remain as inspected;
new implementation work must synchronize the company candidate and affected
maintained guides under the company-context workflow.
