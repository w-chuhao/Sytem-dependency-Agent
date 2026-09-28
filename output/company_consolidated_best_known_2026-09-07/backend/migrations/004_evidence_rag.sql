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
CREATE INDEX IF NOT EXISTS idx_evidence_chunks_search ON evidence_chunks USING GIN(search_vector);
CREATE INDEX IF NOT EXISTS idx_evidence_chunks_embedding ON evidence_chunks USING hnsw (embedding halfvec_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_evidence_events_source_time ON evidence_events(source_id, occurred_at DESC);
CREATE INDEX IF NOT EXISTS idx_evidence_metrics_system_time ON evidence_metric_samples(system_id, observed_at DESC);
