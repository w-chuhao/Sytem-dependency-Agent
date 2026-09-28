# Manifest

- `backend/app/core/config.py`
- `backend/app/evaluation_test/retrieval/database.py`
- `backend/app/repositories/evidence_repository.py`
- `backend/app/repositories/ingestion_pipeline_repository.py`
- `backend/app/repositories/long_term_memory_repository.py`
- `backend/migrations/002_long_term_memory.sql`
- `backend/migrations/004_evidence_rag.sql`
- `backend/migrations/010_qwen3_embedding_4b_2560.sql`
- `backend/scripts/reembed_qwen3_embedding_4b.py`
- `backend/.env.example`

The archive deliberately excludes `backend/.env`, credentials, certificates,
database data, and named volumes.
