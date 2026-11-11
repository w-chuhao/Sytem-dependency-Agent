# Agent Tool Boundary


The AI workflow should keep the same safety rule as the OpenSearch design:

```text
model selects typed tool and structured parameters
backend validates parameters
backend constructs SQL, vector queries, LogQL, PromQL, or Cypher
backend returns normalized evidence
LangGraph verifies and synthesizes the answer
```

Do not let the model directly generate SQL, Cypher, LogQL, PromQL, or future
search DSL for execution in the normal workflow.

Useful Plan B tools:

```text
searchLongTermMemory(query, systemIds, memoryTypes, limit)
searchRagChunks(query, sourceTypes, systemIds, filters, limit)
fetchRagSource(sourceId, chunkId?, contextWindow?)
getRecentLogs(serviceId, window)
searchLogs(serviceId, queryTerms, window)
getMetricSignals(serviceId, metrics, window)
getDependencyScope(systemId, direction, maxDepth)
saveInvestigationSummary(summary, systemIds, evidenceReferences)
```

`searchRagChunks` should return normalized evidence, not raw SQL rows:

```json
{
  "type": "postgres_rag_chunk",
  "sourceType": "incident_summary",
  "sourceId": "INC-2026-0012",
  "chunkId": "INC-2026-0012#chunk-03",
  "systemIds": ["checkout-api", "payment-api"],
  "summary": "Checkout timeouts correlated with payment-api Redis saturation.",
  "score": 0.86,
  "scoreBreakdown": {
    "fullText": 0.71,
    "vector": 0.91,
    "recency": 0.6
  },
  "sourceUri": "incident://INC-2026-0012",
  "sourceWindow": {
    "startOffset": 1200,
    "endOffset": 1800
  }
}
```

`fetchRagSource` should fetch a whole source or source window by stable
identifier. It should enforce visibility filters and return enough metadata for
citations:

```json
{
  "sourceId": "INC-2026-0012",
  "sourceType": "incident_summary",
  "title": "Checkout timeout incident",
  "systemIds": ["checkout-api", "payment-api"],
  "content": "...",
  "sourceUri": "incident://INC-2026-0012"
}
```

Agent configuration should stay explicit and bounded:

```text
history_window default: 10 turns
history_window minimum: 1
history_window maximum: 50
max tool steps: bounded by workflow settings
temperature: low for investigation and summary tasks
token limit: configured per workflow node
```

The history window should slice prior messages by turn number before the model
sees them. Persisted session events remain in Postgres, but only the bounded
window plus relevant retrieved memory should be placed in the model context.

Keep temporary investigation evidence separate from persistent knowledge:

```text
temporary investigation context
  current Loki log windows, current Prometheus metric windows,
  current Neo4j dependency scope, current user question

persistent knowledge
  runbooks, previous incidents, long-term memories, failure patterns,
  resolution notes, investigation summaries
```

The final answer may combine both, but durable memory writes should store only
compact summaries and references after validation.
