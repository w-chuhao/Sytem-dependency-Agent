-- Frontend evidence schema (1024 vectors)
-- Company-machine bootstrap schema. Uses vector(1024) to match the company
-- AI embedding configuration. This is a company-only schema bootstrap.
--
-- This consolidates the required schema and intentionally omits the local-only
-- vector-alignment migration.

-- Categorized uploaded evidence for incident reports and telemetry.
-- Apply only after the deployment's existing 001-003 migrations have been verified.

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
    ('00000000-0000-0000-0000-000000000405', 'metric', 'Metric data', '00000000-0000-0000-0000-000000000403')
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
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'queued', 'processing', 'active', 'failed', 'deleted')),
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

CREATE TABLE IF NOT EXISTS evidence_chunks (
    id UUID PRIMARY KEY,
    source_id UUID NOT NULL REFERENCES evidence_sources(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    citation_label TEXT NOT NULL,
    token_count INTEGER NOT NULL DEFAULT 0,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    embedding_provider TEXT NOT NULL,
    embedding_model TEXT NOT NULL,
    embedding vector(1024),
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
CREATE INDEX IF NOT EXISTS idx_evidence_chunks_search ON evidence_chunks USING GIN(search_vector);
CREATE INDEX IF NOT EXISTS idx_evidence_chunks_embedding ON evidence_chunks USING hnsw (embedding vector_cosine_ops);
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

-- Safe upgrade for deployments created before long-term-memory enrichment and
-- mixed DOCX evidence support. Run after migrations 001-007.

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

-- Align an existing empty database to the company embedding dimension.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM evidence_chunks WHERE embedding IS NOT NULL AND vector_dims(embedding) <> 1024) THEN
        RAISE EXCEPTION 'Clear or re-embed non-1024 evidence embeddings before applying this company schema.';
    END IF;
END $$;

DROP INDEX IF EXISTS idx_evidence_chunks_embedding;
ALTER TABLE evidence_chunks ALTER COLUMN embedding TYPE vector(1024) USING embedding::vector(1024);
CREATE INDEX idx_evidence_chunks_embedding ON evidence_chunks USING hnsw (embedding vector_cosine_ops);

