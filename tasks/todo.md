# Tasks: Production Document Replacement and Version History

Plan: [plan.md](plan.md). Status: not started; awaiting plan review.
All task checkboxes describe future work. This file owns task completion status.
Paths below are relative to the company candidate/verified future company checkout,
not the parent Windows repository. New paths are proposed. Keep company provider,
TLS and storage adaptations; do not copy the local backend into the company tree.

Verification shorthand:

- **B:** from the company candidate root, `python -m pytest <listed test files>`.
- **F:** from its `frontend/`, `npm run test -- <listed tests>`, then
  `npm run typecheck`; run `npm run build` for integrated UI checkpoints.
- New test filenames are planned deliverables; commands are not claimed to work
  before implementation. No runtime tests were executed to create this plan.
- Keep feature exposure disabled until the corresponding checkpoint. If a task
  grows beyond five files or one focused session, split it before implementing.

## Phase 1: Foundation

### T01: Establish production access and rollout contract

- [ ] **Task complete**

**Description:** Record the verified target baseline, identity/permission integration,
typed disabled feature/resource settings and external release blockers before building versioned writes. Platform-wide
authentication remains separately owned; this feature consumes it and cannot be
released to production until it exists.

**Acceptance criteria:**
- [ ] Inventory target commit/changes, migrations, workers, mounts, index/model contract and storage; mark unavailable live facts unverified.
- [ ] Specify trusted principal/scope and read/history/replace/retry/admin permissions; forbid browser IDs as authority and record the identity milestone owner/blocker.
- [ ] Define DTO/error/idempotency contract and v1 exclusions; add validated replacement/retention-off defaults and bounded resource settings without changing existing defaults.

**Verification:** Review against `handover/roadmap/document-versioning.md` and the
actual target inventory; require authenticated/cross-team/revoked-user acceptance
cases; B: `backend/tests/test_document_version_settings.py` (new) for disabled defaults
and invalid limits. **Dependencies:** None. **Estimated scope:** M, 4 files.
**Files likely touched:** `tasks/document-replacement-contract.md` (new),
`handover/roadmap/document-versioning.md` (only agreed clarifications),
`backend/app/core/config.py`, `backend/tests/test_document_version_settings.py`.

### T02: Introduce family identity with a history API

- [ ] **Task complete**

**Description:** Add the minimal durable model and scoped paginated document/history
reads. Backfill independent sources without changing existing source/chunk IDs.

**Acceptance criteria:**
- [ ] Ordered additive migration creates family/version membership, current-pointer and one-confirmed-operation invariants; revisions/actors/checkpoints are durable.
- [ ] Restartable backfill and new ordinary-upload creation/completion preserve independent identity and existing IDs; initial pointer publication is transactional, replacement bypass is refused, and checksum rules permit managed families/historical byte repeats.
- [ ] Authorized list/history endpoints return typed current/history/attempt states with bounded pagination; invalid family/version/scope combinations fail.

**Verification:** B: `backend/tests/test_document_versions.py` (new) and existing
`backend/tests/test_evidence_service.py`; run actual migration/backfill
twice against a disposable populated database and inspect constraints.
**Dependencies:** T01 (contract; production identity remains a release gate).
**Estimated scope:** M, 5 files.
**Files likely touched:** `backend/migrations/20261201_evidence_document_versions.sql`
(new), `backend/app/repositories/document_version_repository.py` (new),
`backend/app/repositories/evidence_repository.py`,
`backend/app/api/evidence_routes.py`, `backend/tests/test_document_versions.py`.

### T03: Enforce current-only document reads

- [ ] **Task complete**

**Description:** Apply one eligibility contract to authoritative search hydration,
SQL/vector fallback and context reads before staged/historical versions exist.

**Acceptance criteria:**
- [ ] Managed documents require scope, active source and matching family-current pointer; unmanaged legacy sources retain existing behavior.
- [ ] Source-filtered search, parent/neighbour context and source-level reference hydration reject staged/superseded/purging content in ordinary retrieval.
- [ ] Stale OpenSearch hits trigger bounded deduplicated candidate refill with a fixed total budget and explicit underfilled outcome.

**Verification:** B: `backend/tests/test_evidence_v4_retrieval.py`,
`backend/tests/test_document_version_visibility.py` (new); simulate staged and stale
hits ahead of current results and exercise Postgres fallback.
**Dependencies:** T02. **Estimated scope:** M, 4 files.
**Files likely touched:** `backend/app/repositories/evidence_repository.py`,
`backend/app/services/evidence/retrieval.py`, the two test files above.

### Checkpoint A: After T01-T03

- [ ] Migration/backfill rehearsal and current-only read tests pass; ordinary upload/search remains compatible.
- [ ] Identity integration gaps are explicit; replacement/cleanup stays disabled.
- [ ] Review schema, checksum semantics and access contract before continuing.

## Phase 2: Prepare a replacement safely

### T04: Preview a replacement for a selected family

- [ ] **Task complete**

**Description:** Add a selected-document preview operation reusing conversion and
review preparation without scope-wide checksum redirection.

**Acceptance criteria:**
- [ ] Preview binds a draft to authorized family/current/checksum; identical current bytes return unchanged with no ingestion or embeddings.
- [ ] Preserve confirmed associations for review but generate fresh review proposals; reject unsupported original/replacement categories and mixed classifications.
- [ ] Bound upload and persistent storage use, verify original hash, and keep all prepared draft content out of normal retrieval.

**Verification:** B: `backend/tests/test_document_replacement_preview.py` (new);
test renames, cross-family/cross-scope collisions, stale current IDs, mixed files,
malformed files and insufficient disk with current content unchanged.
**Dependencies:** T03. **Estimated scope:** M, 5 files.
**Files likely touched:** `backend/app/api/evidence_routes.py`,
`backend/app/services/evidence/versioning/preview.py` (new),
`backend/app/services/evidence/conversion/preparation.py`,
`backend/app/repositories/document_version_repository.py`, test above.

### T05: Confirm exactly one replacement operation

- [ ] **Task complete**

**Description:** Atomically validate confirmation, freeze its review/processing
contract and create the versioned job under a family reservation.

**Acceptance criteria:**
- [ ] Permission, expected-current pointer, draft checksum and review digest are checked server-side; stale/busy requests return a typed conflict.
- [ ] Same-key/same-payload replay returns the same job/version; same-key/different-payload and simultaneous confirmations cannot create duplicate active operations.
- [ ] Confirmation transaction records actor/audit, job purpose, projection requirement and reservation; preview alone never authorizes ingestion.

**Verification:** B: `backend/tests/test_document_replacement_confirm.py` (new);
use two real database connections for concurrent confirms and request replay.
**Dependencies:** T04. **Estimated scope:** M, 5 files.
**Files likely touched:** `backend/app/api/evidence_routes.py`,
`backend/app/services/evidence/versioning/service.py` (new),
`backend/app/repositories/document_version_repository.py`,
`backend/app/repositories/evidence_repository.py`, test above.

### T06: Resume staged processing without duplicate work

- [ ] **Task complete**

**Description:** Route replacement jobs through a focused worker service with
durable content/vector manifests; leave ordinary ingestion operational.

**Acceptance criteria:**
- [ ] Persist stable chunk/parent IDs and stage manifests under the new source; preserve old current content through extraction/embedding failure.
- [ ] Resume only matching checksum/review/pipeline/model work; reuse completed vectors, bound attempts/backoff and expose sanitized per-stage status.
- [ ] Claim tokens fence stale attempts on every durable write; external work holds no long family row lock and revoked authorization cannot proceed to publish.

**Verification:** B: `backend/tests/test_document_replacement_worker.py` (new);
kill/recover between chunks, inject stale-worker completion, changed review and
provider errors; assert stable IDs and old-version visibility.
**Dependencies:** T05. **Estimated scope:** M, 5 files.
**Files likely touched:** `backend/app/evidence_worker.py`,
`backend/app/services/evidence/versioning/processing.py` (new),
`backend/app/repositories/document_version_repository.py`,
`backend/app/services/evidence/service.py`, test above.

### Checkpoint B: After T04-T06

- [ ] Preview -> confirm -> staged preparation works through the API; no draft leaks into search.
- [ ] Embedding interruption resumes; stale workers cannot overwrite progress; old current version is unchanged.
- [ ] Review processing/resource budgets and idempotency evidence.

## Phase 3: Publish and reconcile

### T07: Activate only a ready replacement

- [ ] **Task complete**

**Description:** Add strict staged-source projection and a short transactional
current-pointer switch rather than the ordinary best-effort publish path.

**Acceptance criteria:**
- [ ] Verify finite vectors, persisted model contract, every bulk item, expected chunk identities and search visibility; configured OpenSearch failures keep old current.
- [ ] Current-pointer compare-and-swap, source/version statuses, family revision, activation audit and reconciliation work commit atomically after readiness.
- [ ] Crash/retry before or after commit has one observable activation; Postgres-only mode works only when deliberately configured, with permission/lease/review rechecks.

**Verification:** B: `backend/tests/test_document_replacement_activation.py` (new);
fault-inject partial bulk success, count-equal/wrong-ID projection, refresh failure,
stale pointer and both sides of transaction commit.
**Dependencies:** T06. **Estimated scope:** M, 5 files.
**Files likely touched:** `backend/app/services/evidence/versioning/projection.py`
(new), `backend/app/services/evidence/versioning/activation.py` (new),
`backend/app/repositories/document_version_repository.py`,
`backend/app/services/evidence/versioning/processing.py`, test above.

### T08: Keep maintenance operations compatible with versioning

- [ ] **Task complete**

**Description:** Restrict refresh, explicit reindex and parent/search backfills to
current eligible content and coordinate them with pending replacements.

**Acceptance criteria:**
- [ ] Maintenance rejects historical/staged sources and cannot reactivate/reindex them; ordinary current repair remains supported.
- [ ] Refresh shares family/process concurrency checks; concurrent review/refresh cannot silently invalidate replacement preparation or activation.
- [ ] In-place refresh preserves immutable cited IDs/text or refuses changes requiring citation remapping; no API shells out to the refresh CLI.

**Verification:** B: `backend/tests/test_rag_refresh.py`,
`backend/tests/test_document_version_maintenance.py` (new); exercise reindex,
search/parent backfill and refresh while replacement is queued/activating.
**Dependencies:** T07. **Estimated scope:** M, 5 files.
**Files likely touched:** `backend/app/repositories/evidence_refresh_repository.py`,
`backend/app/repositories/evidence_repository.py`,
`backend/app/services/evidence/refresh/service.py`, the two tests above.

### T09: Reconcile obsolete search projections durably

- [ ] **Task complete**

**Description:** Process activation reconciliation records separately from user
success so failed historical-index cleanup is visible and resumable.

**Acceptance criteria:**
- [ ] Cleanup deletes only exact superseded source IDs in the authorized scope; never uses an unbounded family/index delete or removes a newer current version.
- [ ] Index outages, process death and delete conflicts remain pending with bounded retries; duplicate delivery is idempotent.
- [ ] Orphan preindexed drafts and pending activation states are inventoried; diagnostics report reconciliation age/error without document text.

**Verification:** B: `backend/tests/test_document_projection_reconciliation.py`
(new); demonstrate stale candidates are suppressed while cleanup remains failed.
**Dependencies:** T07, T08. **Estimated scope:** M, 4 files.
**Files likely touched:** `backend/app/services/evidence/versioning/reconciliation.py`
(new), `backend/app/repositories/document_version_repository.py`,
`backend/app/evidence_worker.py`, test above.

### Checkpoint C: After T07-T09

- [ ] Real Postgres/OpenSearch canary proves old-current preservation through projection failure and one activation through crash/retry.
- [ ] SQL fallback, stale-hit refill and maintenance paths obey current-only checks.
- [ ] Review failure/status diagnostics; replacement is still restricted to development/staging.

## Phase 4: Preserve historical references

### T10: Resolve an authorized historical citation

- [ ] **Task complete**

**Description:** Add exact version/chunk citation access and the shared durable
pin/lock primitive used by all subsequent reference writers and deletion.

**Acceptance criteria:**
- [ ] Authorized retained historical citations return exact original text/provenance, historical state and current-version link; IDs never resolve to replacement text.
- [ ] Purged references produce explicit expired/unavailable results; unauthorized requests disclose neither document existence nor historical content.
- [ ] Add owner/version/chunk reference registry and transactional lock contract; pin creation fails on purging versions and can serialize against deletion.

**Verification:** B: `backend/tests/test_document_citations.py` (new), including
real-transaction pin-versus-purge races and scope/chunk ownership mismatch.
**Dependencies:** T07. **Estimated scope:** M, 5 files.
**Files likely touched:** `backend/migrations/20261202_evidence_version_references.sql`
(new), `backend/app/repositories/document_reference_repository.py` (new),
`backend/app/services/evidence/versioning/citations.py` (new),
`backend/app/api/evidence_routes.py`, test above.

### T11: Preserve saved-chat citations and refresh reused context

- [ ] **Task complete**

**Description:** Pin saved chat references atomically and revalidate version
currency when assembling future turns, without rewriting old messages.

**Acceptance criteria:**
- [ ] Session event/state citation writers and owner expiry/deletion use the shared reference transaction; supported payload shapes are documented/tested.
- [ ] Family revision changes invalidate cached current evidence; old transcript citations remain accessible and marked historical on subsequent reads.
- [ ] Follow-up prompts cannot silently reuse superseded text as current; retained JSON-only legacy references remain protected pending inventory.

**Verification:** B: `backend/tests/test_document_session_references.py` (new);
save before activation, resume after activation, expire an owner, and race saving
a new citation against purge reservation.
**Dependencies:** T10. **Estimated scope:** M, 5 files.
**Files likely touched:** `backend/app/repositories/postgres_session_repository.py`,
`backend/app/services/memory/short_term/session_memory.py`,
`backend/app/services/memory/short_term/session_context.py`,
`backend/app/services/evidence/versioning/citations.py`, test above.

### T12: Mark superseded memory support for review

- [ ] **Task complete**

**Description:** Preserve original evidence behind reviewed memories while making
changed document support visible to recall and review consumers.

**Acceptance criteria:**
- [ ] Memory support writes/releases participate in transactional reference protection, including stored inactive/legacy records and retryable pending jobs.
- [ ] Superseded support is surfaced for human review and bounded historical resolution; cached support rechecks family revision/currency.
- [ ] Activation does not rewrite/delete/approve memories; writer/verifier context receives support status and retired document promotion stays disabled.

**Verification:** B: `backend/tests/test_document_memory_references.py` (new);
test active, excluded, rejected/retained and pending owners, unavailable support,
cached runs and unchanged reviewed-learning admission.
**Dependencies:** T10, T11. **Estimated scope:** M, 5 files.
**Files likely touched:** `backend/app/repositories/long_term_memory_repository.py`,
`backend/app/services/memory/long_term/source_evidence.py`,
`backend/app/services/evidence/versioning/citations.py`,
`backend/app/repositories/document_reference_repository.py`, test above.

### Checkpoint D: After T10-T12

- [ ] A saved v1 chat/memory citation still opens v1 after v2 activation and is clearly historical.
- [ ] New search/follow-up context uses v2; revoked access and pin-versus-purge races are tested.
- [ ] Audit remaining JSON/reference writers before considering any deletion.

## Phase 5: Complete the product flow

### T13: Browse documents and version history

- [ ] **Task complete**

**Description:** Provide the missing document selection entry point using the
scoped paginated family/history APIs, ready for the replacement action.

**Acceptance criteria:**
- [ ] Users can select a document and inspect current version, prior successful versions, attempts and eligibility for replacement.
- [ ] Loading, empty, pagination, forbidden and failed-history states are visible and accessible; filenames do not determine selection identity.
- [ ] Expose authorized read-only data through typed API clients/hooks; preserve graph and CSV import navigation.

**Verification:** F: `src/components/documents/DocumentLibrary.test.tsx` (new),
then typecheck/build; manually verify graph selection and CSV preview/apply.
**Dependencies:** T02, T03, T10. **Estimated scope:** M, 5 files.
**Files likely touched:** `frontend/src/api/documentApi.ts` (new),
`frontend/src/hooks/useDocuments.ts` (new),
`frontend/src/components/documents/DocumentLibrary.tsx` (new),
`frontend/src/components/ImportWorkspace.tsx`, test above.

### T14: Review and explicitly confirm a whole-file replacement

- [ ] **Task complete**

**Description:** Extend the selected-document flow with replacement upload,
extraction/category review and explicit confirmation of the bound current version.

**Acceptance criteria:**
- [ ] Show existing/current and replacement filenames, fresh review proposals and preselected associations; only Confirm replacement starts ingestion.
- [ ] Typed requests carry expected-current version and stable idempotency identity; no-op, stale/busy conflicts and mixed-document rejection have actionable states.
- [ ] Preview cancellation or selecting another document cannot apply stale async results or replace the wrong family.

**Verification:** F: `src/components/documents/DocumentReplacement.test.tsx`
(new), typecheck; inspect review parity with the existing import UI.
**Dependencies:** T04, T05, T13. **Estimated scope:** M, 5 files.
**Files likely touched:** `frontend/src/api/documentApi.ts`,
`frontend/src/hooks/useDocumentReplacement.ts` (new),
`frontend/src/components/documents/DocumentReplacement.tsx` (new),
`frontend/src/components/documents/DocumentLibrary.tsx`, test above.

### T15: Recover progress and retry from document history

- [ ] **Task complete**

**Description:** Show durable replacement progress after navigation/reload and
provide a controlled retry of the same operation and historical citation links.

**Acceptance criteria:**
- [ ] Status distinguishes preparation, embeddings, projection, activation and post-activation cleanup; old current stays labeled current until the switch.
- [ ] Authorized retry reuses the same version/job, rechecks permission and current pointer, and cannot double-submit; page reload recovers active operation state.
- [ ] History links open exact authorized citations and show expiry/retention reasons; failure messages contain no internal paths/provider bodies.

**Verification:** F: `src/components/documents/DocumentReplacement.test.tsx`,
typecheck/build; manually restart/reopen during a failed embedding/index trial.
**Dependencies:** T07, T09, T10, T12, T14. **Estimated scope:** M, 5 files.
**Files likely touched:** `backend/app/api/evidence_routes.py`,
`backend/app/services/evidence/versioning/service.py`,
`frontend/src/hooks/useDocumentReplacement.ts`,
`frontend/src/components/documents/DocumentReplacement.tsx`, test above.

### Checkpoint E: After T13-T15

- [ ] End-to-end selection -> preview -> confirm -> progress -> activation -> history works; UI tests/typecheck/build pass.
- [ ] Failure/retry, refresh/navigation, unauthorized actions, mixed rejection and existing graph/CSV/document-review flows are verified.
- [ ] Review the replacement-only release candidate with destructive cleanup disabled.

## Phase 6: Introduce guarded retention separately

### T16: Audit references and preview retention decisions

- [ ] **Task complete**

**Description:** Backfill reference pins and generate a bounded dry-run retention
inventory covering all known reference owners and shared artifacts.

**Acceptance criteria:**
- [ ] Inventory/backfill sessions, memory cases/details/links, legacy promotions, reviews and queued/failed-retryable jobs; unknown JSON references block deletion.
- [ ] Dry run selects only successful superseded excess history, defaults to two, reports protected reasons/size and excludes current/in-progress versions.
- [ ] Repeated inventory is restartable; shared files, expired owners and abandoned previews are distinguished without deleting anything.

**Verification:** B: `backend/tests/test_document_retention_inventory.py` (new);
verify v4 current + v3/v2 retained + v1 candidate, referenced v1 exception, failed
attempts, unparseable references and orphan preview accounting.
**Dependencies:** T08-T12. **Estimated scope:** M, 5 files.
**Files likely touched:** `backend/app/services/evidence/versioning/retention.py`
(new), `backend/app/repositories/document_reference_repository.py`,
`backend/app/repositories/document_version_repository.py`,
`backend/app/document_retention.py` (new dry-run CLI), test above.

### T17: Delete only eligible unreferenced historical artifacts

- [ ] **Task complete**

**Description:** Add a separately enabled retention worker using the same
transactional guard as new references, with resumable owned-resource deletion.

**Acceptance criteria:**
- [ ] Under version lock, recheck pointer/pins/jobs and reserve purging; a concurrent reference either protects the version or fails safely before its owner is saved.
- [ ] Delete only verified owned index entries, unshared upload-root artifacts, chunks/parents/vectors; handle symlinks/shared conversion files and preserve scoped tombstones/audit.
- [ ] Retry every cleanup step idempotently; cleanup failure never changes current pointer or hides pending bytes; current and referenced content survive every fault.

**Verification:** B: `backend/tests/test_document_retention.py` (new);
race real transactions, inject file/index/DB failure and process death at each
step, test shared paths/path escape and ensure tombstone returns expired.
**Dependencies:** T16; reference audit and explicit retention review checkpoint.
**Estimated scope:** M, 5 files.
**Files likely touched:** `backend/app/services/evidence/versioning/retention.py`,
`backend/app/services/evidence/versioning/artifacts.py` (new),
`backend/app/repositories/document_version_repository.py`,
`backend/app/evidence_worker.py`, test above.

### Checkpoint F: After T16-T17

- [ ] Review the dry-run inventory and prove reference-writer coverage, purge races and safe artifact ownership.
- [ ] Demonstrate cleanup restart on disposable data and retained-citation access after v4.
- [ ] Keep production deletion disabled until backup restore and release review are complete.

## Phase 7: Prove production readiness

### T18: Rehearse failures against real storage services

- [ ] **Task complete**

**Description:** Consolidate cross-component acceptance tests using disposable
real Postgres/OpenSearch and controlled conversion/embedding fixtures.

**Acceptance criteria:**
- [ ] Concurrency/recovery matrix proves one current pointer, stable retry IDs, old-current preservation and bounded stale-hit refill across crash points.
- [ ] Authorization, revocation, historical citation, pin/purge, current-only maintenance and insufficient-disk cases pass without touching live data.
- [ ] Fixed-corpus current retrieval, source filters, chat citation reuse and Postgres fallback are compared before/after; record latency/resource observations without claiming unmeasured SLOs.

**Verification:** B: `backend/tests/test_document_version_integration.py` (new)
with disposable services, then relevant evidence/chat/memory tests and
`python -m pytest backend/tests`; F: full `npm run test`, typecheck/build.
**Dependencies:** T15, T16, T17. **Estimated scope:** M, 3 files.
**Files likely touched:** `backend/tests/test_document_version_integration.py`,
`backend/tests/document_version_fixtures.py` (new),
`handover/quality/testing-and-search-evaluation.md`.

### T19: Publish the migration and operating runbook

- [ ] **Task complete**

**Description:** Wire fresh/existing setup parity and document feature-off
migration, staged rollout, monitoring, backup/restore and operator recovery.

**Acceptance criteria:**
- [ ] Fresh setup and upgrade apply the same ordered constraints/defaults; all replicas/workers are version-aware before replacement is enabled; live identity gate passes.
- [ ] Demonstrate backup restore for Postgres plus originals/artifacts, capacity headroom and company-compatible backend/worker deployment; canary evidence names the verified live baseline.
- [ ] Release owner accepts replacement first with retention off; retention enablement is a separate recorded decision. Feature rollback keeps version-aware readers/current pointer; no automatic old-binary or destructive SQL rollback.

**Verification:** Rehearse fresh install, populated upgrade, interruption/restart,
restore and one canary replacement/history lookup. Review operator-visible job,
projection/cleanup age, retry, disk and retention-blocker diagnostics. Record
unverified live steps as blockers rather than passing them from local tests.
**Dependencies:** T18 and external platform identity/permission milestone.
**Estimated scope:** M, 5 files.
**Files likely touched:** `backend/migrations/company_setup_migrations.py`,
`backend/migrations/README.md`, `handover/code-changes.md`,
`handover/data/document-processing-and-search.md`, `handover/company/operations.md`.
Verify the live migration loader agrees with the inspected candidate path before editing.

### Checkpoint G: Release review

- [ ] All feature acceptance checks and meaningful regression/integration tests pass; unresolved environment failures are documented.
- [ ] Live baseline, identity, backups/restore, capacity, provider/index contract and mixed-worker rollout are verified.
- [ ] Plan/product review and canary acceptance recorded; replacement and destructive retention have separate enablement decisions.

## Company handoff obligations

When implementation is requested, each slice must synchronize its company source,
tests and affected maintained guides, preserve unrelated work, and follow the
company-context skill. Any requested transfer uses the next revision in the
appropriate existing family after ledger review; sending and deployment need
separate evidence. Do not create a transfer ZIP or update a runtime revision merely
because this planning task created these two files.
