# Hybrid Retrieval

## Hybrid Retrieval In Postgres

Plan B can still support hybrid retrieval:

```text
metadata filters
+ full-text search rank
+ vector similarity
+ optional recency/source weighting
+ optional reranking
```

Useful filters:

- `user_id`
- `system_ids`
- `source_type`
- `memory_type`
- `status`
- `environment`
- `severity`
- `created_at` or incident time range

Retrieval should return citeable records:

```json
{
  "type": "postgres_rag_chunk",
  "sourceType": "runbook",
  "sourceId": "RB-001",
  "chunkId": "RB-001#chunk-03",
  "systemIds": ["payment-api"],
  "summary": "Restart payment-api only after Redis pool saturation is cleared.",
  "score": 0.82
}
```

The implementation keeps a single service boundary so the agent does not care
whether retrieval uses the current OpenSearch path or Postgres fallback:

```text
LangGraph tool: searchOperationalEvidence(...)
  -> RetrievalService
      -> OpenSearch evidence candidates normally
      -> Postgres hybrid search for fallback and comparison
```
