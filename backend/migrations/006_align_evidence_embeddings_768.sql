-- Align existing evidence storage with this deployment's configured 768-vector output.
-- Stop rather than discard data if a populated database contains another dimension.

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM evidence_chunks
        WHERE embedding IS NOT NULL AND vector_dims(embedding) <> 768
    ) THEN
        RAISE EXCEPTION 'Cannot change evidence_chunks.embedding to vector(768): existing non-768 embeddings must be re-embedded first.';
    END IF;
END $$;

DROP INDEX IF EXISTS idx_evidence_chunks_embedding;

ALTER TABLE evidence_chunks
    ALTER COLUMN embedding TYPE vector(768)
    USING embedding::vector(768);

CREATE INDEX IF NOT EXISTS idx_evidence_chunks_embedding
    ON evidence_chunks USING hnsw (embedding vector_cosine_ops);
