-- Optional structured metadata for precise long-term-memory retrieval.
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

CREATE INDEX IF NOT EXISTS idx_long_term_memories_dependency_path_system_ids
    ON long_term_memories USING GIN(dependency_path_system_ids);

CREATE INDEX IF NOT EXISTS idx_long_term_memories_incident_class
    ON long_term_memories(scope_id, incident_class)
    WHERE incident_class IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_long_term_memories_source_timestamp
    ON long_term_memories(scope_id, source_timestamp DESC)
    WHERE source_timestamp IS NOT NULL;

