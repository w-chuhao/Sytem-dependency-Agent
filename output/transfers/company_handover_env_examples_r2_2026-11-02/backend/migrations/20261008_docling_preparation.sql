-- Upgrade existing evidence installations before starting the v6 workers.
-- Run with psql -v ON_ERROR_STOP=1 -f <this file>.
BEGIN;

INSERT INTO evidence_categories (id, slug, display_name, parent_id)
SELECT '00000000-0000-0000-0000-000000000408', 'general_document', 'General document', id
FROM evidence_categories WHERE slug = 'documents'
ON CONFLICT (slug) DO NOTHING;

ALTER TABLE evidence_sources DROP CONSTRAINT IF EXISTS evidence_sources_status_check;
ALTER TABLE evidence_sources ADD CONSTRAINT evidence_sources_status_check
    CHECK (status IN ('draft', 'preparing', 'queued', 'processing', 'active', 'failed', 'deleted'));
ALTER TABLE evidence_ingestion_jobs ADD COLUMN IF NOT EXISTS purpose TEXT NOT NULL DEFAULT 'indexing';
ALTER TABLE evidence_ingestion_jobs DROP CONSTRAINT IF EXISTS evidence_ingestion_jobs_purpose_check;
ALTER TABLE evidence_ingestion_jobs ADD CONSTRAINT evidence_ingestion_jobs_purpose_check
    CHECK (purpose IN ('preparation', 'indexing'));

COMMIT;
