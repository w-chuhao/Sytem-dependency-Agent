# Company evidence and memory upgrade — provider-neutral / MXBai 1024

This is the single replacement bundle for the earlier fragmented evidence,
mixed-DOCX, automatic-provenance, and database-schema transfers. Do not apply
those older transfers after this one.

## Provider contract

- Text classification, drafting, and verification use the company machine's
  existing `AITextClient` and its configured Qwen/GPT-OSS routing.
- Evidence and long-term-memory vectors use the existing `AIEmbeddingClient`.
  Keep `AI_EMBEDDING_MODEL=mxbai-embed` and
  `AI_EMBEDDING_DIMENSIONS=1024` in the company `.env`.
- Provider metadata defaults to `ai`; it is descriptive only. The actual model
  comes from the existing company `.env`.

## Included functionality

- Native model-free DOCX/PDF/TXT extraction and chunking.
- Mixed DOCX review: malformed or partial text-model section JSON becomes
  editable unclassified cards rather than a failed upload.
- Separate child evidence sources for confirmed system-profile and
  incident-report sections.
- Exact automatic provenance for new memory promotions.
- Company PostgreSQL bootstrap scripts using 1024-dimensional vectors, plus a
  table-content-only clear script. No local-only vector-alignment migration is included.
- Draft-upload recovery: stale preview records with a missing file are retired
  instead of being returned as reusable uploads.

## Install

Extract the ZIP on the company machine and work from
`/home/coder/projects/cs-innovation`.

1. Copy its supplied `backend/` and `frontend/` files into matching project
   paths. Do not overwrite `backend/app/services/ai_model/` or your `.env`.

2. If the company memory/evidence schema has not already been installed,
   inspect the database and apply the two included company schema scripts in
   filename order. The clear script removes rows only; it does not alter tables.

3. Rebuild the full stack:

   ```bash
   docker compose up -d --build --force-recreate
   docker compose ps
   docker compose logs -f --tail=100 backend memory-worker frontend
   ```

4. In the receiving `compose.yaml`, mount the same named
   `evidence_uploads` volume at `/app/data/evidence_uploads` in both `backend`
   and `memory-worker`. Do not use `docker compose down -v`.

## Notes

- Chunk target and overlap affect embedding chunks, not section-classification
  response format.
- For large incident-report memory drafts, configure
  `MEMORY_PIPELINE_MAX_SOURCE_CHARS=120000` (or an approved model-context
  budget). It bounds prompt input and is separate from output-token settings.
- Preview stores a draft-source record and its file before confirmation.
  Missing draft files now return a clear re-upload message.
- See `BLENDED_INVESTIGATION_APPLY.md` for the provider-neutral company
  graph-chat overlay that combines cited evidence with graph context.
- Existing memories are not backfilled with exact chunk links. Promote again
  after evidence is ingested to create provenance links.
- No secrets, model weights, dependency caches, or generated artefacts are in
  this bundle.
