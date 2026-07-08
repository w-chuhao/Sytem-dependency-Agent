-- SQL script for 003 long term memory hnsw index.
DROP INDEX IF EXISTS idx_long_term_memories_embedding;

CREATE INDEX IF NOT EXISTS idx_long_term_memories_embedding
ON long_term_memories USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
