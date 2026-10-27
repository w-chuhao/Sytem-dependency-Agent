-- Standalone fresh-database schema for uploaded evidence at 2560 dimensions.
-- Apply after company_backend_memory_schema_2560.sql.
-- Run psql with ON_ERROR_STOP=1 so the transaction is rolled back on failure.

BEGIN;

DO $$
BEGIN
    IF to_regtype('halfvec') IS NULL THEN
        RAISE EXCEPTION 'pgvector with halfvec support (version 0.7.0 or newer) is required for 2560-dimensional HNSW indexes.';
    END IF;
END $$;

-- Categorized uploaded evidence for incident reports and telemetry. The
-- backend/memory consolidated schema must be applied first.

CREATE TABLE IF NOT EXISTS evidence_categories (
    id UUID PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    parent_id UUID REFERENCES evidence_categories(id) ON DELETE RESTRICT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO evidence_categories (id, slug, display_name, parent_id) VALUES
    ('00000000-0000-0000-0000-000000000401', 'documents', 'Documents', NULL),
    ('00000000-0000-0000-0000-000000000402', 'incident_report', 'Incident report', '00000000-0000-0000-0000-000000000401'),
    ('00000000-0000-0000-0000-000000000403', 'telemetry', 'Telemetry', NULL),
    ('00000000-0000-0000-0000-000000000404', 'event', 'Event data', '00000000-0000-0000-0000-000000000403'),
    ('00000000-0000-0000-0000-000000000405', 'metric', 'Metric data', '00000000-0000-0000-0000-000000000403'),
    ('00000000-0000-0000-0000-000000000408', 'general_document', 'General document', '00000000-0000-0000-0000-000000000401')
ON CONFLICT (slug) DO NOTHING;

CREATE TABLE IF NOT EXISTS evidence_sources (
    id UUID PRIMARY KEY,
    user_id TEXT NOT NULL,
    scope_id TEXT NOT NULL DEFAULT 'default-team',
    category_id UUID NOT NULL REFERENCES evidence_categories(id),
    title TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    content_type TEXT NOT NULL DEFAULT '',
    storage_path TEXT NOT NULL,
    checksum TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'preparing', 'queued', 'processing', 'active', 'failed', 'deleted')),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS evidence_source_systems (
    source_id UUID NOT NULL REFERENCES evidence_sources(id) ON DELETE CASCADE,
    system_id TEXT NOT NULL,
    association_origin TEXT NOT NULL CHECK (association_origin IN ('user_confirmed', 'inferred_confirmed')),
    PRIMARY KEY (source_id, system_id)
);

CREATE TABLE IF NOT EXISTS evidence_ingestion_jobs (
    id UUID PRIMARY KEY,
    source_id UUID NOT NULL REFERENCES evidence_sources(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'processing', 'completed', 'completed_with_warnings', 'failed')),
    purpose TEXT NOT NULL DEFAULT 'indexing' CHECK (purpose IN ('preparation', 'indexing')),
    stage TEXT NOT NULL DEFAULT 'validation' CHECK (stage IN ('validation', 'extraction', 'normalization', 'chunking', 'embedding', 'indexing')),
    attempts INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL DEFAULT 3,
    record_count INTEGER NOT NULL DEFAULT 0,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    error_count INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS evidence_chunk_parents (
    id UUID PRIMARY KEY,
    source_id UUID NOT NULL REFERENCES evidence_sources(id) ON DELETE CASCADE,
    parent_index INTEGER NOT NULL,
    parent_text TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (source_id, parent_index)
);

CREATE TABLE IF NOT EXISTS evidence_chunks (
    id UUID PRIMARY KEY,
    source_id UUID NOT NULL REFERENCES evidence_sources(id) ON DELETE CASCADE,
    parent_id UUID REFERENCES evidence_chunk_parents(id) ON DELETE SET NULL,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    citation_label TEXT NOT NULL,
    token_count INTEGER NOT NULL DEFAULT 0,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    embedding_provider TEXT NOT NULL,
    embedding_model TEXT NOT NULL,
    embedding halfvec(2560),
    search_vector TSVECTOR GENERATED ALWAYS AS (to_tsvector('english', chunk_text)) STORED,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (source_id, chunk_index)
);

CREATE TABLE IF NOT EXISTS evidence_events (
    id UUID PRIMARY KEY,
    source_id UUID NOT NULL REFERENCES evidence_sources(id) ON DELETE CASCADE,
    source_row INTEGER NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL,
    event_type TEXT NOT NULL,
    message TEXT NOT NULL,
    system_id TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (source_id, source_row)
);

CREATE TABLE IF NOT EXISTS evidence_metric_samples (
    id UUID PRIMARY KEY,
    source_id UUID NOT NULL REFERENCES evidence_sources(id) ON DELETE CASCADE,
    source_row INTEGER NOT NULL,
    observed_at TIMESTAMPTZ NOT NULL,
    metric_name TEXT NOT NULL,
    metric_value DOUBLE PRECISION NOT NULL,
    system_id TEXT NOT NULL,
    source_name TEXT NOT NULL DEFAULT '',
    unit TEXT NOT NULL DEFAULT '',
    tags JSONB NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (source_id, source_row)
);

CREATE TABLE IF NOT EXISTS evidence_memory_promotions (
    id UUID PRIMARY KEY,
    source_id UUID NOT NULL REFERENCES evidence_sources(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL,
    scope_id TEXT NOT NULL DEFAULT 'default-team',
    memory_job_id UUID REFERENCES long_term_memory_ingestion_jobs(id) ON DELETE SET NULL,
    memory_type TEXT NOT NULL,
    draft JSONB NOT NULL DEFAULT '{}'::jsonb,
    selected_references JSONB NOT NULL DEFAULT '[]'::jsonb,
    status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'active', 'pending_review', 'rejected', 'failed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS long_term_memory_evidence_links (
    memory_id UUID NOT NULL REFERENCES long_term_memories(id) ON DELETE CASCADE,
    source_id UUID NOT NULL REFERENCES evidence_sources(id) ON DELETE CASCADE,
    chunk_id UUID REFERENCES evidence_chunks(id) ON DELETE SET NULL,
    promotion_id UUID REFERENCES evidence_memory_promotions(id) ON DELETE SET NULL,
    citation_label TEXT NOT NULL,
    PRIMARY KEY (memory_id, source_id, citation_label)
);

CREATE INDEX IF NOT EXISTS idx_evidence_sources_scope_category ON evidence_sources(scope_id, category_id, status);
CREATE INDEX IF NOT EXISTS idx_evidence_jobs_status ON evidence_ingestion_jobs(status, updated_at);
CREATE INDEX IF NOT EXISTS idx_evidence_chunks_source ON evidence_chunks(source_id, chunk_index);
CREATE INDEX IF NOT EXISTS idx_evidence_chunks_parent ON evidence_chunks(parent_id, chunk_index);
CREATE INDEX IF NOT EXISTS idx_evidence_chunks_search ON evidence_chunks USING GIN(search_vector);
CREATE INDEX IF NOT EXISTS idx_evidence_chunks_embedding ON evidence_chunks USING hnsw (embedding halfvec_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_evidence_events_source_time ON evidence_events(source_id, occurred_at DESC);
CREATE INDEX IF NOT EXISTS idx_evidence_metrics_system_time ON evidence_metric_samples(system_id, observed_at DESC);

-- Cited system-purpose documents.  The content remains in evidence_sources/
-- evidence_chunks; this migration deliberately does not make an AI-generated
-- description authoritative on the Neo4j System node.

INSERT INTO evidence_categories (id, slug, display_name, parent_id) VALUES
    ('00000000-0000-0000-0000-000000000406', 'system_profile', 'System profile', '00000000-0000-0000-0000-000000000401')
ON CONFLICT (slug) DO NOTHING;

-- A source may be retried after failure, but only one active source per scope
-- may represent the same file content.

CREATE UNIQUE INDEX IF NOT EXISTS uq_evidence_sources_active_checksum
    ON evidence_sources (scope_id, checksum)
    WHERE status = 'active';

-- Long-term-memory enrichment and mixed DOCX evidence support.

ALTER TABLE long_term_memories
    ADD COLUMN IF NOT EXISTS symptom_labels TEXT[],
    ADD COLUMN IF NOT EXISTS cause_labels TEXT[],
    ADD COLUMN IF NOT EXISTS resolution_labels TEXT[],
    ADD COLUMN IF NOT EXISTS incident_class TEXT,
    ADD COLUMN IF NOT EXISTS dependency_path_system_ids TEXT[],
    ADD COLUMN IF NOT EXISTS source_timestamp TIMESTAMPTZ;

CREATE INDEX IF NOT EXISTS idx_long_term_memories_symptom_labels
    ON long_term_memories USING GIN(symptom_labels);
CREATE INDEX IF NOT EXISTS idx_long_term_memories_cause_labels
    ON long_term_memories USING GIN(cause_labels);
CREATE INDEX IF NOT EXISTS idx_long_term_memories_resolution_labels
    ON long_term_memories USING GIN(resolution_labels);

ALTER TABLE evidence_sources
    ADD COLUMN IF NOT EXISTS parent_source_id UUID REFERENCES evidence_sources(id) ON DELETE CASCADE;

CREATE INDEX IF NOT EXISTS idx_evidence_sources_parent
    ON evidence_sources(parent_source_id)
    WHERE parent_source_id IS NOT NULL;

INSERT INTO evidence_categories (id, slug, display_name, parent_id) VALUES
    ('00000000-0000-0000-0000-000000000407', 'mixed_document', 'Mixed document', '00000000-0000-0000-0000-000000000401')
ON CONFLICT (slug) DO NOTHING;

-- Replace legacy provider-specific labels with provider-neutral AI naming.

ALTER TABLE long_term_memories
    ALTER COLUMN embedding_provider SET DEFAULT 'ai';

ALTER TABLE long_term_memory_chunks
    ALTER COLUMN embedding_provider SET DEFAULT 'ai';

UPDATE long_term_memories
SET embedding_provider = 'ai'
WHERE embedding_provider = 'gemini';

UPDATE long_term_memory_chunks
SET embedding_provider = 'ai'
WHERE embedding_provider = 'gemini';

UPDATE evidence_sources
SET metadata = jsonb_set(metadata, '{classification,method}', '"ai"'::jsonb)
WHERE metadata->'classification'->>'method' = 'gemini';

COMMIT;
