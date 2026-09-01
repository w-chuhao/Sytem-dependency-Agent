# Continuous Monitoring

## Continuous Monitoring And Risk Detection

The fallback architecture can support continuous risk detection without
OpenSearch by combining direct Loki/Prometheus polling with Postgres-backed
memory retrieval. This should run as normal backend code, not as an AI model
continuously reading logs.

Recommended loop:

```text
Detection worker wakes up every 1m or 5m
-> choose important systems to monitor
-> query Prometheus for bounded metric windows
-> query Loki for bounded log counts and patterns
-> normalize current evidence into structured signals
-> run cheap deterministic abnormality checks
-> if abnormal, recall similar long-term memories and RAG chunks
-> compare current signals with recalled prior patterns
-> use Neo4j to identify dependency neighbors and possible blast radius
-> score risk and create an alert candidate when thresholds are crossed
```

The worker should avoid calling RAG, embeddings, or an AI model for every healthy
system on every tick. Use cheap deterministic checks first, then retrieve
memory only when current evidence is suspicious.

Useful first-pass Prometheus signals:

```text
http_5xx_rate
latency_p95_ms
latency_p99_ms
request_rate
restart_count_delta
ready_replicas_ratio
cpu_usage_ratio
memory_usage_ratio
queue_depth or saturation metrics where available
```

Useful first-pass Loki signals:

```text
error_log_count
warn_log_count
timeout_log_count
connection_refused_count
exception_count
top_repeated_error_patterns
first_seen and last_seen timestamps for each pattern
small representative samples for each pattern
```

Cheap abnormality checks can start with simple thresholds and baseline
multipliers:

```text
5xx rate > configured threshold
p95 latency > configured threshold
restart count increased in the window
ERROR or timeout log count > configured threshold
current 5xx rate > 3x previous one-hour average
current timeout logs > 5x previous one-hour average
combined weighted risk score >= configured threshold
```

Example normalized signal packet:

```json
{
  "systemId": "payment-api",
  "window": "last_5m",
  "abnormal": true,
  "score": 70,
  "metricSignals": {
    "http5xxRate": {
      "value": 0.084,
      "threshold": 0.02,
      "status": "high"
    },
    "latencyP95Ms": {
      "value": 2400,
      "threshold": 1000,
      "status": "high"
    }
  },
  "logSignals": {
    "timeoutLogCount": {
      "value": 184,
      "threshold": 20,
      "status": "high"
    },
    "topPatterns": ["payment-api request timeout"]
  }
}
```

When this packet is abnormal, the retrieval query can be built from structured
terms rather than raw logs:

```text
systemIds: ["payment-api"]
memoryTypes: ["failure_pattern", "investigation_summary", "resolution_note"]
query: "payment-api high 5xx latency timeout logs request timeout"
```

The recalled memory should be used as historical context, not proof. Current
Loki and Prometheus evidence remains the source of truth for the present
window.
