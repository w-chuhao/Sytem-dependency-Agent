# Detection And Incidents


Detection should start with deterministic rules:

- pod down
- deployment unavailable
- service has no ready endpoints
- restart count increasing
- error rate above threshold
- latency spike
- memory pressure or OOM kills
- image pull failures
- failed mounts

Later, anomaly or prediction models can look for unusual log volume, rising
error trends, abnormal latency, memory leak patterns, repeated restarts, or
traffic drops.

The first continuous monitoring design should be a backend detection worker,
not a model loop. The worker may run every one to five minutes, choose important
systems to monitor, query Prometheus and Loki through backend-owned clients,
normalize results into structured signals, run cheap abnormality checks, and
only then retrieve similar long-term memories or RAG records when current
signals are suspicious.

Useful cheap abnormality checks include:

- current error rate above a configured threshold
- p95 or p99 latency above a configured threshold
- pod restart count increased during the window
- ready replicas below desired replicas
- ERROR, timeout, connection-refused, or exception log counts above threshold
- current metric or log count greater than a recent baseline multiplier, such
  as 3x the previous one-hour average
- several weak signals crossing a combined risk score threshold

The monitoring worker should compare current signals to prior memories only
after these cheap checks. This keeps RAG, embeddings, and model calls out of the
healthy-system hot path.

Incident records should link affected services, relevant logs, metrics,
Kubernetes events, dependency paths, memory references, and timeline entries.

Prediction should start as risk scoring, not as a trained model. The first
version should combine deterministic rules, trend detection, anomaly signals,
dependency graph context, and similar past incident memories. A trained
prediction model should be introduced only after the platform has enough labeled
incident history, including start/end times, affected systems, root causes,
pre-failure signals, normal baseline windows, resolutions, and false positives.

Recommended future detection flow:

```text
Selected log backend, Prometheus, Kubernetes API
  -> Detection worker
      -> Query bounded recent windows, such as 5m or 30m
      -> Extract structured risk signals from metrics and log aggregates
      -> Compare against thresholds, baselines, and simple score rules
      -> If abnormal, look up similar failure patterns in pgvector memory and
         OpenSearch, or in Postgres hybrid RAG when OpenSearch is unavailable
      -> Use Neo4j to identify dependency neighbors and blast radius
      -> Score at-risk systems
      -> Store incident candidates, source statuses, and supporting evidence
```

The system should avoid absolute claims such as "this service will go down."
It should report risk with supporting evidence, for example:

```text
checkout is at elevated risk because payment-api timeout logs are increasing,
payment-api 5xx rate is rising, and checkout depends on payment-api.
```

Useful future records may include:

- `risk_signals` for structured observations such as rising timeout logs,
  latency spikes, restart loops, memory pressure, failed mounts, or dependency
  errors.
- `incident_candidates` for active at-risk systems, risk score, supporting
  signals, similar memories, and status.
- `failure_patterns` as long-term memory records that describe what was
  observed before a confirmed incident.

Near-term root-cause learnings should be stored as `failure_pattern` records in
the existing long-term memory model. A future dedicated `root_cause_cases`
table may be useful if the product needs structured suspected/confirmed case
status, prediction evaluation, recurring-cause analytics, or dashboards over
root-cause outcomes.

Raw log records and raw Prometheus samples should remain in their native stores.
If OpenSearch is the chosen log backend, raw logs remain in OpenSearch rather
than being copied into Postgres memory. The platform should store compact
summaries and references in Postgres memory, such as:

- the service or system ID
- the signal type
- the time window
- the log or Prometheus query
- a short result summary
- related dependency path
- confirmed root cause and resolution when known
- confidence and source incident/session IDs

The AI model's role in this monitoring path should be summarization, ranking, and
explanation after the backend has gathered and normalized evidence. It can help
turn an evidence packet into probable-cause hypotheses, suggested next checks,
or a proposed long-term memory. Human confirmation should be required before a
suspected cause becomes a confirmed root cause or a resolution note.
