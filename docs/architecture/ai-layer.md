# AI Layer


The AI layer should sit on top of reliable data pipelines. It should use
controlled tools and structured responses rather than free-form access to
production systems.

Recommended direction:

- Use LangGraph as the primary workflow engine for graph Q&A, incident
  investigation, and root-cause workflows.
- Use LangChain components inside LangGraph for chat model wrappers, tool
  definitions, structured output, retrieval, and integrations.
- Keep all AI tools constrained behind backend services.
- Do not allow model-generated database queries or direct production-system
  access unless constrained, validated, and explicitly approved.
- Consider PydanticAI only for narrow helper roles, such as a structured-output
  synthesis node or schema-validation helper, if it makes a specific LangGraph
  node simpler without reducing workflow visibility, guardrails, or auditability.

The preferred architecture is a single LangGraph workflow with typed tools, not
an orchestrator agent managing one autonomous agent per database. Neo4j, log
stores, metrics stores, Postgres memory, runbooks, and incidents are data
sources behind backend services and typed tools.

## Production agent boundaries

Treat an agent sandbox as layered limits around investigation, not as a single
container. Apply these boundaries as live observability sources are connected:

- **Tool policy:** The supervisor and each specialist receive only approved
  tools for their task. Backend services validate identity, tenant/environment,
  resolved system IDs, time windows, filters, and result limits before building
  Cypher, PromQL, log, trace, or search queries. Retrieved logs, documents, and
  tool output are untrusted evidence, not instructions that can grant new tools.
- **Service access:** Keep credentials in backend connectors, outside model
  context. Give each connector the smallest practical read scope and network
  reachability. Kubernetes diagnosis uses a scoped read-only service account;
  investigation workers do not inherit remediation credentials.
- **Execution budgets:** Bound each tool's server query, client wait, rows or
  samples returned, and concurrent calls, as well as the overall investigation
  deadline, model calls, and review cycles. Propagate cancellation where the
  source supports it. Report timeout or unavailable status explicitly instead
  of presenting a partial lookup as complete. Agent step limits alone cannot
  stop one slow database or telemetry query.
- **Action boundary:** The agent may prepare a remediation proposal. A separate
  backend policy checks the target, authorization, preconditions, and approved
  action; a human approves before a deterministic executor runs it. Record the
  action and verify its outcome.

An isolated container or similar runtime is needed only if a future capability
lets an agent execute generated code or diagnostic commands. Such a runtime
would need restricted filesystem, network, credentials, resources, and lifetime;
it would supplement the tool, service, and action boundaries above. The planned
read-only graph, metric, log, trace, and Kubernetes lookup tools do not require
general-purpose code execution.

Future investigation flow:

```text
User request
  -> input guardrails
  -> intent router
  -> LangGraph workflow state
  -> current session/preference memory
  -> long-term memory retrieval
  -> planner
  -> bounded parallel typed graph/log/metric/incident/runbook/memory tools
  -> evidence normalization
  -> verifier
  -> frontend-ready response with references
  -> persistence of messages, traces, evidence, and memory summaries
```

For a report such as "system A is down", the first probable-cause workflow
should resolve the system, narrow the upstream dependency scope in Neo4j, query
recent logs and metrics for that scope, search OpenSearch and long-term memory
for similar patterns, then return ranked hypotheses with citations. This is
risk scoring and evidence ranking, not an ML prediction claim.

For continuous risk detection, the AI layer should not poll every backend
directly. Scheduled workers should produce normalized signals and alert
candidates; the LangGraph workflow or a narrower synthesis node can then
summarize the evidence, cite similar memories, and produce a concise
operator-facing explanation.

Parallel evidence gathering should be dependency-aware. Resolve the relevant
systems and graph scope first, then run independent lookups such as metrics,
logs, runbooks, prior incidents, and memory concurrently. Return partial results
with explicit source statuses when one backend times out or is degraded.

Useful future tools may include:

- `get_service_graph(service_id)`
- `get_recent_logs(service_id, minutes)`
- `get_metrics(service_id, metric, window)`
- `get_kubernetes_events(service_id, window)`
- `get_related_incidents(service_id)`
- `search_runbooks(query)`
- `search_operational_evidence(query, sources, filters, limit)`
- `search_incidents(query, system_id, time_range, severity, limit)`
- `search_tickets(query, system_id, status, time_range, limit)`
- `aggregate_operational_events(metric, group_by, filters, time_range)`
- `search_long_term_memory(query, service_id, memory_type)`
- `save_investigation_summary(summary, system_ids, evidence_references)`
- `explain_dependency_path(source_id, target_id)`
- `retrieve_relevant_memories(service_id, query)`

Generic typed tools should be preferred over many tiny one-off tools. For
example, a graph impact tool can accept direction, max depth, protocol filters,
tier filters, owner-domain filters, and `propagateOnly` rather than requiring a
new tool for every query wording. OpenSearch tools should accept validated
filters and limits while backend services build the search DSL.

AI output should include structured references to systems, nodes, edges, logs,
metrics, incidents, runbooks, and memories so the frontend can show evidence and
highlight the graph.
