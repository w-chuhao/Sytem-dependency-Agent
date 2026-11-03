-- Migrate derived embeddings to Qwen3-Embedding-4B at 2560 dimensions.
-- pgvector HNSW supports vector up to 2000 dimensions only, so use halfvec.
-- Existing vectors are intentionally cleared; their source text and IDs remain.
-- Run backend/scripts/reembed_qwen3_embedding_4b.py immediately afterwards.

DO $$
BEGIN
    IF to_regtype('halfvec') IS NULL THEN
        RAISE EXCEPTION 'pgvector with halfvec support (version 0.7.0 or newer) is required for 2560-dimensional HNSW indexes.';
    END IF;
END $$;

DROP INDEX IF EXISTS idx_evidence_chunks_embedding;
DROP INDEX IF EXISTS idx_long_term_memories_embedding;
DROP INDEX IF EXISTS idx_long_term_memory_chunks_embedding;

ALTER TABLE evidence_chunks
    ALTER COLUMN embedding TYPE halfvec(2560)
    USING NULL::halfvec(2560);
ALTER TABLE long_term_memories
    ALTER COLUMN embedding TYPE halfvec(2560)
    USING NULL::halfvec(2560);
ALTER TABLE long_term_memory_chunks
    ALTER COLUMN embedding TYPE halfvec(2560)
    USING NULL::halfvec(2560);

CREATE INDEX idx_evidence_chunks_embedding
    ON evidence_chunks USING hnsw (embedding halfvec_cosine_ops)
    WITH (m = 16, ef_construction = 64);
CREATE INDEX idx_long_term_memories_embedding
    ON long_term_memories USING hnsw (embedding halfvec_cosine_ops)
    WITH (m = 16, ef_construction = 64);
CREATE INDEX idx_long_term_memory_chunks_embedding
    ON long_term_memory_chunks USING hnsw (embedding halfvec_cosine_ops)
    WITH (m = 16, ef_construction = 64);
