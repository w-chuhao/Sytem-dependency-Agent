# Shortcut commands

Run in the company Coder terminal from the configured project root (containing
`compose.yaml`). These commands use the company host Docling setup.

## Rebuild the whole workspace

Rebuild both application images and recreate the API, both workers and frontend.
Existing database/search services and named volumes are retained. Docling must
be available; wait for database/search readiness before starting the API.

```sh
bash scripts/company/docling-runtime.sh start && \
docker compose build --no-cache backend frontend && \
docker compose up -d --no-deps postgres neo4j opensearch && \
docker compose up -d --force-recreate --no-deps backend && \
curl --fail --retry 30 --retry-connrefused --retry-delay 2 http://127.0.0.1:8000/health && \
docker compose up -d --force-recreate --no-deps memory-worker && \
docker compose up -d --force-recreate --no-deps evidence-worker && \
docker compose up -d --force-recreate --no-deps frontend && \
docker compose ps
```

## Refresh RAG documents

Run after services are ready and active upload/memory jobs finish. Reprocess
eligible stale active documents in `default-team`; unchanged documents are
skipped. Add `--scope-id YOUR_SCOPE` for another scope. This may reconvert files,
rebuild passages and regenerate embeddings; it is separate from a code rebuild.

```sh
docker compose exec -T backend python -m app.rag_refresh --apply
```

## Restart Docling

Restart the managed host converter and verify conversion readiness. If `/tmp`
was cleared, `start` restores dependencies; missing approved PDF/OCR models need
separate restoration. Recreate backend and both workers if runtime token/settings
changed (the rebuild block above also does this).

```sh
bash scripts/company/docling-runtime.sh stop && \
bash scripts/company/docling-runtime.sh start && \
bash scripts/company/docling-runtime.sh status && \
bash scripts/company/docling-runtime.sh smoke
```
