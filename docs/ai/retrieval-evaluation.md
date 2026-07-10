# Retrieval Evaluation

## Current Long-Term Memory Retrieval Evaluation

The backend includes a focused retrieval evaluation runner for the shared
long-term memory RAG path. It lives under
`backend/app/services/memory/long_term/offline_evaluation/` and is called by
the combined memory worker in `backend/app/services/memory/ingestion/worker.py`.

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

## Current Online Recall Gate

Online recall evaluation lives under
`backend/app/services/memory/long_term/online_evaluation/`. It reuses the
offline retrieval evaluation vocabulary where it applies, but it is a quality
gate rather than a benchmark run. Live graph-chat prompts usually do not have a
known ground-truth expected memory set, so live recall does not compute
`Recall@3`, `Precision@3`, or `MRR`. Those metrics remain owned by the offline
retrieval benchmark.

The online verifier judges each recalled memory before it enters the
agent answer:

- `expected`: direct, high-confidence relevance. The memory matches the current
  query's system, symptom, cause, resolution, or dependency path and is safe to
  use.
- `acceptable`: useful secondary relevance. The memory is not the exact target
  but provides adjacent context, such as the same system with a similar symptom
  or the same incident class, and may be used cautiously.
- `irrelevant`: noisy context. The memory is about a different system,
  unrelated symptom, unrelated cause, unrelated resolution, stale context, or
  cosmetic/non-operational detail and must be blocked.
- `unknown`: insufficient confidence. The verifier cannot confidently classify
  the memory and the memory must be blocked when verification runs
  successfully.

The recall gate accepts only `expected` and `acceptable` memories.
`irrelevant`, `unknown`, and omitted verifier judgments should be blocked when
verification succeeds. If the verifier cannot run because configuration, API,
or model access fails, recall remains fail-open by default with
`retrievalEvaluation.status` set to `skipped` or `unverified`. Strict mode via
`LONG_TERM_MEMORY_RECALL_VERIFIER_FAIL_CLOSED=true` fails closed.

Each returned memory includes traceable `retrievalEvaluation` metadata when the
online gate runs:

- `status`
- `model`
- `relevance`
- `reason`
- `issues`
- optional `criteria`, such as `system_match`, `symptom_match`, `cause_match`,
  `resolution_match`, `dependency_path_match`, `memory_type_fit`, and
  `noise_risk`

## Low-Cost Retrieval Controls

The online recall gate first improves retrieval precision with structured
metadata and deterministic filtering, then use the verifier to block remaining
noise. This follows the same practical lesson as operational RAG systems where
exact fields outperform pure vector or BM25 search for queries that contain
clear entities and requirements.

Memory ingestion and review already preserve compact searchable fields on each
approved long-term memory:

- `system_ids` and canonical system names
- `memory_type`
- symptom labels
- suspected or confirmed cause labels
- resolution labels
- dependency path system IDs
- incident class or operational domain
- freshness timestamps and lifecycle status

This keeps extraction at ingestion/review time rather than every chat request.
Existing structured memory fields are preferred first. Future enrichment can
use a small model only to fill missing labels when the memory text is free-form
and the value is useful for filtering.

At recall time, the online gate builds a small deterministic retrieval intent
from the live prompt, requested memory type, and already-resolved system IDs.
The intent is cached for repeated prompts in the same gate instance. The current
implementation does not add an extra live LLM query-intent parsing step.

The recall order should be:

```text
resolve systems and graph context
-> build structured retrieval intent
-> filter by scope, active status, system IDs, memory type, and freshness
-> rank by semantic similarity and lexical overlap
-> verify top candidates as expected, acceptable, irrelevant, or unknown
-> return only accepted memory references with retrievalEvaluation metadata
```

This avoids the expensive pattern of sending broad candidate sets to a model.
The verifier should see only the small top candidate set after filters and
ranking. Defaults should favor lower cost:

- keep `top_k` small for online verification
- skip verifier calls when there are no plausible filtered candidates
- cache prompt-intent parsing when the same gate sees a repeated query
- reuse already-resolved system IDs from session state
- keep offline benchmark jobs periodic or manual rather than per chat request

Do not remove embeddings entirely for this system. Unlike a pure exact-match
directory search, operational memory still benefits from semantic similarity
for varied symptom wording and incident descriptions. The preferred approach is
hybrid: exact filters narrow the candidate set, then embeddings and lexical
overlap rank within that narrowed set.

## Verification Coverage

- `expected` and `acceptable` memories are returned.
- `irrelevant`, `unknown`, and omitted memories are blocked.
- Verifier-unavailable behavior remains fail-open by default and fail-closed
  when `LONG_TERM_MEMORY_RECALL_VERIFIER_FAIL_CLOSED=true`.
- Structured retrieval intent narrows by system, memory type, symptom, cause,
  resolution, dependency path, and freshness when those fields are present.
- Offline retrieval evaluation still computes `Recall@3`, `Precision@3`, and
  `MRR` unchanged.
- Graph chat exposes only verified accepted memories in `memoryReferences`.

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
