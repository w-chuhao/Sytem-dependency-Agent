# Qwen3-Embedding-4B 2560-dimension migration

This overlay changes retrieval storage to `halfvec(2560)` for
`Qwen/Qwen3-Embedding-4B`. It updates evidence and long-term-memory writes,
reads, HNSW indexes, and the retrieval evaluation helper.

`vector(2560)` cannot be HNSW-indexed by pgvector. `halfvec(2560)` can, but
requires pgvector 0.7.0 or newer. The SQL migration preserves source text and
row IDs but intentionally clears derived embeddings; the included script
rebuilds them and can resume after an interruption.

Before applying, update the live `backend/.env` yourself:

```text
AI_EMBEDDING_MODEL=Qwen/Qwen3-Embedding-4B
AI_EMBEDDING_DIMENSIONS=2560
```

Do not copy an `.env`, credentials, certificates, or volumes from this archive.

Apply from `/home/coder/projects/cs-innovation`:

```bash
docker compose exec backend python -c "from app.services.ai_model import AIEmbeddingClient; print(len(AIEmbeddingClient().embed_text('dimension probe', 'Qwen3 migration probe')))"
docker compose exec -T postgres psql -U postgres -d postgres < backend/migrations/010_qwen3_embedding_4b_2560.sql
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
docker compose exec backend python scripts/reembed_qwen3_embedding_4b.py --batch-size 25
```

The probe must print `2560`. If it does not, stop before applying the SQL.
After re-embedding, run the evidence benchmark and confirm the three column
types with `\d+ evidence_chunks`, `\d+ long_term_memories`, and
`\d+ long_term_memory_chunks` inside `psql`.
