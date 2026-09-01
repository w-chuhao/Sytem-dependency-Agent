# Postgres Search Schema

## Postgres Search Schema Direction

Keep the existing `long_term_memories` table as the durable memory source of
truth. Add document/chunk tables only when the project starts ingesting runbooks
or incident reports.

Possible future tables:

```text
rag_sources
  id
  tenant_id or workspace_id
  source_type
  source_uri
  title
  system_ids
  environment
  visibility_scope
  source_metadata JSONB
  status
  deleted_at
  created_at
  updated_at

rag_chunks
  id
  source_id
  tenant_id or workspace_id
  chunk_index
  chunk_text
  token_count
  system_ids
  environment
  visibility_scope
  metadata JSONB
  source_window JSONB
  embedding_provider
  embedding_model
  embedding_dimensions
  embedding vector
  search_tsvector
  status
  created_at
  updated_at

ingestion_jobs
  id
  tenant_id or workspace_id
  source_type
  source_uri
  status
  raw_record_count
  chunk_count
  indexed_count
  error_count
  error_summary
  started_at
  finished_at
```

If a source is deleted, superseded, or reprocessed, the application should
update `rag_sources` first, then delete or mark stale the related `rag_chunks`.
The agent should not retrieve chunks whose source is inactive, deleted, or
outside the user's visibility scope.

Use shared tables with explicit tenant, workspace, or visibility fields rather
than schema-per-tenant or database-per-tenant storage. Repository methods should
always receive the caller's visibility context and apply those filters in SQL;
prompt instructions are not an access-control boundary.

For near-term root-cause learning, continue storing compact reusable outcomes
as `long_term_memories` with `memory_type = failure_pattern`. A future
dedicated `root_cause_cases` table can be added later if the product needs
confirmed-vs-suspected status, structured evaluation, or dashboards.
