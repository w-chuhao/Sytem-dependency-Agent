# Memory Pipeline

Tracks asynchronous ingestion work for accepted long-term memory proposals.

Main purpose:

- Decouple proposal acceptance from heavier processing steps such as
  enrichment, chunking, embedding, indexing, and evaluation.
- Preserve the raw validated proposal and pipeline configuration used for a
  memory write.
- Track retries, stage progress, failures, and completion status.
- Link the final indexed memory back to the job that produced it.

Important behavior:

- `status` tracks job lifecycle: `queued`, `processing`, `completed`,
  `completed_with_warnings`, or `failed`.
- `stage` tracks the current pipeline step: `ingestion`, `processing`,
  `enrichment`, `chunking`, `embedding`, `indexing`, or `evaluation`.
- `scope_id` defaults to `default-team`, matching shared long-term memory
  visibility.
- `proposal` is JSONB so the system can audit what the model proposed and what
  the backend accepted for pipeline processing.
- Pipeline failures do not corrupt chat sessions; they remain inspectable jobs
  that can be retried or debugged.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | `UUID` | Stable job ID returned in memory references while processing is pending. |
| `user_id` | `TEXT` | User attribution for who triggered the proposal. |
| `scope_id` | `TEXT` | Team/workspace scope for the memory being processed. Defaults to `default-team`. |
| `source_session_id` | `UUID` | Optional chat session that produced the proposal. |
| `source_event_ids` | `UUID[]` | Optional event IDs that contributed to the proposal. |
| `memory_id` | `UUID` | Final `long_term_memories.id` after indexing, when available. |
| `status` | `TEXT` | Job lifecycle status. |
| `stage` | `TEXT` | Current pipeline stage. |
| `attempts` / `max_attempts` | `INTEGER` | Retry accounting for failed or claimed jobs. |
| `proposal` | `JSONB` | Validated long-term memory proposal. |
| `config` | `JSONB` | Pipeline configuration snapshot, such as chunking and evaluation settings. |
| `error_message` | `TEXT` | Last failure message, if the job failed. |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | Job lifecycle timestamps. |
| `started_at` / `completed_at` | `TIMESTAMPTZ` | Processing start and completion timestamps. |

### `long_term_memory_sources`

Stores the source material captured for one long-term memory pipeline job.

Main purpose:

- Keep the redacted source text used to build memory chunks.
- Preserve the raw proposal payload for audit and later debugging.
- Link source text back to the session and events that produced it when known.
- Provide the parent source record for generated chunks.

Important behavior:

- `source_text` is compacted and redacted by the backend pipeline before
  storage.
- `source_type` currently identifies chat-originated long-term memory proposals.
- A source row belongs to exactly one ingestion job and cascades when the job is
  deleted.
- `scope_id` lets future inspection and maintenance jobs filter by workspace.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | `UUID` | Stable source ID. |
| `job_id` | `UUID` | Parent `long_term_memory_ingestion_jobs.id`. |
| `user_id` | `TEXT` | User attribution copied from the job. |
| `scope_id` | `TEXT` | Team/workspace scope copied from the job. |
| `source_type` | `TEXT` | Source category, currently chat long-term memory proposal text. |
| `source_text` | `TEXT` | Redacted compact source text used by the pipeline. |
| `raw_payload` | `JSONB` | Raw proposal payload retained for audit. |
| `source_session_id` | `UUID` | Optional source chat session. |
| `source_event_ids` | `UUID[]` | Optional source event IDs. |
| `created_at` | `TIMESTAMPTZ` | Timestamp when the source record was inserted. |

### `long_term_memory_chunks`

Stores chunk-level text and embeddings derived from long-term memory sources.

Main purpose:

- Support chunk-level semantic retrieval with `pgvector`.
- Evaluate whether newly indexed memories can retrieve themselves.
- Keep chunk metadata such as token window, memory type, related systems, and
  source type.
- Supply active, unexpired chunks to the rebuildable OpenSearch
  `memory-chunks-v1` projection used by shared knowledge search. Postgres
  remains authoritative; see the [backfill runbook](../app/opensearch-trial.md#backfill-reingestion-and-postgres-repair).

Important behavior:

- Chunks are derived from accepted memory proposals, not raw logs, raw metrics,
  or full chat transcripts.
- `memory_id` links chunks to the authoritative `long_term_memories` row and
  uses cascade delete when the memory is deleted.
- `UNIQUE (memory_id, chunk_index)` prevents duplicate chunk positions for one
  memory.
- `embedding` uses `halfvec(2560)` and has an HNSW cosine index for semantic
  chunk recall.
- `scope_id` makes chunk retrieval align with shared team/workspace memory
  visibility rather than individual `user_id` visibility.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | `UUID` | Stable chunk ID. |
| `job_id` | `UUID` | Ingestion job that produced the chunk. |
| `source_id` | `UUID` | Source row used to produce the chunk. |
| `memory_id` | `UUID` | Authoritative long-term memory row represented by the chunk. |
| `user_id` | `TEXT` | User attribution copied from the job/source. |
| `scope_id` | `TEXT` | Team/workspace scope for retrieval. |
| `chunk_index` | `INTEGER` | Zero-based chunk position for the memory. |
| `chunk_text` | `TEXT` | Text embedded and retrieved at chunk granularity. |
| `token_count` | `INTEGER` | Approximate token count used by the pipeline. |
| `metadata` | `JSONB` | Chunk metadata such as memory type, system IDs, and token window. |
| `embedding_provider` | `TEXT` | Provider used to create the chunk embedding. |
| `embedding_model` | `TEXT` | Embedding model used for the chunk. |
| `embedding` | `halfvec(2560)` | pgvector embedding for semantic chunk search. |
| `embedding_updated_at` | `TIMESTAMPTZ` | Timestamp of the last chunk embedding write. |
| `created_at` | `TIMESTAMPTZ` | Timestamp when the chunk was inserted. |

### `long_term_memory_pipeline_evaluations`

Stores quality and retrieval checks for processed memory pipeline jobs.

Main purpose:

- Record whether pipeline evaluation passed, warned, or failed.
- Store metrics such as chunk count, embedded chunk count, self-retrieval hit,
  best similarity, and RAG verifier output.
- Store warnings such as missing evidence, low retrieval similarity, or verifier
  uncertainty.
- Make memory indexing quality auditable without re-running the pipeline.

Important behavior:

- Evaluation rows belong to an ingestion job and cascade when the job is
  deleted.
- `memory_id` links the evaluation to the resulting long-term memory when
  indexing succeeded.
- A warning status does not necessarily mean the memory is unusable; it means
  the pipeline found quality concerns worth surfacing.

Columns:

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | `UUID` | Stable evaluation ID. |
| `job_id` | `UUID` | Parent ingestion job. |
| `memory_id` | `UUID` | Evaluated long-term memory row, when available. |
| `status` | `TEXT` | Evaluation result: `passed`, `warning`, or `failed`. |
| `metrics` | `JSONB` | Structured evaluation metrics. |
| `warnings` | `JSONB` | Structured warnings collected during processing and evaluation. |
| `created_at` | `TIMESTAMPTZ` | Timestamp when evaluation was recorded. |
