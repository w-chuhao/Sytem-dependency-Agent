# Ingestion

## Ingestion Without OpenSearch

Use the same Bronze/Silver/Gold lifecycle, but write Gold chunks into Postgres
instead of OpenSearch.

```text
Bronze/raw
  original runbook, incident report, ticket export, investigation note,
  Loki query reference, or Prometheus query reference

Silver/extracted
  text, metadata, source IDs, timestamps, candidate system IDs,
  metric/log signal type, source query, and source time window

Gold/enriched
  chunks, embeddings, full-text vector, summaries, evidence references
  stored in Postgres
```

Recommended ingestion flow:

```text
validate source
-> create ingestion job
-> extract text and metadata
-> resolve or propose systemIds
-> split into chunks
-> generate embeddings in backend
-> write chunks and full-text search vectors to Postgres
-> mark job succeeded, failed, or partially_failed
```

Potential API and worker shape:

```http
POST /api/rag/sources
POST /api/rag/sources/{source_id}/ingest
GET  /api/rag/ingestion-jobs/{job_id}
POST /api/evaluation/rag
GET  /api/evaluation/rag/{job_id}
```

For uploaded files, the backend may return either a normal upload endpoint or a
presigned object-store URL. For Loki and Prometheus evidence, the source can be
a typed query reference instead of an uploaded file. In both cases, the API
should create an ingestion job first and let a worker process the source
asynchronously.

Useful ingestion job stages:

```text
created
validated
raw_source_recorded
extraction_started
extraction_completed
system_resolution_completed
chunking_completed
embedding_completed
indexing_completed
succeeded
partially_failed
failed
cancelled
```

The worker should record counts for raw records, extracted records, chunks,
embedded chunks, indexed chunks, skipped chunks, and failed chunks. Each failed
item should keep enough error detail to retry the item without reprocessing the
whole source.

Useful worker task decomposition:

```text
FetchSourceTask
ExtractTextTask
ExtractOperationalSignalsTask
ResolveSystemIdsTask
ChunkSourceTask
SummarizeOrCaptionTask
EmbedChunksTask
WriteRagRecordsTask
UpdateIngestionJobTask
```

For runbooks or PDFs with diagrams, `SummarizeOrCaptionTask` can crop figures,
collect surrounding text, and ask the model for a structured caption. This is a
later enhancement; observability evidence should start with text and signal
summaries.

For Loki and Prometheus, the Gold record should be compressed operational
knowledge, not the raw firehose:

```text
Loki raw logs
Prometheus raw metrics
-> typed backend query
-> compact finding or signal summary
-> evidence references with query, serviceId, and time window
-> Postgres summary/chunk/memory row
-> backend-generated embedding in pgvector
```

Start with text-first sources:

- runbooks
- incident reports
- deployment notes
- investigation summaries
- manually entered incident updates from chat
- compact Loki findings with log-query references
- compact Prometheus findings with metric-query references

Do not start by ingesting raw logs into Postgres. Logs should stay in Loki, and
the app should store only compact log summaries and evidence references.
Raw Prometheus samples should likewise stay in Prometheus.


## Chunking And Tokenization Without OpenSearch

OpenSearch handled tokenization, chunking, and embedding through index and
search pipelines in the sharing deck. In Plan B, backend services should own
that work before writing to Postgres.

Recommended starting points:

```text
incident, log, and metric summaries: 200-500 tokens
runbook sections: 300-800 tokens
long narrative reports: 1000-3000 token fallback chunks
overlap: 10-20%, tuned through evaluation
```

Short chunks usually improve precision and citation quality because less
unrelated text surrounds the answer. Long chunks usually improve coverage
because answer spans are less likely to be split across chunk boundaries. The
default chunk size should be chosen from project evaluation results rather than
generic defaults.

Postgres full-text search should index `chunk_text` and selected metadata so
exact operational terms remain findable:

```text
system IDs
incident IDs
error codes
exception names
Kubernetes object names
configuration keys
command names
```

`pgvector` should index compact embedding text that includes the chunk summary,
related systems, source type, symptoms, signals, and resolution notes when
known. Avoid embedding raw logs, raw metric samples, or full chat transcripts.

Embedding requests should be isolated behind a backend service:

```text
EmbeddingService.embed(text, purpose, provider, model)
  -> returns vector, provider, model, dimensions, token_count
```

The service should batch where possible, apply concurrency limits, record model
metadata, and make failures retryable. Do not let database triggers or `pgai`
call the embedding provider.
