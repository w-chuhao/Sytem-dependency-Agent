# Spec: Document Replacement and Version History — V1

Status: proposed; awaiting specification review.
Date: December 1, 2026.
Primary users: technical operators and engineers using the application UI.

## Objective

Allow an engineer to select an existing uploaded document, review a complete
replacement file, and confirm its processing. Automatically make the replacement
current when all required processing succeeds. Keep the latest three successful
versions available for inspection, including mixed documents, and give a useful
notice when a saved citation points to an expired version.

The confirmed intent is to keep document knowledge current with a short browsable
history. This specification defines one document-lifecycle feature. Mixed-file
processing, history, retention and citation expiry share its document/version
boundary; they are not separate platform initiatives requiring a capability map.
Platform authentication is an existing production prerequisite to integrate with,
not a new identity platform to build inside this feature.

## Confirmed requirements and proposed assumptions

The following requirements were explicitly confirmed in the requirements interview:

| Area | Confirmed requirement |
| --- | --- |
| User | Technical operators or engineers |
| Entry point | Application UI |
| Update unit | Upload the complete replacement document |
| Activation | Automatic after successful processing; no second activation button |
| Failure | Previous version remains current if replacement fails |
| History | Engineers can browse and read retained previous versions |
| Retention | Latest three successful versions total: current plus two previous |
| Old citations | Citations do not create exceptions to the three-version limit |
| Expired citation | On opening it, show an old-reference notice and link to the latest document |
| Restoration | No dedicated restore action; upload an old file again as a new version |
| Mixed documents | Supported in the first release |

Assumptions proposed for review, rather than silently treated as confirmed:

1. A mixed file is one user-visible document. Its selected sections/category
   child sources activate and expire together; individual child replacement is
   not exposed in V1.
2. The current file/category review remains part of confirmation. Each included
   mixed section must have an accepted category and reviewed system associations.
3. History provides readable extracted content and provenance. Original-file
   download and a format-faithful PDF/Office viewer are not required in V1.
4. Standalone event/metric uploads retain their existing flow and are outside
   document replacement. Supported document formats use the backend capability
   list; adding a format or promising OCR support is outside this change.
5. Expired-citation handling supplies a latest-document link. Automatically
   finding a corresponding new passage, comparing procedures, or rewriting the
   saved answer is deferred.

## Source context and precedence

The [earlier roadmap](../handover/roadmap/document-versioning.md) supplies useful
background. The interview changes two important choices: mixed documents are
included, and cited versions can expire under the strict three-version policy.

The earlier [implementation plan](../tasks/plan.md) and [task list](../tasks/todo.md)
exclude mixed replacement and protect cited versions beyond the default count.
They are draft investigation material and are **not ready for implementation**
against these requirements. After this spec is reviewed, revise those same files
to agree with the accepted spec. Do not treat their old retention/reference-registry
design as an approved requirement or create a competing task list.

Current implementation was inspected in the company candidate at
`company-context/company_code/`: evidence upload/confirmation, mixed-child
creation, worker processing, repository visibility and search projection.
Changed bytes currently become another source; no family replacement/history
feature is established. Mixed ingestion currently creates category child sources
with a shared original and separate jobs. That implementation does not establish
atomic mixed-version activation.

The company candidate is not a verified live checkout. Existing code, mounted
storage, schema, model access and service versions must be checked on the target
before implementation rollout. This spec changes no runtime source or data.

## User experience

1. Open the document library, select a document, and view its current version.
   A mixed document appears once, with its included sections beneath it.
2. Choose **Upload new version**, select a complete file, and see the existing
   document/version alongside the replacement filename. Names can change and
   never automatically select which document gets replaced.
3. Wait for preview preparation when necessary. Review extracted content,
   category/section selections and system associations. Previously confirmed
   associations may be suggested, but old section reviews or passage summaries
   must not silently attach to changed content.
4. Select **Confirm replacement**. Preview alone does not start embedding,
   search publication or activation. The UI explains that successful processing
   activates automatically and that only three successful versions are retained.
5. Follow durable progress through preparation, embeddings, search preparation
   and activation. The engineer may leave and return without losing job state.
6. On success, the new version is current and history is updated. On failure,
   the UI states that the previous version remains current and offers a safe
   retry where allowed. No additional activation action is required.
7. Open a retained historical version to read its content and section structure,
   with a visible historical label and a link back to the current version.

Loading, empty, failure, retry, conflict, forbidden and expired states must be
visible and keyboard accessible. New UI must preserve graph selection/highlighting,
CSV preview/apply, existing evidence imports and document review behavior.

## Functional requirements

### R1: Stable identity and explicit replacement

- Maintain one stable document identity and distinct immutable successful
  versions, source IDs and passage IDs. An old ID must never resolve to different
  replacement text. Expose user-readable version order and activation timestamps.
- Require an explicitly selected document and the current version the engineer
  reviewed. The backend enforces scope, permission and expected-current matching.
- Identical current file bytes are an unchanged result, with no successful
  version or embedding work added. An engineer wishing to change review metadata
  for unchanged bytes uses the existing review/refresh path.
- Identical content elsewhere, the same filename, and a historical checksum
  cannot redirect a replacement to another document. Uploading retained old
  content after a newer version creates a new version instead of reactivating
  or mutating the old version.
- Migration must preserve existing source/citation identity. Group existing
  mixed parents and children using their actual parent relationship; never infer
  document families from filenames. Existing normal standalone/mixed uploads
  remain usable and newly uploaded documents join the same history model.

### R2: Whole-file and mixed-document processing

- Standalone and mixed files follow one whole-file replacement action. Discover
  sections afresh and allow their inclusion, categories and associations to be
  reviewed before confirmation. At least one supported section must be included.
- A mixed version contains its original, selected sections, category child
  sources, passages, vectors and conversion artifacts as one logical group.
  Adding/removing sections or changing categories must not leave stale children
  visible after activation.
- All included parts must meet readiness requirements before the group becomes
  current. A failed included child leaves the entire previous group current;
  excluded sections are not required to process or appear in search.
- Treat transitions between standalone and mixed files as complete new versions
  of the selected document, subject to the same review and group readiness rules.
- Keep classification uncertainty actionable in the review UI; the model never
  grants permission, chooses another replacement target, or bypasses confirmation.

### R3: Automatic activation and search correctness

- Keep previous current content available while preparing the replacement.
  Drafts, partial mixed groups and failed attempts are excluded from ordinary
  document search, AI tool retrieval and context expansion.
- Readiness requires durable content, valid embeddings under the configured
  model/dimensions, accepted review state and the required search projection.
  A configured OpenSearch outage/partial bulk failure blocks activation. An
  intentionally configured Postgres-only deployment uses its durable readiness
  checks; an outage cannot silently change deployment mode.
- Automatically switch document currency and all participating child visibility
  together in one authoritative Postgres transaction after readiness. Exactly
  one successful version is current. Record actor, document/version/job IDs and
  activation result in audit metadata.
- Validate search candidates against Postgres currency/permission, including
  SQL fallback, source-filtered retrieval, parent/neighbour expansion, saved
  context reuse and memory support resolution. Historical/staged index entries
  never become current evidence merely because OpenSearch returns them.
- Reconcile obsolete index entries durably, with bounded candidate refill when
  stale entries crowd current results. Do not promise a distributed transaction
  or zero search-visibility delay between Postgres and OpenSearch.

### R4: Retry and concurrency

- Confirmation is idempotent. Repeated submission of the same confirmed request
  returns the same operation; conflicting payloads or stale current versions
  produce actionable conflicts rather than duplicate versions.
- Serialize confirmed replacements for a document. Multiple engineers may
  prepare drafts, but competing confirmations cannot publish two current groups.
- Retry compatible completed preparation/vectors under the same attempt; do not
  publish duplicate children/chunks or charge all embedding work again solely
  because a worker restarted. Changed review/pipeline identity invalidates reuse.
- A stale/recovered worker cannot overwrite newer progress or activate after
  losing ownership. Check permissions and current-version preconditions again
  before activation. Use bounded retries and expose terminal failure clearly.
- Failed attempts and preview drafts are shown separately from successful
  history and never count toward, or evict, the three successful versions.

### R5: Three-version history and expiry

- After successful v4 activation, v4/v3/v2 are the three retained successful
  versions; v1 becomes expired. A mixed group counts as one version, regardless
  of how many child sources or passages it contains.
- Citations in saved chats, memory evidence, reviews or legacy promotion records
  do not extend this retention limit. Preserve those owner records and their
  historical attribution; do not cascade-delete a memory or saved answer when
  its supporting document version expires.
- Expiry removes ordinary history/citation access to the old content and queues
  durable deletion of its original, conversion artifacts, child records,
  hierarchy, chunks and vectors. Keep minimal authorized identity/audit metadata
  sufficient to identify the expired version and locate the current document.
- Physical deletion is retryable and may lag logical expiry. Show pending cleanup
  and storage pressure honestly. Temporary extra bytes during staging or cleanup
  do not mean a fourth version remains browsable; this is not an instantaneous
  filesystem quota guarantee.
- A shared artifact is deleted only when no retained/in-progress version owns
  it. Validate upload-root ownership and paths. Cleanup cannot affect the current
  version, another document, or an in-progress replacement.
- Saved chat text may independently contain an old quotation. Document retention
  does not erase chat transcripts; reopening its source still reports expiry.
  Audit/tombstone lifetime and abandoned-draft cleanup need a separate age policy.

### R6: Historical and expired citation behavior

- A citation to a retained historical version opens the exact cited content,
  identifies its version as historical and offers the current-document link.
- Opening an expired citation shows, for example:
  **"This answer cited version 1, which is no longer available. View the latest
  document: version 4."** The notice also applies to cited mixed-document children.
- Resolve current identity and permissions when the reference is opened. The
  current version may have changed since the saved answer was created.
- Never silently redirect an old passage ID to new text or represent a latest
  passage as support for the old answer. If updated content is later retrieved,
  label its version and freshness separately; correspondence is not guaranteed.
- If a legacy citation cannot be reliably mapped to a document, return an honest
  unavailable result instead of linking to a guessed filename match. Inventory
  migration coverage and report such legacy limitations before rollout.
- Expired/superseded memory support remains attributable as history, with an
  explicit support status. Do not automatically rewrite, approve or delete the
  memory, restore retired document promotion, or treat missing support as verified
  by the latest file. No proactive saved-answer scanning/rewriting is required.

### R7: Operations and production boundaries

- Use durable background jobs, server-side authorization, scoped diagnostics,
  bounded upload/conversion/embedding work and capacity checks. Reject work that
  cannot be prepared safely without damaging current content.
- Preserve company-approved provider-neutral clients, model assignments,
  embedding dimensions, TLS and private configuration. Keep backend-owned query
  construction and read-only AI tools; replacement is a separate confirmed UI/API
  operation.
- Refresh/reindex/backfill must respect current group membership and never
  resurrect expired or superseded children. Coordinate concurrent review/refresh
  with pending replacement; refuse unsafe in-place changes to retained history.
- Trusted identity and backend permissions are required for a production rollout.
  Browser-provided user/team IDs are not authentication. Identity integration and
  role ownership remain an external platform prerequisite.
- Rehearse migration and restore using Postgres plus originals/artifacts; index
  repair alone is not recovery. Expose pending projection/cleanup, retry state,
  stage duration and disk pressure without document text or provider/credential
  details in logs or UI errors.

## Tech stack and implementation constraints

Reuse FastAPI/Pydantic, psycopg/Postgres/pgvector, existing evidence workers,
backend-owned Docling/native conversion, OpenSearch and React/TypeScript/Vite.
Keep LangGraph/LangChain investigation read-only. Neo4j/system identity and
graph behavior are preserved; this feature does not redesign the graph.

The inspected company candidate declares FastAPI `>=0.115,<1`, Pydantic
`>=2.8,<3`, psycopg `>=3,<4` and pytest `>=8,<9`. Its frontend declares React
`^19.2.4`, TypeScript `^6.0.3`, Vite `^7.2.4` and Vitest `^4.1.10`.
These are manifest ranges, not verified live installed versions. Use existing
lockfiles and the actual target environment during implementation; no dependency
upgrade or new queue/storage vendor is implied.

Postgres remains authoritative for document/version membership, current pointer,
jobs, review and audit. OpenSearch is a rebuildable projection. Uploaded originals
and conversion artifacts require persistent storage independent of either store.
Table names, API URLs, worker leases and module splits are implementation-plan
decisions; the previous plan's specific schema is not locked in by this spec.

## Commands

These are existing checks to run during implementation, not commands executed to
produce this spec. For company candidate checks, use this as the command root:

```powershell
Set-Location C:\Users\86159\Documents\HTX\system_dependency\company-context\company_code
python -m pytest backend/tests/test_evidence_service.py backend/tests/test_rag_refresh.py backend/tests/test_evidence_v4_retrieval.py
python -m pytest backend/tests
Set-Location frontend
npm run test
npm run typecheck
npm run build
```

If Windows `python` resolves to an unavailable app alias, select a verified
project Python interpreter before running these checks; do not infer test
success from an interpreter launch failure. Dependencies must already be
installed. Do not add live credentials to commands or reports.

For local development in the intended frontend root, `npm run dev` starts Vite;
the backend's existing development command is `python -m uvicorn app.main:app --reload`
from its `backend/` folder. These are development commands, not a company rollout
procedure. Company builds, service names, migrations and startup follow the
[handover operations guide](../handover/code-changes.md) after live verification.

## Project structure

Paths below are relative to the intended implementation checkout. The company
candidate occupies `company-context/company_code/` in this workspace.

| Path | Responsibility |
| --- | --- |
| `backend/app/api/evidence_routes.py` | Thin request/response and domain-error translation |
| `backend/app/services/evidence/` | Document lifecycle, mixed processing, review, retrieval, conversion and retention coordination |
| `backend/app/repositories/` | Durable document/source/job membership, transactions and scoped queries |
| `backend/app/evidence_worker.py` | Background job adapter, not document policy |
| `backend/migrations/` | Ordered existing-schema upgrades and fresh-setup parity |
| `backend/tests/` | Focused service/repository/API and integration coverage |
| `frontend/src/api/` | Typed document/version API clients |
| `frontend/src/hooks/` | Loading, replacement review, durable polling and retry state |
| `frontend/src/components/` | Document library, version/history, review and citation UI |
| `handover/` | Company rollout, recovery and operator instructions |

Keep related backend lifecycle helpers in a focused domain package when needed;
do not grow the existing evidence coordinator into a catch-all. Exact new file
paths and task boundaries are deliberately deferred to the revised plan.

## Code style

Follow the repository's thin routes, service classes and repository-owned query
patterns. This existing route illustrates delegation and expected-error translation
(`backend/app/api/evidence_routes.py` in the inspected company candidate):

```python
@router.get("/sources/{source_id}/preview")
def source_preview(source_id: str, scopeId: str = "default-team", service: EvidenceService = Depends(get_evidence_service)) -> dict[str, Any]:
    try:
        return service.source_preview(source_id, scopeId)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
```

Use that separation of concerns while adding explicit request/response contracts
and meaningful conflict/not-found/expired errors. The existing browser `scopeId`
default is not the production authorization design. Prefer readable functions,
intentional domain classes, parameterized repository queries and useful comments
for activation, retry, mixed-group and cleanup invariants. Keep frontend network
calls in API clients and asynchronous state in hooks. Avoid broad style rewrites.

## Testing strategy and success criteria

Use existing pytest and Vitest patterns. Add meaningful behavioral tests around
the new contracts and real Postgres/OpenSearch integration drills for transaction
and projection behavior; unit mocks alone cannot establish concurrency safety.
Converter/model fixtures should be deterministic, with an approved company canary
for actual integration. Do not introduce an arbitrary coverage percentage or
latency SLO without measured needs and agreement.

| ID | Observable acceptance scenario |
| --- | --- |
| AC01 | An authorized engineer selects a document, reviews a whole-file replacement in the UI, confirms once and observes automatic activation |
| AC02 | A renamed replacement targets the selected identity; identical current bytes create no successful version/embedding job; another-family checksum cannot redirect it |
| AC03 | Embedding failure, invalid conversion, missing included mixed section or partial indexing leaves the entire previous version current and searchable |
| AC04 | A mixed replacement adds/removes/reclassifies sections; all included new children become current together and no removed old child remains ordinary evidence |
| AC05 | Standalone-to-mixed and mixed-to-standalone replacements preserve one document identity and a coherent version history |
| AC06 | Request replay, concurrent confirmations, stale reviews and recovered workers cannot create two current versions or duplicate child/embedding work |
| AC07 | Reloading/navigating back restores progress; a retry continues the same compatible failed operation and never automatically activates stale work |
| AC08 | After v4 succeeds, only v4/v3/v2 are readable as retained versions; a saved v1 citation does not prevent expiry; failed attempts never evict v2 |
| AC09 | Retained v3 opens readable historical content/provenance; expired v1 opens an expiry notice and the current family link, including for old mixed child citations |
| AC10 | Expiry never substitutes latest text for old support, deletes the saved chat/memory owner, or silently claims an updated procedure supports the old answer |
| AC11 | Current-only checks hold for OpenSearch hydration, SQL/vector fallback, source filters, context expansion, AI tools, saved evidence reuse and maintenance jobs |
| AC12 | Cleanup retries after file/index/DB failure without deleting retained/shared originals, current content or another document; pending bytes remain visible in diagnostics |
| AC13 | Unauthorized/cross-team/revoked access fails on direct APIs, history/citation resolution, retries and activation; neither model choices nor IDs grant access |
| AC14 | Existing graph actions, CSV preview/apply, ordinary uploads, document review, read-only chat and reviewed-learning admission remain compatible |
| AC15 | Migration/backfill preserves legacy source identity and mixed-group membership; restore and a controlled company canary validate the verified live baseline before production exposure |

Verify historical/expired notices, keyboard access, loading/error/empty states and
navigation manually as well as in UI tests. Fault drills cover crashes immediately
before/after activation, partial mixed readiness, stale index cleanup and physical
deletion. Feature rollback must keep version-aware readers/current membership;
blind downgrade to pre-versioning code is not a recovery strategy.

## Boundaries

**Always:** preserve unrelated work, source/chunk attribution and graph/CSV
contracts; validate scope/permission server-side; make background work durable;
distinguish logical expiry from physical cleanup; test meaningful changed
behavior; synchronize company candidate and affected maintained guides when
implementation is requested.

**Ask first:** resolve changes to confirmed retention, mixed-file scope or user
flow; obtain approval for production migration/cleanup execution, deployment,
new dependencies or changes to company identity/provider/index contracts when
not already authorized. Proposed schema design and local reversible preparation
do not themselves require a separate permission request.

**Never:** silently keep cited document versions indefinitely; rewrite old
citations to different text; partially publish a mixed document; execute
model-generated database queries; turn chat into a write channel; cascade-delete
saved chats/memories as retention; expose secrets/document text in diagnostics;
prune persistent volumes as repair; claim offline work is live deployment.

## Out of scope (deferred)

- Dedicated restore/revert button; upload a prior file as a new version instead.
- Paragraph diffs, automatic filename identity matching or per-child replacement.
- Unlimited citation-protected history or archival compliance guarantees.
- Proactive scanning/rewriting of saved answers after each replacement.
- Automatic old-versus-latest passage comparison or guaranteed citation remapping.
- New document formats, OCR capabilities, embedding-model changes or vector migrations.
- New platform identity provider, telemetry ingestion or observability expansion.
- Format-faithful document viewer/original download, unless required during review.

## Open questions for specification review

1. Confirm the proposed whole-mixed-group activation rule, including standalone/
   mixed transitions. Partial independent publication would require another design.
2. Confirm that readable extracted historical content/provenance is enough for
   V1, without original-file download or a full PDF/Office viewer.
3. Confirm that the V1 expired-citation experience ends at a latest-document link;
   retrieving/comparing the latest corresponding passage remains deferred.
4. Identify the production identity/access owner and actual target environment;
   document corpus/file sizes, storage headroom and processing budgets need live
   measurement. No invented production capacity guarantee is part of this spec.
5. Agree audit/tombstone and abandoned-draft lifetimes. Three-version successful
   history does not by itself define those independent metadata/storage policies.

## Review gate

This file is a proposed specification, not an implementation authorization or
proof of production readiness. Review the assumptions, success criteria and
open questions. After approval, revise the existing plan/task list to include
mixed-group replacement and strict retention. No plan revision, application
implementation, migration, model call, deletion or deployment was performed
while drafting this specification.
