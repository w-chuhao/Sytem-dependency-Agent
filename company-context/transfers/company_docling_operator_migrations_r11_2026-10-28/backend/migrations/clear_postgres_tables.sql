-- Clears all application data while preserving tables, indexes, extensions,
-- seeded evidence categories, and other schema objects. This is destructive.
--
-- Uploaded files in EVIDENCE_UPLOAD_DIR are outside Postgres and are not
-- removed by this script. Delete that storage separately only when intended.
--
-- Run with:
--   psql "$POSTGRES_DSN" -f backend/migrations/clear_postgres_tables.sql

TRUNCATE TABLE
    public.long_term_memory_evidence_links,
    public.evidence_memory_promotions,
    public.evidence_chunks,
    public.evidence_events,
    public.evidence_metric_samples,
    public.evidence_ingestion_jobs,
    public.evidence_source_systems,
    public.evidence_sources,
    public.session_events,
    public.session_state,
    public.user_preferences,
    public.long_term_memory_pipeline_evaluations,
    public.long_term_memory_chunks,
    public.long_term_memory_sources,
    public.long_term_memory_ingestion_jobs,
    public.long_term_memories,
    public.agent_sessions
CASCADE;
