-- Apply after company_frontend_evidence_schema_2560.sql on existing databases.
CREATE TABLE IF NOT EXISTS evidence_chunk_parents (
    id UUID PRIMARY KEY,
    source_id UUID NOT NULL REFERENCES evidence_sources(id) ON DELETE CASCADE,
    parent_index INTEGER NOT NULL,
    parent_text TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (source_id, parent_index)
);

ALTER TABLE evidence_chunks
    ADD COLUMN IF NOT EXISTS parent_id UUID REFERENCES evidence_chunk_parents(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_evidence_chunks_parent ON evidence_chunks(parent_id, chunk_index);
