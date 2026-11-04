# Reliability And Day-2 Operations

[Interview index](README.md)

This chapter explains reliability in general and then applies it to the System
Dependency Platform. It explains the platform's contract, release, runtime,
data, observability, and recovery controls as one complete operating system.

## Application design

The implemented stores are Neo4j, authoritative Postgres and rebuildable
OpenSearch document/active-memory projections. The API and both workers share
one backend image. Company Docling is a temporary host runtime; persistent
uploads, conversion artifacts and database state survive converter loss.
Native conversion is an explicit alternative, not a silent downgrade after
failed OCR. `/health` is process liveness, not complete dependency readiness.

The later chapters retain a production reliability design exercise. Versioned
API adapters, runtime feature switching, immutable release automation, canaries,
full readiness/SLO instrumentation and live telemetry/discovery are not all
implemented controls. Explain them as improvements you would introduce.

### Deployment, refresh, reindex and recovery are different operations

| Operation | What it changes | Container action |
| --- | --- | --- |
| Deploy new backend/RAG Python | Installed code shared by API and workers | Build backend and recreate all consumers |
| Stored-document refresh | Versioned chunks/vectors and document search projection | Run installed command; no restart |
| Projection-only repair | OpenSearch copy of intact Postgres chunks/vectors | Backfill or stored-document refresh `--reindex`; no restart |
| Restore missing temporary converter | Docling software/models under `/tmp` | Restore converter; recreate consumers only if loaded runtime settings changed |
| Change app environment | Settings loaded by selected processes | Recreate affected consumers; image build usually unnecessary |

Content filtering works on existing chunks after code deployment. Its improved
chunking requires processing existing sources, which stored-document refresh automates from stored
files. A first refresh may call Docling on those originals; it is still real
processing. Routine refresh does not require clearing Postgres, OpenSearch or
Neo4j, and it does not reinstall either converter or search software.

Stored-document refresh prepares replacements, commits a source-level Postgres checkpoint, then
reconciles source-scoped search entries. Projection failure remains pending and
the same command resumes it. This is not an atomic transaction across stores;
chat search can temporarily see incomplete results. Private caches and old-chunk
snapshots help recovery but are not a tested database restore. Referenced changed
chunks and ambiguous section selections stop for review; vector-dimension changes
need a separate compatible schema/index migration.

Report-v22 [evaluation](rag-evaluator.md) separates quality scores from execution
errors. A green OpenSearch node, HTTP 200 or zero-exit benchmark is only partial
evidence. Compare quality on a representative reviewed corpus and inspect individual
failures before drawing conclusions from aggregate scores.

### Current failure controls and gaps in the code

The [chat route](../../backend/app/api/graph_ai_routes.py) uses a process-wide
bounded semaphore and per-session locks. Saturation maps to HTTP 429, session
lock timeout to 409, and validated domain errors to 400. These are in-process
controls; multiple API replicas would need a deliberate cross-process session
coordination design. They are not company SSO or a distributed rate limiter.

The [evidence worker](../../backend/app/evidence_worker.py) claims one job at a
time, maintains a 30-second heartbeat, and asks the
[repository](../../backend/app/repositories/evidence_repository.py) to recover
stalled jobs. Claims use `FOR UPDATE SKIP LOCKED`; attempts and max-attempt state
bound retries. This supports recoverable processing, not an exactly-once promise
across Postgres, uploads and OpenSearch. The memory worker's `--memory-only` mode
keeps evidence jobs on their separate consumer.

The [retriever](../../backend/app/services/evidence/retrieval.py) distinguishes
OpenSearch failure from a successful empty result. Errors can fall back to
Postgres; empty results stay empty. An optional reranker failure retains
previous deterministic ranking and the selected backend, with fallback diagnostics.
A future circuit-breaker service is different from these existing exception paths.

The [agent coverage check](../../backend/app/services/ai_agent/evidence_sufficiency.py)
separates failed sources, empty successful searches, and unsupported coverage.
It permits only bounded read-only recovery and passes gaps to writing and
verification. It is not proof of semantic entailment or a uniform time/cost
budget across all model and database calls. The company session selector,
refresh CLI and bounded reachability remain source-specific implementations.

For acceptance, use both the [document benchmark](rag-evaluator.md) and real
agent/browser checks. Offline tests can establish deterministic budgets and
failure paths; they do not establish gateway reliability, deployed OCR quality,
latency SLOs, automatic backup/restore, or successful company rollout.

## Contents

- [Application design](#application-design)
  - [Current failure controls and gaps in the code](#current-failure-controls-and-gaps-in-the-code)

- [1. What Reliability Means](#1-what-reliability-means)
- [2. The Main Reliability Layers](#2-the-main-reliability-layers)
- [3. Does API Versioning Count?](#3-does-api-versioning-count)
- [4. Design Changes So They Can Be Reversed](#4-design-changes-so-they-can-be-reversed)
- [5. Make Runtime Failures Controlled](#5-make-runtime-failures-controlled)
- [6. Observe What Users Experience](#6-observe-what-users-experience)
- [7. Recovery Is a Product Capability](#7-recovery-is-a-product-capability)
- [8. Platform Reliability Controls](#8-platform-reliability-controls)
- [9. Reliability Architecture For This Project](#9-reliability-architecture-for-this-project)
- [10. Operating Discipline](#10-operating-discipline)
- [11. Release Checklist](#11-release-checklist)
- [12. Durable Decisions](#12-durable-decisions)

## 1. What Reliability Means

Reliability means that the product continues to provide the behavior users
need, at an acceptable speed and accuracy, even when code, infrastructure, a
dependency, or an operator makes a mistake.

Day 1 is getting the product deployed. Day 2 is everything that follows:

- detecting that something is wrong
- understanding what changed
- limiting how many users are affected
- restoring service safely
- repairing or replaying incomplete work
- upgrading the product without corrupting data
- learning enough that the same failure is less likely to happen again

A reliable product is therefore not merely one that rarely fails. It is one
that fails in a controlled and visible way and is easy to recover.

The simplest mental model is:

```text
prevent -> detect -> contain -> recover -> learn
```

No single technique covers all five stages. Tests help prevent defects, but do
not recover production. Monitoring detects failures, but does not make a
database downgrade safe. API versioning protects client contracts, but does not
restore lost data.

## 2. The Main Reliability Layers

| Layer | Question it answers | Typical controls |
| --- | --- | --- |
| Product behavior | Does the feature do the right thing? | acceptance tests, validation, safe defaults |
| API contract | Can old and new clients communicate? | versioning, schemas, contract tests, deprecation policy |
| Release | Can change be limited and reversed? | immutable images, feature flags, canary rollout, rollback |
| Data | Will old and new code understand stored data? | expand-and-contract migrations, backups, restore tests |
| Dependency | What happens when another system is slow or down? | timeouts, bounded retries, circuit breakers, bulkheads |
| Operations | Can an operator see and repair a failure? | logs, metrics, traces, alerts, dashboards, runbooks |
| Organization | Are decisions and ownership clear? | service owners, SLOs, incident review, change records |

Reliability comes from combining these layers. Adding `/v1` to a URL improves
only the API-contract layer unless the surrounding release and data practices
also change.

## 3. Does API Versioning Count?

Yes. API versioning is useful when the shape or meaning of an API must change
in a way that is not backward compatible.

Examples of breaking changes include:

- removing or renaming a response field
- changing a field from a string to an object
- changing the meaning of a status or enum value
- making an optional request field mandatory
- changing error behavior in a way clients cannot understand

A common URL convention is:

```text
/api/v1/graph/full
/api/v2/graph/full
```

`/api/v1` is usually clearer than `/backend/v1`: clients care about the public
API contract, not the internal name of the server component.

### What versioning makes possible

The server can temporarily support both contracts. Clients can move to `v2`
gradually, and an operator can route a client or feature back to `v1` if the
`v2` contract is faulty.

For example:

```text
Graph feature -> /api/v2/graph/full
Chat feature  -> /api/v1/ai/query-graph
CSV import    -> /api/v1/import/csv
```

If only the new graph endpoint is broken, a feature flag or gateway rule could
send graph reads back to `/api/v1/graph/full` while leaving chat and import
unchanged.

### What versioning does not solve

Keeping `/v1` does not guarantee that it can still run. A rollback can fail if:

- `v2` performed an irreversible database migration
- both versions use the same broken service implementation
- `v2` wrote data that `v1` cannot read
- the old container image is unavailable or its configuration was lost
- a frontend build hard-codes only the `v2` URL
- an external provider changed or is unavailable

API versioning is contract compatibility, not a complete rollback system.

### Do not copy the whole backend for every version

Prefer thin versioned route and schema adapters over duplicated applications:

```text
/api/v1 route + v1 request/response models --\
                                           -> shared domain service -> repository
/api/v2 route + v2 request/response models --/
```

The service should contain the business behavior. Each API version validates
its own request and maps the shared service result to its promised response.
This lets contract versions coexist without fixing the same business bug in
multiple copied codebases.

Create `v2` only for a real breaking change. Additive changes, such as a new
optional response field that old clients ignore, normally stay in `v1`.

### A safe version lifecycle

1. Document the `v1` contract and protect it with contract tests.
2. Add `v2` alongside `v1`; do not replace `v1` immediately.
3. Deploy code that can serve both versions.
4. Send internal or canary traffic to `v2` first.
5. Observe error rate, latency, correctness, and resource use.
6. Move more traffic only when the measurements are healthy.
7. Keep a tested switch back to `v1` for the agreed compatibility window.
8. Announce deprecation, measure remaining `v1` use, and remove it deliberately.

Do not silently retry every failed `v2` request against `v1`. Automatic
fallback can duplicate writes or hide a serious semantic defect. Operator-
controlled routing is safer. Automatic fallback is reasonable only for
explicitly idempotent reads with well-defined failure conditions.

## 4. Design Changes So They Can Be Reversed

### Feature flags

A feature flag separates deploying code from enabling behavior. A release can
contain the old and new paths while an operator enables the new path for one
environment, user group, or percentage of traffic.

Good flags have:

- an owner and purpose
- a safe default
- an expiry or removal date
- audit history
- tests for both enabled and disabled behavior

A flag is especially useful for choosing a new endpoint implementation,
retrieval algorithm, AI workflow, or UI panel. It should not become a permanent
substitute for cleaning up old code.

### Small, immutable releases

Build a release once and identify it with an immutable version or commit hash.
Promote that exact artifact between environments. Do not rebuild "the same"
release from changing dependencies. Record which frontend, backend, worker,
configuration schema, and database migration set belong together.

Small changes are easier to test, understand, and reverse than releases that
mix many unrelated features.

### Progressive delivery

Use progressively larger exposure:

```text
development -> automated tests -> staging -> internal/canary -> partial -> full
```

Define automatic stop conditions before rollout. Examples are a higher 5xx
rate, increased p95 latency, worker backlog growth, or a graph-query correctness
check failing. A rollout without measurements is only a slow deployment, not a
safe canary.

### Database expand-and-contract

Database changes are often the hardest part of rollback. Prefer three phases:

1. **Expand:** add new nullable columns, tables, indexes, or fields without
   removing what old code uses.
2. **Migrate:** deploy code that can read old and new forms, write the new form,
   and backfill existing records in bounded batches.
3. **Contract:** remove the old form only after all readers have moved and the
   rollback window has closed.

During a rolling change, code version N and N+1 must both work with the expanded
schema. Treat a destructive schema change as a separate release. A backup is
important, but restoring a large live database is much slower and riskier than
maintaining backward compatibility.

For Neo4j, the same rule applies to labels, relationship properties, and stable
IDs. Add and backfill first; switch readers second; remove obsolete graph data
last.

## 5. Make Runtime Failures Controlled

### Timeouts and bounded retries

Every network call needs a timeout. Retry only failures likely to be temporary,
such as selected connection errors, rate limits, or 5xx responses. Use
exponential backoff and jitter, and cap both attempts and total elapsed time.

Do not blindly retry validation failures or non-idempotent writes. A retry must
not create a second import, memory, incident, or relationship. Use idempotency
keys, unique constraints, job IDs, or transactional upserts where duplicate
execution is possible.

### Circuit breakers and bulkheads

A circuit breaker stops repeatedly calling a dependency known to be failing and
tests it again after a cooldown. A bulkhead gives expensive work its own bounded
capacity so it cannot consume every worker or connection.

For this product, graph chat, evidence processing, graph reads, and imports
should not all be allowed to exhaust the same capacity. When the AI provider is
slow, deterministic graph browsing should remain usable where possible.

### Graceful degradation

Decide which partial behavior is still useful. Examples include:

- show the dependency graph when AI chat is unavailable
- return graph evidence without historical-memory enrichment
- queue document processing while keeping uploaded-source status visible
- mark a data source as unavailable instead of inventing an answer

Degradation must be visible. A partial answer should identify missing sources;
it should never look like a complete result.

## 6. Observe What Users Experience

Health endpoints have different jobs:

- **liveness:** is the process alive, or should it be restarted?
- **readiness:** can this instance safely receive traffic?
- **dependency/status:** which required or optional downstream systems work?

Do not make liveness depend on every external system; a database outage could
otherwise cause every API process to restart continuously. Readiness can check
the minimum dependencies needed to serve its traffic. A richer status endpoint
can report optional capabilities separately and must not reveal secrets.

Start with a small set of service-level indicators (SLIs):

- request success rate by route and version
- p50, p95, and p99 latency by route and version
- worker job success, failure, retry, and queue age
- dependency timeout and error counts
- graph query and database pool latency
- frontend error rate for important user journeys

Turn user expectations into service-level objectives (SLOs). An example, not a
project commitment, is: "99.9% of graph-read requests succeed within the
monthly measurement window, excluding agreed maintenance." Choose targets from
real user needs and operating capacity rather than copying a fashionable
number.

Logs should be structured and include a request or correlation ID, release
version, route version, operation, duration, and safe error category. Metrics
show that a problem exists, traces connect a request across components, and
logs explain individual events. Avoid credentials, full prompts, raw sensitive
documents, and unrestricted user content in telemetry.

Alerts should describe a user-impacting condition and point to a runbook.
Alerting on every exception creates noise; alert on sustained symptoms such as
SLO burn, high queue age, or a required dependency remaining unavailable.

## 7. Recovery Is a Product Capability

A rollback plan should answer:

- Which exact artifact and configuration will be restored?
- Can the old code run against the current database schema and data?
- Which feature flag or routing rule limits the rollback to one capability?
- What happens to work already queued or in progress?
- How will operators verify recovery?
- Who can authorize the change?

Backups are not proven until a restore has been tested. Record recovery point
objective (RPO), the acceptable amount of lost data, and recovery time objective
(RTO), the acceptable restoration time. Test Postgres and Neo4j recovery in a
separate environment and verify application-level behavior afterward.

Keep short runbooks for common failures: database unavailable, AI provider
unavailable, memory-worker backlog, failed evidence job, bad frontend release,
and bad migration. Runbooks should contain commands or console actions,
expected output, stop conditions, verification, and escalation ownership.

After a meaningful incident, write a blameless review covering impact,
timeline, detection, contributing conditions, recovery, and a few owned follow-
ups. The goal is to improve the system, not to find a person to blame.

## 8. Platform Reliability Controls

The platform combines the following reliability controls:

- FastAPI routes delegate to service and repository layers, which provides a
  good seam for thin versioned API adapters.
- The React frontend centralizes API access under `frontend/src/api` and uses
  `VITE_API_ROOT`, making endpoint policy easier to control than scattered
  `fetch` calls.
- Stable `systemId` values protect graph selection and references from display-
  name changes.
- CSV import is preview-first and writes only during an explicit apply action.
- Graph chat exposes approved typed tools instead of model-generated database
  queries.
- Postgres is authoritative for session, memory, evidence, job, and audit state;
  Neo4j is authoritative for dependency topology.
- The backend and memory worker share one image, reducing code-version drift
  between those two consumers.
- Compose defines restart behavior and health checks, and starts the frontend
  and worker only after the backend process is healthy.
- Concurrency limits, per-session locking, bounded job attempts, selected AI
  retries, and focused tests protect the workflows.

The controls address these operational failure risks:

- Versioned public contracts isolate breaking changes. Unversioned graph,
  AI, import, evidence, and Telegram paths are compatibility aliases where
  needed, not an excuse to skip deprecation and contract testing.
- A process-only `/health` response is liveness, not database or provider
  readiness. Separate readiness and capability status checks cover Neo4j,
  Postgres, shared upload storage, and configured model providers.
- A build-time frontend API root cannot reliably switch one capability during
  an incident. Runtime policy and operator-controlled gateway routing allow
  per-feature version switching without depending on a frontend rebuild.
- Local Compose tags are development conveniences. Production artifacts have
  immutable release IDs and a tested retrieval and rollback path.
- Rollback is not only image replacement: feature switches, SLO stop
  conditions, canary policy, compatibility windows, and restore drills protect
  the whole user journey.
- Fresh-database schema scripts are not a safe live-upgrade procedure.
  Ordered expand-and-contract migrations keep old and new application and
  worker versions compatible while data is backfilled.
- Prometheus metrics, Loki logs, traces, Kubernetes discovery, and OpenSearch
  retrieval carry source status and bounded time windows. Their outages cause
  explicit capability degradation, not fabricated investigation evidence.

## 9. Reliability Architecture For This Project

### API contracts

Public contracts use `/api/v1` with documented compatibility and deprecation
policy. Breaking changes introduce another contract version alongside the
supported version. Unversioned routes remain compatibility aliases only where
existing clients require them.

The logical versioned adapter layout is:

```text
backend/app/api/v1/graph_routes.py
backend/app/api/v1/ai_routes.py
backend/app/api/v1/import_routes.py
backend/app/api/v1/evidence_routes.py
backend/app/api/v2/...
backend/app/services/...                 shared domain behavior
backend/app/repositories/...             shared data access
```

Version request models, response models, and mappings at the API boundary. Do
not fork `GraphService`, memory rules, Cypher, or AI safety policy merely because
the URL version changes.

Publish and test the OpenAPI contract. Contract tests should confirm required
fields, stable IDs, status codes, and the `{ "error": "..." }` envelope. A
consumer test should build the frontend against the intended backend contract.

### Feature-level switching

Keep logical frontend clients by domain, such as graph, chat, import, and
evidence. Runtime configuration and a gateway mapping select the
contract version per domain:

```text
graphApiVersion    = v2
chatApiVersion     = v1
importApiVersion   = v1
evidenceApiVersion = v1
```

The configuration should be allow-listed, auditable, and served from a trusted
backend or deployment source. It must not expose secrets. Prefer an operator-
controlled server or gateway switch for emergency rollback because it does not
depend on every browser refreshing cached configuration.

If the `v2` graph response proves faulty, switch only graph traffic to `v1`,
then verify graph loading, node selection, highlighting, inspection, and chat-
driven graph actions. Chat may still depend on the same graph services, so test
that dependency instead of assuming the URL boundary isolates it.

### Release identity and compatibility

Tag frontend and backend images with an immutable release ID. Expose that ID in
safe health metadata and logs. Maintain a release compatibility table:

| Component | Must be compatible with |
| --- | --- |
| Frontend N | API versions it may call |
| Backend N | current and previous expanded database schema |
| Memory worker N | job payloads already queued by supported backends |
| Migration N | backend and worker versions allowed during rollout |

Version asynchronous job payloads as carefully as HTTP payloads. A new backend
can enqueue work that an old memory worker does not understand unless the job
schema remains backward compatible or the worker deployment is coordinated.

### Project-specific health and degradation

The proposed production design would expose cheap liveness separately from
readiness and capability status. The current source exposes `/health` liveness
only; the following response is a design example, not an existing endpoint. Dependencies are classified rather than reduced to one vague boolean:

```json
{
  "status": "degraded",
  "release": "<immutable-release-id>",
  "required": {
    "postgres": "ok",
    "neo4j": "ok"
  },
  "optional": {
    "aiTextProvider": "unavailable",
    "aiEmbeddingProvider": "ok"
  }
}
```

The exact required set may differ by process. The memory worker, graph-read API,
and evidence pipeline do not have identical readiness requirements.

Degrade by capability:

- Neo4j unavailable: graph reads and graph-backed chat are unavailable; do not
  claim current dependency state from memory.
- Postgres unavailable: session, evidence, and long-term-memory functions are
  unavailable; decide explicitly whether stateless graph reads remain enabled.
- AI provider unavailable: retain deterministic graph exploration and queued
  job state; return a clear AI-unavailable error instead of a fabricated answer.
- Embedding provider unavailable: accept work only if it can safely remain
  queued and visible, otherwise reject it clearly before partial processing.
- Shared evidence storage unavailable: stop accepting uploads before creating
  a job that cannot read its file.

### Telemetry for this product

Use route templates and low-cardinality labels; never use user questions,
system names, session IDs, or document names as metric labels. The platform's
measurements include:

- `http_requests_total` and request duration by route, method, status, and API
  version
- graph repository query duration and error count by approved operation
- chat request duration, tool count, verifier outcome, and bounded failure type
- active graph-chat requests and concurrency-rejection count
- memory/evidence job queue age, attempts, terminal failures, and stage duration
- AI provider calls, latency, timeout, retry, and empty/invalid response count
- Postgres and Neo4j connection/query failures

Carry one correlation ID through FastAPI, services, repository calls, worker
events, and frontend error reporting. Preserve the existing rule that telemetry
must not leak secrets or unrestricted source content.

## 10. Operating Discipline

These four operating practices keep releases recoverable, measurable, compatible,
and controlled. They are continuous responsibilities, not a backlog of missing
features.

### Practice 1: Keep recovery repeatable

- Define immutable release naming for frontend/backend images.
- Record the running release and configuration revision.
- Expand the deployment checklist with explicit rollback verification.
- Test Postgres and Neo4j restore in a non-production environment.
- Write runbooks for the highest-impact failure modes.
- Carry request correlation IDs and structured error logs across components.

### Practice 2: Measure reliability

- Separate liveness from readiness and capability status.
- Collect route, repository, provider, and job metrics.
- Define a small number of user-centered SLIs and initial SLOs.
- Maintain actionable alerts for sustained user impact and worker backlog.

### Practice 3: Keep contracts and changes safe

- Run contract tests before changing public paths or payload semantics.
- Maintain `/api/v1` and the documented compatibility policy.
- Test operator-controlled flags and gateway routing for risky capabilities.
- Adopt expand-and-contract migrations and version asynchronous job payloads.
- Run staging smoke tests for graph, chat, CSV preview/apply, evidence upload,
  memory review, and Telegram behavior.

### Practice 4: Use progressive delivery

- Use canary deployment with predetermined stop conditions.
- Compare `v1` and `v2` behavior with shadow traffic only where privacy and
  side-effect rules allow it.
- Automate rollback of immutable application artifacts when release metrics
  breach the agreed threshold.
- Keep database rollback a separately designed procedure; do not automatically
  reverse schema or data changes.

## 11. Release Checklist

Before a production change:

- [ ] The user behavior and failure modes are understood.
- [ ] Automated tests and contract tests pass.
- [ ] The artifact has an immutable ID and can be retrieved.
- [ ] Configuration changes are reviewed and versioned.
- [ ] Old and new code are compatible with the rollout database schema.
- [ ] Background jobs queued before and during rollout remain readable.
- [ ] A feature flag or rollback procedure exists for the risky behavior.
- [ ] Dashboards can distinguish the new release and API version.
- [ ] Stop conditions and responsible operator are named.
- [ ] Backup freshness is known, and restore capability has been tested.

After deployment:

- [ ] Health and readiness are correct.
- [ ] Critical user journeys pass smoke tests.
- [ ] Error rate, latency, saturation, and queue age remain healthy.
- [ ] Data correctness checks pass, not only HTTP checks.
- [ ] No unexpected old-version traffic or compatibility error appears.
- [ ] The rollback window remains open until evidence supports closing it.

## 12. Durable Decisions

- Reliability is a property of contracts, releases, data, dependencies, and
  operations together; API versioning is only one control.
- Use `/api/v1` and `/api/v2` for genuinely breaking HTTP contract changes.
- Keep versioned routes thin and reuse shared services and repositories.
- Feature-level rollback requires both versions to remain deployable plus an
  operator-controlled routing or feature switch.
- Use expand-and-contract data migrations so the previous application release
  can operate during the rollback window.
- Never rely on automatic fallback for non-idempotent writes.
- Preserve deterministic graph access when optional AI capabilities fail where
  the data-store dependencies allow it.
- Treat HTTP contracts, asynchronous job payloads, database schemas, AI tool
  contracts, and frontend graph-action responses as versioned interfaces.
- Prefer incremental reliability improvements over a large platform rewrite.
