# Company Docling — full R5 package

Copy everything **inside `COPY_TO_REPO/`** into your existing repository,
merging the folders. Keep your current `.env`, Dockerfiles, CA files and
`compose.yaml`. This includes all previous Docling source changes.

From your repository root, run:

```bash
bash scripts/company/docling-deploy.sh --reclaim-app-images
```

Run while nobody is importing. The app goes offline while this frees its old
backend/frontend images and builds replacements. Postgres and Neo4j stay running;
their images, database volumes and uploaded files are retained. Postgres is backed
up after space is freed, before the additive SQL migration. No re-ingestion runs.
If it stops, fix the reported issue and rerun the same command to resume.
Old application images are removed, so they are unavailable for image rollback.
The remaining data, backup and new images still need to fit in persistent storage.

After deployment, try a new MD, HTML or DOCX upload, review it and confirm indexing.
PDF/OCR still needs approved model weights.

For future Compose operations, the wrapper includes both configuration files:

```bash
bash scripts/company/compose.sh ps
```

Replace `ps` with your usual Compose arguments. After a restart that loses `/tmp`,
also run `bash scripts/company/docling-runtime.sh start` to restore the converter.

Already copied R4? Only these four files changed:

- `scripts/company/docling-deploy.sh`
- `scripts/company/docling_runtime/deploy.py`
- `scripts/company/compose.sh` (new)
- `frontend/src/hooks/useEvidenceImport.ts` (extensionless API import)

Review any company edits when merging. `PACKAGE_NOTES.md` contains baseline and
verification details; no tests, dependencies, model weights or private data ship.
