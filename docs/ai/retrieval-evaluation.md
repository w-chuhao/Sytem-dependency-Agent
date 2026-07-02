# Retrieval Evaluation

## Retrieval And Evaluation Roadmap

RAG-backed retrieval should be introduced through ingestion and evaluation, not
only through a search API. A useful future ingestion lifecycle is:

```text
Bronze/raw source
-> Silver extracted text and metadata
-> Gold enriched chunks, embeddings, summaries, and evidence references
-> Postgres/pgvector retrieval tables or OpenSearch indexes
```

For this project, source types may include runbooks, incident reports, tickets,
alert summaries, log summaries, Prometheus metric summaries, deployment notes,
and prior investigation summaries. Each record should carry stable `systemId`
values where possible so retrieval results can be connected back to Neo4j graph
paths and frontend graph highlights.

Chunking strategy should be measured. Short chunks tend to improve precision by
reducing unrelated text around an answer, while long chunks tend to improve
coverage by keeping answer spans together. Future evaluation jobs should compare
chunking strategies with at least:

- coverage: whether a known answer appears fully inside at least one retrieved
  or indexed chunk
- precision/noise: how much non-answer text surrounds the answer in the chunk

Evaluation results should guide default chunk size, overlap, source-specific
pipelines, and whether a retrieval answer should fetch the full source document
or a wider source window after finding a relevant chunk.
