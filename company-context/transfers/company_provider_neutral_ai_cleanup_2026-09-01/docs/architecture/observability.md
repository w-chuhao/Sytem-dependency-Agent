# Observability Layer


Use existing observability tools instead of building collectors from scratch.

Likely integrations:

- logs through Fluent Bit, Promtail, Vector, or OpenTelemetry Collector into
  Loki or OpenSearch
- metrics through Prometheus or VictoriaMetrics
- traces through OpenTelemetry Collector into Tempo or Jaeger
- Kubernetes events through the Kubernetes API

The app backend should query these systems and normalize results around stable
system or service IDs.

Observability retrieval should keep two paths separate:

- live evidence lookup, where the backend queries Loki, Prometheus, Kubernetes,
  and future trace stores for current state and recent windows
- historical knowledge retrieval, where the backend queries long-term memory,
  Postgres/pgvector RAG, or OpenSearch evidence for prior investigations,
  runbooks, failure patterns, and resolution notes

RAG is useful for text-heavy knowledge and compact summaries. It should not be
used as the primary way to retrieve current metrics or raw logs. Current metric
values, trends, and log counts should come from Prometheus and the selected log
backend through typed backend services.

Prometheus should be the primary metrics source. It should answer time-series
questions such as error rate, request volume, latency, saturation, pod restarts,
CPU usage, memory pressure, and service availability. The backend should expose
typed metric tools such as:

- `get_service_metrics(service_id, metric, window)`
- `get_error_rate(service_id, window)`
- `get_latency(service_id, window)`
- `get_restart_count(service_id, window)`

Logs should have one primary raw log source. Loki and OpenSearch are both
acceptable choices; use Loki when the stack wants a purpose-built log store, or
OpenSearch when log search, document search, and dashboards are intentionally
consolidated there. Avoid duplicating all raw logs into both systems without a
specific retention, cost, or query reason.

The raw log source should answer recent and historical log questions using
service, namespace, pod, container, and time-window labels. The backend should
expose typed log tools such as:

- `get_recent_logs(service_id, minutes)`
- `search_logs(service_id, query, window)`
- `get_error_logs(service_id, window)`

Do not copy raw logs into Postgres memory. Long-term memory should store compact
investigation summaries and evidence references such as the log query, time
window, service ID, backend source, and short result summary. The selected raw
log backend remains the log source of truth.

OpenSearch can complement a separate log store when the product needs
cross-source operational search across runbooks, incidents, tickets, alert
summaries, investigation documents, and selected log-derived summaries. If
OpenSearch is chosen as the raw log store, keep metrics in Prometheus and keep
app memory/session truth in Postgres; do not turn OpenSearch into the owner for
all platform data. Treat OpenSearch as a search database with stable references
back to source systems and original records.

When OpenSearch is not available, the fallback should store only compact Loki
findings and Prometheus findings in Postgres for RAG. Raw log lines remain in
Loki, raw metric samples remain in Prometheus, and Postgres stores summaries,
source queries, time windows, system IDs, and evidence references for later
full-text and `pgvector` retrieval.

For incident investigation, the backend should reduce observability data before
asking the configured AI model to summarize it. A bounded evidence packet may
include counts, top repeated error patterns, first/last occurrence timestamps,
small representative log samples, metric trend summaries, dependency context,
and source references. The model should use that packet to rank probable causes
and suggest checks; it should not receive unbounded raw log windows when a
deterministic aggregation can summarize the evidence first.
