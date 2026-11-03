# AI-Assisted Human Review

## AI Summarization And Human Review

The configured AI model should receive compact evidence packets produced by backend services,
not all raw logs from a 30-minute incident window. The backend should first
aggregate Loki and Prometheus data into counts, trends, top patterns,
representative samples, source windows, and evidence references.

Example evidence packet:

```json
{
  "systemId": "checkout-api",
  "window": "2026-07-02T10:00:00Z/2026-07-02T10:30:00Z",
  "logSignals": [
    {
      "pattern": "payment-api request timeout",
      "count": 184,
      "firstSeen": "2026-07-02T10:04:00Z",
      "lastSeen": "2026-07-02T10:29:00Z",
      "sampleLines": ["sample redacted log line"]
    }
  ],
  "metricSignals": {
    "http5xxRate": "spiked from 0.2% to 8.4%",
    "latencyP95": "rose from 180ms to 2400ms",
    "restartCount": 0
  },
  "dependencyContext": {
    "upstreamSystems": ["payment-api"],
    "affectedSystems": ["checkout-api"]
  },
  "evidenceReferences": [
    {
      "type": "loki",
      "serviceId": "checkout-api",
      "window": "2026-07-02T10:00:00Z/2026-07-02T10:30:00Z"
    },
    {
      "type": "prometheus",
      "serviceId": "payment-api",
      "window": "2026-07-02T10:00:00Z/2026-07-02T10:30:00Z"
    }
  ]
}
```

The configured AI model can use this packet to produce probable-cause hypotheses, suggested
checks, and a memory candidate. Human confirmation should be required before a
suspected cause becomes a confirmed root cause or a resolution note. Without
confirmation, store the result as a suspected `failure_pattern` or
`investigation_summary` with confidence and evidence references.

Possible memory candidate:

```json
{
  "memoryType": "failure_pattern",
  "title": "Checkout timeout during payment-api degradation",
  "summary": "Checkout-api timeouts correlated with payment-api latency and 5xx spikes.",
  "systemIds": ["checkout-api", "payment-api"],
  "details": {
    "observedSignals": {
      "http5xxRate": "high",
      "latencyP95": "elevated",
      "timeoutLogs": "increased"
    },
    "status": "suspected"
  },
  "evidenceReferences": [
    {
      "type": "loki",
      "serviceId": "checkout-api",
      "window": "2026-07-02T10:00:00Z/2026-07-02T10:30:00Z"
    },
    {
      "type": "prometheus",
      "serviceId": "payment-api",
      "window": "2026-07-02T10:00:00Z/2026-07-02T10:30:00Z"
    }
  ],
  "confidence": 0.82
}
```
