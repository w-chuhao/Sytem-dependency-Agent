# Store Responsibilities


### Neo4j

Neo4j remains the source of truth for dependency relationships. It should answer
questions such as:

- what systems does this service depend on?
- what systems are affected if this system is down?
- what upstream systems could be root causes?
- what dependency path connects two systems?

The RAG layer should use Neo4j to narrow scope before querying logs, metrics,
memory, runbooks, or incident summaries.

### Postgres

Postgres remains the authoritative application database. It should own:

- chat sessions
- session events
- session state
- user preferences
- durable long-term memories
- investigation summaries
- failure-pattern memories
- runbook and incident-summary source metadata
- ingestion jobs
- audit records

Postgres should store compact, app-owned records and searchable document chunks.
It should not store high-volume raw logs or raw Prometheus samples.

### Postgres + pgvector

`pgvector` becomes the main semantic retrieval layer. It can support:

- similar prior investigations
- similar failure patterns
- long-term memory recall
- runbook chunk retrieval
- incident-summary retrieval
- resolution-note retrieval

Embedding generation should stay in backend code using the configured embedding
model. Do not add database-side embedding extensions such as `pgai`.

### Postgres Full-Text Search

Postgres full-text search should complement vector retrieval. It is useful for
exact terms that embeddings can miss:

- system IDs
- incident IDs
- error codes
- exception names
- Kubernetes object names
- config keys
- command names
- product-specific terms

The retrieval service can combine full-text rank and vector similarity into one
hybrid score.

Vector-only retrieval embeds the user query and compares it with chunk
embeddings. It is useful for fuzzy semantic questions such as "similar timeout
incidents" or "runbooks about cache saturation," but it is weaker for exact
identifiers such as `PAYMENT_API_ERR_1042`, `checkout-api`, incident IDs,
version strings, protocol names, and configuration keys.

Hybrid retrieval combines:

```text
metadata filters
+ full-text or keyword rank
+ vector similarity
+ optional recency/source weighting
+ optional reranking
```

For this dependency platform, hybrid retrieval should be the default for
operational evidence because incident questions usually mix exact identifiers
with fuzzy language. For example, "Has checkout-api had Redis timeout incidents
in prod this month?" needs an exact system filter, environment and time filters,
keyword matches for terms such as `Redis` or `timeout`, and semantic retrieval
for differently worded incident summaries.

### Loki

Loki should be the raw log backend in Plan B. Logs can be collected through
Promtail, Fluent Bit, Vector, or OpenTelemetry Collector depending on the
company stack.

The backend should expose typed tools such as:

```text
get_recent_logs(service_id, window)
search_logs(service_id, query_terms, window)
get_error_logs(service_id, window)
```

The model should not generate raw LogQL for execution. LangGraph should select
typed tools and parameters; backend services should construct the actual Loki
queries.

### Prometheus

Prometheus should be the metrics backend. It should answer:

- error rate
- request rate
- latency
- CPU and memory pressure
- restart count
- pod readiness and availability
- saturation and queue depth where available

The backend should expose typed tools such as:

```text
get_error_rate(service_id, window)
get_latency(service_id, window)
get_restart_count(service_id, window)
get_resource_pressure(service_id, window)
```

The model should not generate raw PromQL for execution. Backend services should
own query construction and limits.
