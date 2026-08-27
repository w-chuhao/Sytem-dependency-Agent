# Company evidence UI and ingestion-status fix

This is a small source overlay for the company deployment at
`/home/coder/projects/cs-innovation`. It fixes the evidence-import layout and
frontend job-status reporting only. It contains no credentials, `.env` files,
database migrations, container images, uploads, or volumes.

## Included files

- `frontend/src/components/import/EvidenceImportPanel.tsx`
  - Keeps system/section review and the AI memory-draft panel side by side on
    wide screens, stacking them on narrow screens.
  - Places the ingest button below the systems/sections it confirms.
  - Makes the button state explicit: ready, in progress, ingested, or failed.
- `frontend/src/hooks/useEvidenceImport.ts`
  - Polls evidence jobs until all jobs from a mixed-document confirmation have
    completed or failed.
  - Reports queued/validation as waiting for the worker, reports completion
    with indexed chunk count, and updates the card after all jobs finish.
- `frontend/src/styles/controls.css`
  - Adds the aligned evidence-review layout and action/loading styles.

## Apply on the company machine

From the extracted archive, copy the `frontend/` directory over the matching
paths in `/home/coder/projects/cs-innovation`. Review the diff first if the
company frontend has changed independently:

```bash
cd /home/coder/projects/cs-innovation
git diff -- frontend/src/components/import/EvidenceImportPanel.tsx frontend/src/hooks/useEvidenceImport.ts frontend/src/styles/controls.css
```

Then copy/merge the three files and verify the frontend:

```bash
cd /home/coder/projects/cs-innovation/frontend
npm run build
```

Rebuild the application services using the company machine's existing Compose
configuration. This preserves named volumes; do **not** append `-v` and do not
prune volumes:

```bash
cd /home/coder/projects/cs-innovation
docker compose up -d --build --force-recreate
docker compose ps
docker compose logs -f --tail=100 backend memory-worker frontend
```

If the installation uses the `podman compose` spelling directly, use that
instead of `docker compose`; do not mix commands within one deployment.

## Operational note

`ERRO[0000] Waiting for container to exit: cannot read events with the "none"
backend` is emitted by Podman/Compose event handling, not by the FastAPI app or
memory pipeline. A job that remains `queued` at `validation` means the
`memory-worker` has not claimed it. Check that `memory-worker` is running and
inspect its logs; a job progressing through normalization, embedding, and
indexing is being processed.

This overlay is provider-neutral and does not change Qwen, GPT-OSS, MXBai,
certificate, Postgres, Neo4j, memory-worker, or evidence-volume configuration.
