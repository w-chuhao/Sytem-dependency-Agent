# Retrieval Evaluation

## Current Long-Term Memory Retrieval Evaluation

The backend includes a focused retrieval evaluation runner for the shared
long-term memory RAG path. It lives under
`backend/app/services/graph_chat/memory/retrieval_evaluation/` and is called by
the combined memory worker in `backend/app/services/graph_chat/memory/worker.py`.

The benchmark set contains query cases with expected memories, acceptable
near-match memories, and known irrelevant memories. It currently targets common
operational questions around payment, billing, pricing, and customer login
memories so the evaluator can detect whether retrieval returns the right prior
reports instead of only plausible graph context.

Each benchmark records:

- `Recall@3`: how many expected memories appeared in the top 3 results.
- `Precision@3`: how much of the top 3 was expected or explicitly acceptable.
- `MRR`: whether the first expected memory appeared near the top.

The evaluator can also call a Gemini verifier using `AI_VERIFIER_MODEL`. The
verifier reviews the query, expected labels, retrieved memories, and metric
result, then returns structured issues and per-memory judgments. If
`AI_MODEL_API_KEY` is not configured, the verifier step is skipped while metric
calculation still runs.

Run from `backend`:

```text
python -m app.memory_worker --retrieval-eval-only
python -m app.memory_worker --loop --run-retrieval-eval
```

To run it periodically with the normal ingestion worker loop:

```text
MEMORY_RETRIEVAL_EVAL_ENABLED=true
MEMORY_RETRIEVAL_EVAL_INTERVAL_SECONDS=300
python -m app.memory_worker --loop
```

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
