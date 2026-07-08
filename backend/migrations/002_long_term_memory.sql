-- SQL script for 002 long term memory.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS long_term_memories (
    id UUID PRIMARY KEY,
    user_id TEXT NOT NULL,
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
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (
            status IN (
                'active',
                'pending_evaluation',
                'pending_review',
                'rejected',
                'inactive',
                'deleted',
                'expired',
                'superseded'
            )
        ),
    embedding_text TEXT NOT NULL,
    embedding_provider TEXT NOT NULL DEFAULT 'gemini',
    embedding_model TEXT NOT NULL DEFAULT 'text-embedding-004',
    embedding vector(768),
    embedding_updated_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_long_term_memories_user_type
ON long_term_memories(user_id, memory_type, status);

CREATE INDEX IF NOT EXISTS idx_long_term_memories_system_ids
ON long_term_memories USING GIN(system_ids);

CREATE INDEX IF NOT EXISTS idx_long_term_memories_created
ON long_term_memories(user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_long_term_memories_embedding
ON long_term_memories USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
