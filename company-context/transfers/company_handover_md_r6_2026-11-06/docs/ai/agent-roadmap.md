# Agent Roadmap

## Current Baseline

The current graph-chat implementation is a staged multi-model workflow with one
primary tool-using agent, a reasoning model, and a verifier model. It is not yet
the multi-agent system described below. Current data access remains behind
approved LangChain tools and backend services.

## Long-Term Multi-Agent Direction

Evolve toward one LangGraph supervisor workflow with bounded specialist nodes or
subgraphs. Specialists may use different configured models, prompts, context,
tools, and execution budgets, but they must exchange typed results through the
parent workflow rather than hold an unrestricted group conversation.

Treat Neo4j, OpenSearch, Prometheus, the selected log and trace backends,
Kubernetes, Postgres, incidents, runbooks, and memory as data sources behind
services and tools. Do not create one autonomous agent per database.

Keep the continuous data path outside the agent workflow:

```text
logs, metrics, events, traces
  -> telemetry collectors and Kubernetes discovery workers
  -> observability stores
  -> deterministic detection and correlation workers
  -> incident candidate or user investigation request
  -> LangGraph multi-agent investigation
```

Agents should investigate abnormal or user-requested cases. They should not
read every incoming telemetry record or run continuously over healthy systems.

## Target Workflow

```text
incident candidate or user request
  -> input policy and scope checks
  -> incident supervisor
  -> resolve stable system IDs and dependency scope in Neo4j
  -> create a bounded evidence plan
  -> in parallel, after scope resolution:
       - deterministic telemetry collection
       - Kubernetes diagnosis specialist
       - evidence/report analysis specialist
       - prior-incident and long-term-memory retrieval
  -> normalize evidence and explicit source statuses
  -> reasoning specialist produces ranked hypotheses
  -> verifier checks every important claim and citation
       -> request one bounded additional-evidence pass when necessary
  -> produce an incident report and frontend evidence references
  -> optional notification/remediation proposal
  -> backend policy validation
  -> human approval before any controlled action
  -> deterministic executor and outcome verification, if writes are introduced
  -> post-incident memory-curation proposal
  -> review and Postgres persistence
```

The investigation must remain useful when one evidence source is unavailable.
Specialist failures should become typed partial-source results instead of
silently disappearing or failing the whole incident whenever a supported
partial answer is still possible.

## Agent Responsibilities

### Incident supervisor

The supervisor owns orchestration, not domain truth. It should:

- resolve the request or incident candidate into stable `systemId` values
- narrow the dependency and time scope before high-volume queries
- choose required specialists and approved tools
- enforce total tool, model, iteration, time, and cost budgets
- combine typed specialist outputs
- stop or request clarification when safe progress is not possible

The supervisor should not receive direct database credentials or construct
Cypher, SQL, OpenSearch DSL, PromQL, or log queries.

### Kubernetes diagnosis specialist

Use a dedicated specialist only when Kubernetes diagnosis requires its own
multi-step reasoning loop. It may call read-only tools for workload health,
rollout status, pods, readiness and liveness, restarts, scheduling, resource
pressure, storage, networking, and Kubernetes events. Kubernetes discovery and
graph synchronization remain deterministic workers rather than prompt logic.

### Evidence/report analysis specialist

Search and compare runbooks, incident reports, tickets, deployment notes, and
investigation summaries. Use OpenSearch hybrid retrieval when available and the
Postgres/pgvector Plan B otherwise. Return specific source and chunk references,
and label historical evidence separately from current telemetry.

### Reasoning specialist

Receive normalized evidence rather than unbounded raw telemetry. Produce ranked
cause hypotheses with supporting evidence IDs, contradicting evidence, missing
checks, and calibrated confidence. A hypothesis must not become a confirmed
root cause without the required evidence and review state.

### Verifier specialist

Independently check the reasoning result against tool outputs and citations. It
may approve, revise, reject, or request a small additional evidence plan. Keep
review cycles bounded and record the verification outcome in the audit trace.

### Notification and remediation proposal specialist

Produce concise notifications or structured remediation proposals containing
target, rationale, risk, preconditions, verification, and rollback steps. It
must not execute arbitrary actions. Backend policy, authorization, allowlists,
idempotency, audit, and human approval remain mandatory boundaries for any
future write path.

### Memory-curation specialist

Run after an incident is resolved or reviewed, not on every telemetry record.
Propose compact investigation summaries, confirmed resolution notes, or
`failure_pattern` memories with evidence references. Backend validation and
human review decide whether the proposal becomes authoritative Postgres memory.
OpenSearch may later receive a rebuildable search projection of approved memory.

## Tools Versus Agents

Keep an operation as a tool or deterministic node when it primarily retrieves,
filters, aggregates, or writes validated data. Examples include:

- `get_service_graph(...)`
- `get_service_metrics(...)`
- `search_logs(...)`
- `get_kubernetes_events(...)`
- `get_trace_summary(...)`
- `search_operational_evidence(...)`
- `retrieve_relevant_memories(...)`

Promote a capability to a specialist agent only when it needs a separate
reasoning loop, scoped context, multiple tools, independent budget, and typed
conclusion. For example, fetching pod status is a tool; comparing rollout,
resource, scheduling, and event evidence into a Kubernetes diagnosis may be an
agent.

## Shared Contracts

Workers, tools, specialists, and the supervisor should communicate through a
small set of versioned Pydantic contracts, such as:

```text
OperationalSignal
IncidentCandidate
EvidenceReference
EvidencePacket
SourceStatus
KubernetesDiagnosis
CauseHypothesis
InvestigationResult
RemediationProposal
MemoryProposal
```

Every result should carry stable system IDs, tenant or scope, environment, time
window, source status, and traceable evidence references where applicable.
Parent workflows should receive typed specialist outputs, not entire private
agent conversations.

## LangGraph Structure

Use nodes for simple single-step work and subgraphs only after a specialty has
multiple internal steps. A mature package shape may be:

```text
backend/app/services/ai_agent/
  contracts/
  workflows/
    graph_chat/
    incident_investigation/
    kubernetes_diagnosis/
    evidence_analysis/
    memory_curation/
  tools/
    graph/
    kubernetes/
    metrics/
    logs/
    traces/
    search/
    incidents/
    memory/
```

Independent evidence branches may run concurrently only after graph scope and
time bounds are established. Apply global, per-session, per-incident,
per-backend, and per-model concurrency limits. Merge results through explicit
reducers or normalization nodes and preserve partial failures.

## Learning Boundary

Near-term learning means reviewed retrieval memory and detection improvement,
not online model fine-tuning from raw telemetry:

```text
resolved incident
  -> reviewed timeline, cause, resolution, and evidence
  -> memory-curation proposal
  -> validation and human review
  -> authoritative Postgres memory and pgvector embedding
  -> optional rebuildable OpenSearch projection
```

Tune thresholds and risk-score rules using confirmed incidents and false
positives. Consider offline anomaly or prediction models only after the platform
has enough labeled incident windows, confirmed causes, resolutions, and normal
comparison periods.

## Incremental Rollout

1. Add typed observability services and tools while retaining the current agent.
2. Add deterministic, bounded parallel evidence collection.
3. Introduce an incident supervisor workflow around existing reasoning and
   verification roles.
4. Extract Kubernetes diagnosis and evidence analysis into specialist subgraphs
   only when their internal workflows justify it.
5. Add proposal-only notifications and remediation with human approval.
6. Add post-incident memory curation and retrieval evaluation.
7. Consider controlled execution or trained prediction only after safety,
   audit, evaluation, and operational data quality are proven.

Keep the same safety model throughout: route intent, plan evidence gathering,
call typed tools, normalize evidence, verify claims, and return frontend-ready
references. Separate top-level LangGraph workflows should be added only when a
capability becomes genuinely distinct, such as incident investigation versus
interactive graph chat.

Channel tools should be used sparingly and behind explicit backend policy. The
current Telegram adapter can be extended for alerts, suggestions, and queries.
A later Microsoft Teams bot is feasible as a separate adapter, but the agent
workflow should still use the same typed backend tools and audit trail. The
model should not send arbitrary outbound messages directly; backend code should
decide which alert or suggestion is allowed, who can receive it, and what
evidence references are included.
