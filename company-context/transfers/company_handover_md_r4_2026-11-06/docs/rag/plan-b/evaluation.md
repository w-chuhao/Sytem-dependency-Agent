# Evaluation


Plan B still needs RAG evaluation. The search backend changed, but the quality
questions are the same:

- coverage: does the expected answer appear fully in a retrieved chunk?
- precision/noise: is the chunk focused enough to cite?
- retrieval hit rate: does the expected source appear in top results?
- citation usefulness: can the user inspect the original source?
- source-status quality: are Loki, Prometheus, Neo4j, and Postgres failures
  visible in the final answer?
- root-cause ranking quality: when a confirmed cause is known, does it appear
  in the top ranked hypotheses?

Evaluation should compare:

- chunk size
- chunk overlap
- embedding model
- full-text-only retrieval
- vector-only retrieval
- hybrid full-text plus vector retrieval
- metadata filtering
- full-source fallback

Useful evaluation job shape:

```text
POST /evaluation/rag
-> create evaluation job
-> load questions, expected answer spans, expected source IDs, and system IDs
-> run multiple chunking and retrieval strategies
-> calculate coverage, precision/noise, hit rate, and citation usefulness
-> store results in Postgres
```

Possible evaluation tables:

```text
rag_evaluation_jobs
  id
  dataset_name
  status
  strategies JSONB
  started_at
  finished_at
  error_summary

rag_evaluation_cases
  id
  job_id
  question
  expected_answer
  expected_answer_spans
  expected_source_ids
  expected_system_ids

rag_evaluation_results
  id
  job_id
  case_id
  strategy_name
  retrieved_source_ids
  retrieved_chunk_ids
  coverage
  precision_noise
  retrieval_hit
  citation_usefulness
  root_cause_rank
```

Evaluation strategies should vary chunk size, overlap, embedding model,
full-text-only retrieval, vector-only retrieval, hybrid retrieval, metadata
filters, reranking, and full-source fallback. The default retrieval strategy
should be chosen from these results rather than from generic RAG advice.

Synthetic QA pairs can be generated from documents to bootstrap evaluation, but
important incident and runbook tests should eventually be reviewed by a human so
the expected answer spans and source IDs are trustworthy.
