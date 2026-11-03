# Future plan and incremental delivery

[Back to handbook](../README.md)

## Product direction

Evolve the dependency viewer into an observability and dependency intelligence platform. Keep the graph as the structural center, add trustworthy current evidence, detect suspicious conditions deterministically, investigate abnormal/user-requested cases with bounded AI, and retain reviewed learning. Do not replace working graph/chat/data services just to match a future diagram.

This roadmap summarizes the existing architectural direction. The delivery order below is a practical sequence for the incoming owner; dates and company resource commitments are not established.

## Phase 0: complete company acceptance

Finish the R24 comparison/merge decision, verify shared-image consumers and CA mounts, repair projections, and record evidence/memory index counts and direct retrieval diagnostics. Reproduce the blank-browser symptom or establish a supported passing case with response/trace/image identity. Inventory backups, identity/access ownership, model routes and storage capacity.

**Done when:** another operator can start the existing application, ingest an approved document, find it with citations, recall eligible memory, explain which backend ran, and recover the temporary converter without resetting data.

## Phase 1: make retrieval quality measurable

Use the existing R25-R28 report-v22 document-retrieval evaluator. Answer Hit,
complete-answer prefix rank, answer MRR and separate reviewed/optional AI precision
are implemented, not future metric work. Label a representative subset, inspect
top-ten passages and explicit denominators, and compare search backends on the
same corpus. Semantic fact coverage, true corpus recall, claim/citation entailment
and full chat-answer evaluation remain separate follow-ups.

Compare R29 filtering on unchanged data, then trial R30 refresh on selected
stored sources to isolate new chunking. R30's safe refresh exists as a candidate;
remaining work includes live acceptance, reviewed citation remapping for blocked
sources, vector-schema migrations and broader processing-stage versioning. Avoid
replacing this with routine database clearing or manual uploads.

Complete document-aware ingestion incrementally. Parent/child passages and bounded context already exist. FAQ pairs, incident-field representations, chapter summaries and derived system-profile/maintenance facts are separate future enrichments. They must retain original source/chunk references and review; enrichment must not silently rewrite the system catalogue.

Next, evaluate query rewriting, conservative metadata filters, multi-passage evidence sufficiency and a cross-encoder reranker. Rerank only after checking that answer passages appear in the candidate set. Cross-encoding cannot recover evidence never retrieved. Add claim-to-citation checks and feedback data after establishing a reproducible baseline.

**Done when:** quality changes can be explained by comparable labeled results, failures distinguish retrieval from generation, and citations point to the passages actually supporting material claims.

## Phase 2: integrate current observability evidence

Introduce backend-owned typed clients/services for Prometheus metrics, one selected raw log backend (Loki or OpenSearch), Kubernetes events and later traces through OpenTelemetry with Tempo/Jaeger or another approved store. Reuse collectors rather than writing custom telemetry collectors into prompts.

Prometheus owns raw time series. The selected log backend owns raw logs. Postgres retains compact findings, incident state and references; memory must not become a raw telemetry store. Avoid duplicating all logs across Loki and OpenSearch without a measured reason. Broader OpenSearch indexes for tickets, incidents, alerts and investigation documents are future additions; current evidence/memory indexes do not implement them.

Expose validated tools for bounded service/time-window queries, counts, trends and representative samples. Backend code constructs PromQL/log queries; the model selects typed parameters. Carry source status and freshness so unavailable telemetry does not become a claim of no errors.

As each connector is introduced, give it narrowly scoped read credentials and
network access. Bound server query time, client wait, returned data, and
concurrency per source. Treat log and document text as evidence rather than
agent instructions. The [production agent boundaries](../../docs/architecture/ai-layer.md#production-agent-boundaries)
describe the full tool, service, execution, and action design.

**Done when:** one known service can be investigated through current metrics/logs using stable IDs, bounded queries, authorization, provenance and explicit partial-source failures.

## Phase 3: deterministic Kubernetes discovery

Build a discovery worker around the Kubernetes API to map namespaces, deployments, pods, services, ingress, storage/workload metadata and events into normalized inventory/relationships. Secret metadata may be relevant; secret values must not become evidence or prompts. Preserve a mapping to existing `systemId` values rather than producing a new incompatible graph identity on every refresh.

Define freshness, deletion/tombstone behavior, reconciliation, cluster/environment identity, permissions and relationship provenance before broad rollout. Kubernetes graph/model extensions require a deliberate versioned schema rather than arbitrary properties from model output.

**Done when:** repeated discovery is idempotent, existing application references remain usable, stale resources are visible as stale, and current workload state can be inspected with evidence.

## Phase 4: monitoring, risk signals, and incidents

Start with a deterministic backend worker, potentially every one to five minutes for selected important systems. Query bounded recent windows, evaluate ready replicas, restarts, error/latency thresholds, log-pattern counts and simple baseline changes. Only suspicious signals trigger similar-history retrieval or model reasoning.

Create typed risk signals and incident candidates linked to systems, time windows, dependency paths and source evidence. Use the graph to estimate blast radius. Report elevated risk and supporting signals, not certainty that a service will fail. Human review should distinguish suspected and confirmed causes/resolutions.

**Done when:** a reproducible abnormal case yields an auditable candidate with evidence, healthy cases avoid unnecessary model calls, and false positives can be recorded to improve thresholds.

## Phase 5: bounded multi-agent investigation

Retain LangGraph as the orchestration layer. Introduce one incident supervisor and specialist nodes/subgraphs only where a capability needs its own reasoning loop. Candidate specialties are Kubernetes diagnosis, evidence/report analysis, cause reasoning, verification, remediation proposal and memory curation. Do not create an autonomous agent per database.

```text
Incident candidate / user request
 -> policy, identity, stable system IDs, environment and time scope
 -> supervisor evidence plan
 -> bounded independent telemetry / Kubernetes / document / memory branches
 -> normalized evidence and explicit source statuses
 -> ranked hypotheses with supporting and contradicting references
 -> verifier and limited additional-evidence pass
 -> report and optional reviewed proposals
```

Use versioned typed contracts such as `EvidenceReference`, `EvidencePacket`, `SourceStatus`, `IncidentCandidate`, `CauseHypothesis`, `InvestigationResult`, `RemediationProposal`, and `MemoryProposal`. These are planned contracts, not a claim that every class already exists. Bound global, session, incident, backend and model concurrency, time, cost and iteration budgets. Resolve scope before parallel fanout. A partial backend failure should remain visible while supported conclusions can still be returned.

Ingestion, discovery, detection, query construction and action execution remain deterministic workers/services. PydanticAI is only a possible narrow structured-output helper, not the default workflow replacement.

**Done when:** a multi-source incident can produce a useful partial report under a source failure, every material hypothesis is traceable, and budgets terminate the workflow predictably.

## Phase 6: channels, proposals, and reviewed learning

Extend the current Telegram adapter for controlled alerts, suggestions and queries. Add Microsoft Teams later as a separate thin company channel if needed. Backend policy decides recipients and permitted content; the model must not send arbitrary outbound messages.

Start remediation with proposals containing target, rationale, evidence, risk, preconditions, verification and rollback. Any future write executor needs authorization, allowlists, human approval, audit, idempotency and outcome checks. Read-only chat must not silently gain execution rights.

Only introduce an isolated command/code runtime if an approved future use case
needs agent-generated diagnostics. Keep investigation credentials separate from
the controlled write executor even when such a runtime exists.

After reviewed incidents, curate compact summaries, resolution notes and `failure_pattern` memories in Postgres with evidence. OpenSearch may project eligible records. Improve thresholds/retrieval from confirmed outcomes first; consider trained prediction only after collecting labeled incident and normal windows, causes, resolutions and false positives.

## Frontend and operational maturity across phases

Add evidence panels, timelines, freshness/partial-source state, incident/risk views and inspection of dependency paths as their backend contracts become real. Preserve current selection, highlighting, CSV and chat interactions. Add authentication/authorized scopes, readiness, request correlation, queue visibility, provider latency/cost measurements, retention, backups and restore drills alongside feature work.

## Design choices to preserve

- No model-generated executable SQL, Cypher, OpenSearch DSL, PromQL or log queries.
- No database-side embedding dependency such as `pgai`.
- No raw telemetry copied into memory as a substitute for native stores.
- No autonomous agents processing every healthy telemetry record.
- No automatic remediation without a deliberate approved write architecture.
- No geospatial or image/audio embedding pipeline in the current text-focused retrieval plan.
- No schema/database-per-tenant strategy by default; future shared-table tenancy needs explicit trusted identity and enforced scope.

Detailed roadmap sources: [future architecture router](../../docs/future-architecture.md), [agent roadmap](../../docs/ai/agent-roadmap.md), [RAG plan](../../docs/future-rag-improvements.md), [observability](../../docs/architecture/observability.md), [Kubernetes](../../docs/architecture/kubernetes-discovery.md), [detection](../../docs/architecture/detection-incidents.md).
