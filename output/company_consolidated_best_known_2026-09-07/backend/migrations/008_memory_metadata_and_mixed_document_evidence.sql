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
