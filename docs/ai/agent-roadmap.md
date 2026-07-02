# Agent Roadmap

## Roadmap Agent Architecture

Use one LangGraph workflow with multiple typed backend tools as the default AI
architecture. Treat Neo4j, logs, metrics, incidents, runbooks, and memory as
data sources behind services and tools, not as autonomous agents per database.

Future investigation workflows may add:

- log tools
- metric tools
- Kubernetes event tools
- incident tools
- runbook retrieval tools
- Postgres/pgvector RAG tools for Plan B operational evidence search
- OpenSearch hybrid search tools
- richer memory retrieval tools
- channel delivery tools for approved alert or suggestion notifications

Keep the same safety model: route intent, plan evidence gathering, call typed
tools, normalize evidence, verify claims, and return frontend-ready references.
Separate LangGraph workflows should be added only when a capability becomes
genuinely distinct, such as full incident investigation or Kubernetes health
analysis.

Channel tools should be used sparingly and behind explicit backend policy.
Telegram should be the first external channel MVP for alerts, suggestions, and
queries. A later Microsoft Teams bot is feasible as a separate adapter, but the
agent workflow should still use the same typed backend tools and audit trail.
The model should not send arbitrary outbound messages directly; backend code
should decide which alert or suggestion is allowed, who can receive it, and what
evidence references are included.
