-- SQL script for 004 long term memory pipeline.
CREATE TABLE IF NOT EXISTS long_term_memory_ingestion_jobs (
    id UUID PRIMARY KEY,
    user_id TEXT NOT NULL,
    source_session_id UUID REFERENCES agent_sessions(id) ON DELETE SET NULL,
    source_event_ids UUID[] NOT NULL DEFAULT ARRAY[]::UUID[],
    memory_id UUID REFERENCES long_term_memories(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'processing', 'completed', 'completed_with_warnings', 'failed')),
    stage TEXT NOT NULL DEFAULT 'ingestion'
        CHECK (stage IN ('ingestion', 'processing', 'enrichment', 'chunking', 'embedding', 'indexing', 'evaluation')),
    attempts INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL DEFAULT 3,
    proposal JSONB NOT NULL DEFAULT '{}'::jsonb,
    config JSONB NOT NULL DEFAULT '{}'::jsonb,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_long_term_memory_jobs_status
ON long_term_memory_ingestion_jobs(status, updated_at);

CREATE INDEX IF NOT EXISTS idx_long_term_memory_jobs_user
ON long_term_memory_ingestion_jobs(user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS long_term_memory_sources (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES long_term_memory_ingestion_jobs(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL,
    source_type TEXT NOT NULL,
    source_text TEXT NOT NULL,
    raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    source_session_id UUID REFERENCES agent_sessions(id) ON DELETE SET NULL,
    source_event_ids UUID[] NOT NULL DEFAULT ARRAY[]::UUID[],
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_long_term_memory_sources_job
ON long_term_memory_sources(job_id);

CREATE TABLE IF NOT EXISTS long_term_memory_chunks (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES long_term_memory_ingestion_jobs(id) ON DELETE CASCADE,
    source_id UUID NOT NULL REFERENCES long_term_memory_sources(id) ON DELETE CASCADE,
    memory_id UUID REFERENCES long_term_memories(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    token_count INTEGER NOT NULL DEFAULT 0,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    embedding_provider TEXT NOT NULL DEFAULT 'gemini',
    embedding_model TEXT NOT NULL DEFAULT 'text-embedding-004',
    embedding vector(768),
    embedding_updated_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (memory_id, chunk_index)
);

CREATE INDEX IF NOT EXISTS idx_long_term_memory_chunks_memory
ON long_term_memory_chunks(memory_id, chunk_index);

CREATE INDEX IF NOT EXISTS idx_long_term_memory_chunks_user
ON long_term_memory_chunks(user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_long_term_memory_chunks_embedding
ON long_term_memory_chunks USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

CREATE TABLE IF NOT EXISTS long_term_memory_pipeline_evaluations (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES long_term_memory_ingestion_jobs(id) ON DELETE CASCADE,
    memory_id UUID REFERENCES long_term_memories(id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK (status IN ('passed', 'warning', 'failed')),
    metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    warnings JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_long_term_memory_evaluations_job
ON long_term_memory_pipeline_evaluations(job_id);
