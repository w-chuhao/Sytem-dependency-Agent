-- Share durable operational memory across the team while keeping user_id for attribution.
ALTER TABLE long_term_memories
    ADD COLUMN IF NOT EXISTS scope_id TEXT NOT NULL DEFAULT 'default-team';

ALTER TABLE long_term_memory_ingestion_jobs
    ADD COLUMN IF NOT EXISTS scope_id TEXT NOT NULL DEFAULT 'default-team';

ALTER TABLE long_term_memory_sources
    ADD COLUMN IF NOT EXISTS scope_id TEXT NOT NULL DEFAULT 'default-team';

ALTER TABLE long_term_memory_chunks
    ADD COLUMN IF NOT EXISTS scope_id TEXT NOT NULL DEFAULT 'default-team';

CREATE INDEX IF NOT EXISTS idx_long_term_memories_scope_type
    ON long_term_memories(scope_id, memory_type, status);

CREATE INDEX IF NOT EXISTS idx_long_term_memories_scope_created
    ON long_term_memories(scope_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_long_term_memory_jobs_scope
    ON long_term_memory_ingestion_jobs(scope_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_long_term_memory_sources_scope
    ON long_term_memory_sources(scope_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_long_term_memory_chunks_scope
    ON long_term_memory_chunks(scope_id, created_at DESC);
