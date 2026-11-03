# Company Docling — full R3 package

This combines the required Docling R1 + R2 files with the October 9 temporary-runtime
integration. You do not need to copy the old Docling ZIPs first. It goes into your
existing company app, not an empty repository.

## 1. Copy the files

Extract this ZIP. Save your current repository work, then copy **everything inside
`COPY_TO_REPO/`** into `/home/coder/projects/cs-innovation/`, merging the folders.
You can now review/edit the copied files in your repository as usual. Do not put
the `COPY_TO_REPO` folder itself inside the repository.

Your existing `.env`, company Dockerfiles, CA files and main `compose.yaml` are
not in the package. Keep them. The exact copied paths are in `FILES_TO_COPY.txt`.

## 2. Run one command

```bash
cd "$HOME/projects/cs-innovation"
bash scripts/company/docling-deploy.sh
```

This checks existing volumes, starts/reuses the temporary converter, builds the
normal backend/frontend, backs up Postgres, applies the additive R1 migration,
and recreates backend, both workers and frontend. Run while nobody is importing.
It stops on failure. Your live company Dockerfiles and Nexus setup remain in use.
Ordinary app builds and the database backup still need free persistent space;
the helper stops if space/builds fail rather than deleting data.

## 3. Try it

Upload a **new MD, HTML or DOCX**, review the preview, confirm ingestion, then ask
for an answer with a citation. Check mixed-document section selection and memory
drafts too. An identical old upload reuses its saved content.

PDF/scanned images need approved layout/table/EasyOCR weights and remain unavailable
until those are supplied. PPTX is supported but still needs a company sample check.

## Later

After a workspace restart or loss of `/tmp`, restore the converter with:

```bash
bash scripts/company/docling-runtime.sh start
```

Other operations: replace `start` with `status`, `smoke`, `stop`, or `rebuild`.
`rebuild` retains the previous temporary folder and reconstructs dependencies from
the saved lock. No database/upload files move. This is a manual launcher, not an
automatic Coder startup hook. For later Compose commands, keep both files:
`docker compose -f compose.yaml -f compose.docling.yaml ...`.

If approved model weights become available:

```bash
bash scripts/company/docling-runtime.sh models /actual/path/to/docling-models
```

This copies weights to `/tmp` and checks offline model loading. It does not download
weights; PDF/OCR quality still needs a representative scanned-document check.

Small private settings and dependency records stay in the Git-ignored
`scripts/company/docling_runtime/.runtime-records/`. Libraries, caches, models and
conversion scratch stay in `/tmp/cs-innovation-docling-<your UID>/`.

See `PACKAGE_NOTES.md` only for baseline details and verification limits.
