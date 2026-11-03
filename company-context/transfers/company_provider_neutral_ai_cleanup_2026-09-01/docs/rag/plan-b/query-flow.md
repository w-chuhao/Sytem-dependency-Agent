# Query Flow


For a user report such as "system A is down", the Plan B workflow should be:

```text
User message
-> LangGraph workflow
-> resolve "system A" to a stable systemId
-> query Neo4j for upstream dependencies and blast radius
-> query Prometheus for recent metrics in the graph scope
-> query Loki for recent logs in the graph scope
-> query Postgres/pgvector for similar memories and incident/runbook chunks
-> optionally query Postgres full-text search for exact terms
-> fetch a full source or wider source window when chunk context is insufficient
-> rank evidence-backed probable causes
-> return cited hypotheses and source statuses
-> save compact investigation summary or failure_pattern memory when useful
```

Example answer shape:

```text
Likely cause candidates:

1. payment-api timeout increase
   Evidence: 5xx rate increased, timeout logs increased, and the affected
   system depends on payment-api.

2. redis-cache saturation
   Evidence: similar prior failure_pattern memory linked Redis pool exhaustion
   to this symptom pattern.
```

The answer should be framed as evidence ranking, not an unsupported prediction.

For automated monitoring, the flow is similar but starts from a scheduled
worker instead of a user message:

```text
Detection worker tick
-> collect current Loki and Prometheus signals
-> run deterministic abnormality checks
-> if abnormal, retrieve similar memories and RAG chunks
-> score similarity and dependency impact
-> create alert candidate with evidence references
-> optionally ask the configured AI model to summarize the alert for humans
```

RAG remains useful in this path, but only for the historical comparison and
explanation step. Current 5xx rates, latency, restart counts, and log counts
must come from Prometheus and Loki.
