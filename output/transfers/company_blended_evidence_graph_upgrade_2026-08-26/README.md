# Company blended evidence and graph upgrade

This is a source overlay for `/home/coder/projects/cs-innovation`. It adds
DOCX table-order preservation and evidence-result context, then provides a
provider-neutral graph-chat patch that makes operational questions search
evidence before finalizing and adds graph context for confirmed source systems.

It intentionally excludes `.env`, credentials, certificates, model clients,
dependency lockfiles, database contents, and migrations.

## Apply order

1. Back up or commit the receiving checkout. Extract this archive at its root.
2. Overlay the three Python files under `backend/app/`.
3. Merge the small, provider-neutral changes in
   `company_graph_chat_changes.md` into the receiving graph-chat files.
   Preserve the existing `AITextClient`/`AIEmbeddingClient` provider boundary;
   this guide is intentionally not an executable patch because the company
   graph-chat source is not included in this workspace.
4. Run focused backend tests, then rebuild the full Compose stack:

   ```bash
   docker compose down
   docker compose build
   docker compose up -d
   ```

   Do not add `-v`.
5. Re-ingest the affected DOCX maintenance report so its chunks receive the
   corrected table and heading metadata.

## Safety contract

- Models select only registered typed read-only tools; backend code owns all
  parameterized SQL and Cypher construction.
- Do not add Gemini names, settings, or dependencies. Keep existing Qwen/GPT-OSS
  text routing and native 1024-value MXBai embeddings.
- Answers must distinguish cited report mitigation actions from graph context.
