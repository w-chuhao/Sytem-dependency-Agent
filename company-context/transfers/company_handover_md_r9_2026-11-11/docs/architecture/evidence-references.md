# Evidence Reference Model


Observability data and memory should connect through references, not direct
database coupling.

Example evidence references:

```json
{
  "type": "loki",
  "serviceId": "payment-api",
  "query": "{service_id=\"payment-api\"} |= \"timeout\"",
  "window": "2026-06-17T10:00:00Z/2026-06-17T10:30:00Z"
}
```

```json
{
  "type": "prometheus",
  "serviceId": "payment-api",
  "query": "rate(http_requests_total{service_id=\"payment-api\",status=~\"5..\"}[5m])",
  "window": "2026-06-17T10:00:00Z/2026-06-17T10:30:00Z"
}
```

The agent should query the selected log backend, Prometheus, Neo4j, and
long-term memory through typed backend tools, combine the evidence, and persist
only compact summaries and references into Postgres memory.

OpenSearch evidence references should use the same style:

```json
{
  "type": "opensearch",
  "index": "incident_chunks",
  "sourceId": "INC-2026-0412",
  "chunkId": "INC-2026-0412#chunk-07",
  "systemIds": ["payment-api"],
  "query": "payment timeout checkout 504",
  "filters": {
    "severity": "high",
    "timeRange": "2026-04-01T00:00:00Z/2026-04-30T23:59:59Z"
  }
}
```
