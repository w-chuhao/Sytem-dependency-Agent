-- Long-term memory schema: durable memories, vector retrieval, and the
-- ingestion pipeline. Requires 001_short_term_memory.sql for session FKs.
--
-- Run with:
--   psql "$POSTGRES_DSN" -f backend/migrations/002_long_term_memory.sql

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS long_term_memories (
    id UUID PRIMARY KEY,
    user_id TEXT NOT NULL,
    scope_id TEXT NOT NULL DEFAULT 'default-team',
    memory_type TEXT NOT NULL CHECK (
        memory_type IN (
            'durable_preference',
            'investigation_summary',
            'resolution_note',
            'failure_pattern'
        )
    ),
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    system_ids TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    source_session_id UUID REFERENCES agent_sessions(id) ON DELETE SET NULL,
    source_event_ids UUID[] NOT NULL DEFAULT ARRAY[]::UUID[],
    evidence_references JSONB NOT NULL DEFAULT '[]'::jsonb,
    confidence NUMERIC(3,2) NOT NULL DEFAULT 0.80,
    status TEXT NOT NULL DEFAULT 'active' CHECK (
        status IN (
            'active', 'pending_evaluation', 'pending_review', 'rejected',
            'inactive', 'deleted', 'expired', 'superseded'
        )
    ),
    embedding_text TEXT NOT NULL,
    embedding_provider TEXT NOT NULL DEFAULT 'gemini',
    embedding_model TEXT NOT NULL DEFAULT 'text-embedding-004',
    embedding vector(768),
    embedding_updated_at TIMESTAMPTZ,
    symptom_labels TEXT[],
    cause_labels TEXT[],
    resolution_labels TEXT[],
    incident_class TEXT,
    dependency_path_system_ids TEXT[],
    source_timestamp TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS long_term_memory_ingestion_jobs (
    id UUID PRIMARY KEY,
    user_id TEXT NOT NULL,
    scope_id TEXT NOT NULL DEFAULT 'default-team',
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

CREATE TABLE IF NOT EXISTS long_term_memory_sources (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES long_term_memory_ingestion_jobs(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL,
    scope_id TEXT NOT NULL DEFAULT 'default-team',
    source_type TEXT NOT NULL,
    source_text TEXT NOT NULL,
    raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    source_session_id UUID REFERENCES agent_sessions(id) ON DELETE SET NULL,
    source_event_ids UUID[] NOT NULL DEFAULT ARRAY[]::UUID[],
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS long_term_memory_chunks (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES long_term_memory_ingestion_jobs(id) ON DELETE CASCADE,
    source_id UUID NOT NULL REFERENCES long_term_memory_sources(id) ON DELETE CASCADE,
    memory_id UUID REFERENCES long_term_memories(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL,
    scope_id TEXT NOT NULL DEFAULT 'default-team',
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

CREATE TABLE IF NOT EXISTS long_term_memory_pipeline_evaluations (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES long_term_memory_ingestion_jobs(id) ON DELETE CASCADE,
    memory_id UUID REFERENCES long_term_memories(id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK (status IN ('passed', 'warning', 'failed')),
    metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    warnings JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Keep this schema usable when upgrading a database that used the former
-- incremental migration files.
ALTER TABLE long_term_memories
    ADD COLUMN IF NOT EXISTS scope_id TEXT NOT NULL DEFAULT 'default-team',
    ADD COLUMN IF NOT EXISTS symptom_labels TEXT[],
    ADD COLUMN IF NOT EXISTS cause_labels TEXT[],
    ADD COLUMN IF NOT EXISTS resolution_labels TEXT[],
    ADD COLUMN IF NOT EXISTS incident_class TEXT,
    ADD COLUMN IF NOT EXISTS dependency_path_system_ids TEXT[],
    ADD COLUMN IF NOT EXISTS source_timestamp TIMESTAMPTZ;

ALTER TABLE long_term_memory_ingestion_jobs
    ADD COLUMN IF NOT EXISTS scope_id TEXT NOT NULL DEFAULT 'default-team';

ALTER TABLE long_term_memory_sources
    ADD COLUMN IF NOT EXISTS scope_id TEXT NOT NULL DEFAULT 'default-team';

ALTER TABLE long_term_memory_chunks
    ADD COLUMN IF NOT EXISTS scope_id TEXT NOT NULL DEFAULT 'default-team';

ALTER TABLE long_term_memories
    DROP CONSTRAINT IF EXISTS long_term_memories_status_check;

ALTER TABLE long_term_memories
    ADD CONSTRAINT long_term_memories_status_check CHECK (
        status IN (
            'active', 'pending_evaluation', 'pending_review', 'rejected',
            'inactive', 'deleted', 'expired', 'superseded'
        )
    );

CREATE INDEX IF NOT EXISTS idx_long_term_memories_user_type
    ON long_term_memories(user_id, memory_type, status);
CREATE INDEX IF NOT EXISTS idx_long_term_memories_system_ids
    ON long_term_memories USING GIN(system_ids);
CREATE INDEX IF NOT EXISTS idx_long_term_memories_created
    ON long_term_memories(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_long_term_memories_scope_type
    ON long_term_memories(scope_id, memory_type, status);
CREATE INDEX IF NOT EXISTS idx_long_term_memories_scope_created
    ON long_term_memories(scope_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_long_term_memories_symptom_labels
    ON long_term_memories USING GIN(symptom_labels);
CREATE INDEX IF NOT EXISTS idx_long_term_memories_cause_labels
    ON long_term_memories USING GIN(cause_labels);
CREATE INDEX IF NOT EXISTS idx_long_term_memories_resolution_labels
    ON long_term_memories USING GIN(resolution_labels);
CREATE INDEX IF NOT EXISTS idx_long_term_memories_dependency_path_system_ids
    ON long_term_memories USING GIN(dependency_path_system_ids);
CREATE INDEX IF NOT EXISTS idx_long_term_memories_incident_class
    ON long_term_memories(scope_id, incident_class) WHERE incident_class IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_long_term_memories_source_timestamp
    ON long_term_memories(scope_id, source_timestamp DESC) WHERE source_timestamp IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_long_term_memory_jobs_status
    ON long_term_memory_ingestion_jobs(status, updated_at);
CREATE INDEX IF NOT EXISTS idx_long_term_memory_jobs_user
    ON long_term_memory_ingestion_jobs(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_long_term_memory_jobs_scope
    ON long_term_memory_ingestion_jobs(scope_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_long_term_memory_sources_job
    ON long_term_memory_sources(job_id);
CREATE INDEX IF NOT EXISTS idx_long_term_memory_sources_scope
    ON long_term_memory_sources(scope_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_long_term_memory_chunks_memory
    ON long_term_memory_chunks(memory_id, chunk_index);
CREATE INDEX IF NOT EXISTS idx_long_term_memory_chunks_user
    ON long_term_memory_chunks(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_long_term_memory_chunks_scope
    ON long_term_memory_chunks(scope_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_long_term_memory_evaluations_job
    ON long_term_memory_pipeline_evaluations(job_id);

-- Recreate vector indexes so an existing database receives the final index
-- definition too. HNSW requires pgvector.
DROP INDEX IF EXISTS idx_long_term_memories_embedding;
CREATE INDEX idx_long_term_memories_embedding
    ON long_term_memories USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

DROP INDEX IF EXISTS idx_long_term_memory_chunks_embedding;
CREATE INDEX idx_long_term_memory_chunks_embedding
    ON long_term_memory_chunks USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);
