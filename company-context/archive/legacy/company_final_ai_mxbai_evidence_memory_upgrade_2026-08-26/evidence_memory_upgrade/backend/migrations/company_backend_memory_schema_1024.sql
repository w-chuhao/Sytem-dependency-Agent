-- Backend chat and long-term-memory schema (1024 vectors)
-- Company-machine bootstrap schema. Uses vector(1024) to match the company
-- AI embedding configuration. This is a company-only schema bootstrap.
--
-- This consolidates the required schema and intentionally omits the local-only
-- vector-alignment migration.

-- Short-term memory schema: chat sessions, events, current state, and
-- session-scoped user preferences. Apply before 002_long_term_memory.sql.
--
-- Run with:
--   psql "$POSTGRES_DSN" -f backend/migrations/001_short_term_memory.sql

CREATE TABLE IF NOT EXISTS agent_sessions (
    id UUID PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT,
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'ended')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    ended_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS session_events (
    id UUID PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES agent_sessions(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL CHECK (
        event_type IN (
            'user_message',
            'assistant_message',
            'tool_call',
            'state_update',
            'error'
        )
    ),
    role TEXT CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS session_state (
    session_id UUID PRIMARY KEY REFERENCES agent_sessions(id) ON DELETE CASCADE,
    state JSONB NOT NULL DEFAULT '{}'::jsonb,
    version INTEGER NOT NULL DEFAULT 1,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS user_preferences (
    user_id TEXT NOT NULL,
    preference_key TEXT NOT NULL,
    preference_value TEXT NOT NULL,
    source_session_id UUID REFERENCES agent_sessions(id) ON DELETE SET NULL,
    confidence NUMERIC(3,2) NOT NULL DEFAULT 1.00,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, preference_key)
);

CREATE INDEX IF NOT EXISTS idx_agent_sessions_user_updated
    ON agent_sessions(user_id, updated_at);

CREATE INDEX IF NOT EXISTS idx_session_events_session_created
    ON session_events(session_id, created_at);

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
    embedding_provider TEXT NOT NULL DEFAULT 'ai',
    embedding_model TEXT NOT NULL DEFAULT 'text-embedding-004',
    embedding vector(1024),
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
    embedding_provider TEXT NOT NULL DEFAULT 'ai',
    embedding_model TEXT NOT NULL DEFAULT 'text-embedding-004',
    embedding vector(1024),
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

-- Align an existing empty database to the company embedding dimension.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM long_term_memories WHERE embedding IS NOT NULL AND vector_dims(embedding) <> 1024)
       OR EXISTS (SELECT 1 FROM long_term_memory_chunks WHERE embedding IS NOT NULL AND vector_dims(embedding) <> 1024) THEN
        RAISE EXCEPTION 'Clear or re-embed non-1024 long-term-memory embeddings before applying this company schema.';
    END IF;
END $$;

DROP INDEX IF EXISTS idx_long_term_memories_embedding;
ALTER TABLE long_term_memories ALTER COLUMN embedding TYPE vector(1024) USING embedding::vector(1024);
CREATE INDEX idx_long_term_memories_embedding ON long_term_memories USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);

DROP INDEX IF EXISTS idx_long_term_memory_chunks_embedding;
ALTER TABLE long_term_memory_chunks ALTER COLUMN embedding TYPE vector(1024) USING embedding::vector(1024);
CREATE INDEX idx_long_term_memory_chunks_embedding ON long_term_memory_chunks USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);

