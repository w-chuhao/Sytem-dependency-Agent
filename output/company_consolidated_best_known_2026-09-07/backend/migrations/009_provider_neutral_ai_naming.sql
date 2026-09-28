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
