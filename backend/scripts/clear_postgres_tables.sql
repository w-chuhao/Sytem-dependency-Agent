-- Clears all short- and long-term memory data while preserving tables, indexes,
-- constraints, extensions, and other schema objects. This is destructive.
--
-- Run with:
--   psql "$POSTGRES_DSN" -f backend/scripts/clear_postgres_tables.sql

TRUNCATE TABLE
    public.session_events,
    public.session_state,
    public.user_preferences,
    public.long_term_memory_pipeline_evaluations,
    public.long_term_memory_chunks,
    public.long_term_memory_sources,
    public.long_term_memory_ingestion_jobs,
    public.long_term_memories,
    public.agent_sessions
RESTART IDENTITY CASCADE;
