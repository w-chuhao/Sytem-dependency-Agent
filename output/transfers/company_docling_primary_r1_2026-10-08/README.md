# Company Docling primary-conversion trial — R1

Prepared 2026-10-08 from local v6 and the maintained company source snapshot.
This ZIP contains all production changes needed for this Docling trial on the
documented company baseline. It is an additive transfer, not a complete checkout
or a cumulative replacement for all historical transfers. Live deployment has
not been performed. The approved internal Docling image/service URL is pending;
the user will supply Nexus screenshots separately.

## What this adds

Docling becomes the primary converter for PDF, DOCX, PPTX, Markdown, HTML,
PNG and JPEG. TXT keeps lightweight text extraction; CSV/JSON retain their
structured event/metric ingestion. XLSX, audio and video are outside this trial.
The API advertises its formats, queues document preparation, and returns a
reviewable preview after conversion. Explicit confirmation still starts indexing.
Converted content is saved beside the original upload and reused for indexing
and memory drafts. PDF pages, slide numbers, headings and tables support citations.

Company multi-source memory drafts, subject-system IDs, source references,
classification repair, separate status messages, compact review and retrieval
filters are retained. OpenAI-compatible AI clients and their live model assignments
remain in place. The Docling HTTPS client honors the existing SSL_CERT_FILE CA.

Existing documents remain searchable. There is no mass re-ingestion or embedding
model change. Re-uploading identical bytes reuses the old source; it does not
reprocess it with Docling. Test with a new representative document. Controlled
in-place reprocessing of existing sources is a separate future change.

## Required company baseline

There is no earlier Docling R revision. Existing compatible company behavior must
already be present; do not blindly reapply old transfers to satisfy this list:

- Evidence-first/classification R5, incorporating routing/document-profile R1–R4.
- Evidence-import frontend R1/R2 and compact-review R3.
- Evidence-memory subject-systems and multi-source reuse R1–R4.
- Evidence-RAG precision/filter runtime through R15, including R8 controls.
  R6–R14 were reviewed as its lineage. R16/R17 evaluator work is preserved and
  may be used for comparison; evaluator-only revisions are not needed to convert.
- Persistent-volume R2, superseding R1, or equivalent host-network deployment
  with the exact external volume mappings below. No fresh-volume bootstrap here.
- Existing initialized Qwen3 halfvec(2560) schemas (fresh-schema R1 or equivalent).
  Apply only this package's incremental SQL to that initialized database.
- The existing matched provider-neutral AI client/settings pair. AI-agent
  orchestration is not replaced; preserve your deployed agent revisions.

These earlier behaviors are retained within changed files where applicable, but
the package does not include all earlier files. The document processor is carried
forward as a tightly coupled dependency: conversion calls its document-profile
helpers, which were missing from the company snapshot's processor. No unrelated
graph workspace or evaluator code is copied.

Dockerfiles, dependencies, the main compose.yaml, private environment files,
certificates, credentials, uploads, private evaluation cases and reports are
excluded. Tests remain in company_code/ for local verification and are not in
this ZIP. The two added Compose files merge with the existing company configuration.

## 1. Stage outside the live checkout

Run the following in Bash on the company Coder machine. Adjust the ZIP location
if your upload tool places it somewhere other than Downloads. Never extract it
into the live repository.

```bash
PACKAGE=company_docling_primary_r1_2026-10-08
STAGING_ROOT="$HOME/company-transfers"
TRANSFER_DIR="$STAGING_ROOT/$PACKAGE"
TARGET_REPO=/home/coder/projects/cs-innovation
mkdir -p "$TRANSFER_DIR"
unzip "$HOME/Downloads/$PACKAGE.zip" -d "$TRANSFER_DIR"
python3 "$TRANSFER_DIR/PRE_DEPLOY_CHECK.py" "$TARGET_REPO"
```

The read-only preflight checks package hashes, compares the pre-change company
snapshot, checks prerequisite contracts and scans active source/dependencies for
unsupported provider-specific code. A live difference requires review, not an
automatic overwrite. It does not load or print .env secrets.

## 2. Check storage and existing data mounts

```bash
cd "$TARGET_REPO"
podman info --format 'graphRoot={{.Store.GraphRoot}} volumePath={{.Store.VolumePath}}'
GRAPHROOT=$(podman info --format '{{.Store.GraphRoot}}')
findmnt -T "$GRAPHROOT"
df -h "$GRAPHROOT"
free -h
podman system df
podman ps -a --format '{{.Names}}  {{.Image}}  {{.Status}}'
for container in postgres neo4j backend memory-worker; do
  podman inspect "$container" --format '{{range .Mounts}}{{println .Name "->" .Destination}}{{end}}'
done
```

Expected persistent mounts:

| Volume | Container destination |
| --- | --- |
| cs-innovation_htx-postgres-data | postgres: /var/lib/postgresql |
| cs-innovation_htx-neo4j-data | neo4j: /data |
| cs-innovation_htx-neo4j-logs | neo4j: /logs |
| cs-innovation_evidence_uploads | backend and both workers: /app/data/evidence_uploads |

Stop if graphroot is under /tmp or mounts differ from the established live data.
Resolve storage attachment before deployment; do not create new empty volumes.
The last recorded home-disk check had only about 1.1 GiB free. Recheck now: that
is insufficient headroom for a local Docling image plus application rebuilds.
The CPU image and models consume several GB, and pulls/builds need temporary
space. Obtain the mirrored image's actual size and leave additional build/upload
headroom; a fixed free-space number is not a capacity guarantee. If space remains
tight, obtain an approved shared Docling endpoint or enlarge persistent storage.

## 3. Choose local CPU service or shared internal service

**Local CPU service:** ask Nexus/platform owners for an approved mirror of
`quay.io/docling-project/docling-serve-cpu:v1.36.0`, including its bundled models.
This upstream identifier is a reference for them, not a company pull command.
A Nexus browser page URL or PyPI wheel is not a runnable container image URL.
Do not guess a registry host/path from the Nexus UI; confirm its Docker pull
reference and the CPU image tag/digest. No public-registry fallback is configured.

Once the approved reference is known, add DOCLING_IMAGE to the existing project
root .env without replacing its other entries. Use the exact internal reference,
preferably a verified digest. Export the same value for the current shell:

```bash
read -r -p 'Approved internal Docling CPU image reference: ' DOCLING_IMAGE
export DOCLING_IMAGE
podman pull "$DOCLING_IMAGE"
podman run --rm --network none --entrypoint python "$DOCLING_IMAGE" -c 'import importlib.metadata as m, os; from pathlib import Path; assert m.version("docling-serve")=="1.36.0"; p=Path(os.environ.get("DOCLING_SERVE_ARTIFACTS_PATH", "/opt/app-root/src/.cache/docling/models")); assert p.is_dir() and any(p.iterdir()), "Bundled models missing"; print("Expected version and model directory present")'
```

This checks version and model presence; actual OCR must still pass the later smoke
test. Preserve TLS verification and existing registry trust/login configuration.
The local service binds only 127.0.0.1:5001, uses one conversion worker and two
threads, and runs with Hugging Face offline mode. It adds no duplicate model
volume. Before starting, check that port 5001 is available (`ss -ltn`).

Add these settings to the existing backend/.env (edit existing keys rather than
creating duplicates):

```dotenv
EVIDENCE_CONVERSION_ENGINE=docling
DOCLING_URL=http://127.0.0.1:5001
DOCLING_VERSION=1.36.0
DOCLING_TIMEOUT_SECONDS=600
DOCLING_API_KEY=
```

Keep all existing AI_*, database, CA and upload settings. Default limits are 10 MB
and 200 pages per document. Scanned documents can take minutes on CPU.

**Shared internal service:** skip the image pull and local service entirely. Set
DOCLING_URL to the approved endpoint and DOCLING_API_KEY if required. Verify
compatibility with this pinned API, including synchronous JSON conversion and a
600-second request window. Its TLS CA must be trusted by the backend image.
Use only compose.yaml plus compose.docling.yaml in the commands below. Do not
include compose.docling-local.yaml. No local image/model disk space is needed.

## 4. Compare files and create a source rollback point

```bash
cd "$TARGET_REPO"
git status --short
# Preserve existing work first; do not discard it to make this command succeed.
git switch -c codex/docling-trial-r1

while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

BACKUP_DIR="$HOME/company-backups/docling-r1-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR/source"
chmod 700 "$BACKUP_DIR"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    install -D -m 0644 "$TARGET_REPO/$path" "$BACKUP_DIR/source/$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

If preflight or diff finds newer/conflicting code, merge those files manually.
Pay particular attention to config.py, service.py and company frontend contracts.
The new worker assumes the shared image name is
localhost/system-dependency-backend:local, matching the documented live Compose.
If yours differs, change the override's image to exactly match your backend.
Preserve company-local Dockerfiles and Nexus configuration even if the snapshot
differs. A Git branch isolates source code, not databases or named volumes.

Only after comparisons are resolved, copy the listed paths (skip any file you
have manually merged; do not overwrite that merge with this loop):

```bash
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python3 "$TRANSFER_DIR/PRE_DEPLOY_CHECK.py" "$TARGET_REPO" --installed
```

For intentional, reviewed merges, use --installed --reviewed-merges. This only
allows reviewed byte differences; missing prerequisites and provider checks still
fail. The flag is not a substitute for reviewing the diff.

## 5. Select Compose files and build changed images

Use this shell function for **every subsequent trial Compose command**, including
future restarts. The company docker compose wrapper uses Podman Compose 1.0.6.
No profiles, --wait, service-specific ps -q or modern Compose-only options are used.

Local CPU mode:

```bash
cd "$TARGET_REPO"
dc() { docker compose -f compose.yaml -f compose.docling.yaml -f compose.docling-local.yaml "$@"; }
```

Shared-service mode, instead:

```bash
dc() { docker compose -f compose.yaml -f compose.docling.yaml "$@"; }
```

Check the merged configuration without writing interpolated secrets into a log:

```bash
dc config >/dev/null
dc build --no-cache backend frontend
```

This follows the established company rebuild procedure. Both workers share the
single rebuilt backend image; there is no worker build or Docling source build.
Do not rebuild Postgres or Neo4j. Dockerfiles and dependencies are not replaced.
The old application remains running while images build. Stop here if the build
fails; do not migrate or replace working containers with incomplete images.

Local mode only:

```bash
dc up -d --no-deps docling
podman logs --tail 60 docling
curl --fail http://127.0.0.1:5001/health
```

Model initialization may take several minutes; wait for a successful health
response. Missing offline models require the approved image to be corrected.
Do not disable offline/TLS safeguards merely to let it fetch public artifacts.

## 6. Pause ingestion, back up Postgres, apply the incremental migration

Finish existing ingestion/memory work first. The migration is additive but updates
constraints, so use a short maintenance window. Check queued/running evidence:

```bash
podman exec postgres psql -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 -c "SELECT status, count(*) FROM evidence_ingestion_jobs GROUP BY status;"
dc stop backend memory-worker
# On repeat deployments, stop the new worker too if it already exists.
if podman container exists evidence-worker; then podman stop evidence-worker; fi
umask 077
podman exec postgres pg_dump -p 5434 -U postgres -d postgres -Fc > "$BACKUP_DIR/before-docling.dump"
test -s "$BACKUP_DIR/before-docling.dump"
```

Check both pg_dump and test succeeded before proceeding. Use an approved backup
location with enough free space if the persistent home disk cannot hold it. Keep
this private backup on the company machine. No upload/Neo4j data is changed by SQL.

```bash
podman exec -i postgres psql -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 < backend/migrations/20261008_docling_preparation.sql
podman exec postgres psql -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 -c "SELECT slug FROM evidence_categories WHERE slug='general_document'; SELECT column_name, column_default FROM information_schema.columns WHERE table_name='evidence_ingestion_jobs' AND column_name='purpose';"
```

Expected: general_document and purpose with default indexing. This transaction
adds the preparing state and preparation/indexing job purpose; it does not delete
rows or rebuild vectors. Do not run the fresh-database bootstrap schemas.
If SQL fails, stop and resolve the reported schema mismatch before starting new code.

## 7. Recreate all consumers and verify

```bash
dc up -d --force-recreate --no-deps backend memory-worker evidence-worker frontend
podman ps -a --format '{{.Names}}  {{.Image}}  {{.Status}}'
curl --fail http://127.0.0.1:8000/health
curl --fail http://127.0.0.1:8000/api/evidence/formats
podman exec backend python -c 'from app.core.config import get_settings; from app.services.evidence.conversion.client import DoclingClient; s=get_settings(); print("converter:", s.evidence_conversion_engine, "API version:", s.docling_version)'
for container in backend memory-worker evidence-worker; do
  podman inspect "$container" --format '{{.Image}}'
  podman inspect "$container" --format '{{range .Mounts}}{{println .Name "->" .Destination}}{{end}}'
done
podman inspect memory-worker --format '{{.Config.Cmd}}'
podman logs --tail 80 evidence-worker
```

All three backend consumers must report the same image ID and the same upload
volume. The memory-worker command must contain --memory-only; evidence-worker now
owns evidence jobs and their heartbeat/recovery. Verify database mounts again as
in step 2. Keep the live frontend API proxy/build settings; open forwarded port
8080 and hard-refresh the browser.

Trial checks:

1. Upload a new scanned PDF or PNG. Preview should show queued/preparing and then
   become reviewable. A conversion failure must be visible, not silently indexed.
2. Confirm systems, ingest, and wait for completion. Ask a question with a known
   answer in that document and inspect the returned citation and source.
3. Upload a new mixed DOCX. Review and exclude a section, confirm, and verify only
   included sections are indexed. Generate one draft from both selected child
   sources, inspect subject systems/references, then explicitly promote if desired.
4. Try a table-bearing PDF or PPTX and check table contents/page or slide location.
5. Check an existing document, CSV import and graph chat still behave as expected.
6. Run your existing private RAG evaluator if desired. It remains unchanged; old
   sources still use their previous chunks, so they cannot measure new extraction.

Health and source checks do not establish extraction quality. Live OCR, actual
Nexus image availability, company gateway behavior and Postgres execution remain
company-machine verification steps.

## Disk use and later branch switches

Normal targeted --force-recreate replaces the selected containers. It does not
require deleting every container or data volume. Old image layers/build cache may
remain after rebuilds. Branch switching by itself does not update running images;
rebuild changed application images and recreate their consumers as above.

Inspect storage after a successful trial:

```bash
podman system df
podman images --filter dangling=true
podman ps -a --format '{{.ID}}  {{.Names}}  {{.Image}}'
```

If you choose to reclaim an obsolete image, record its exact ID, check whether any
container uses it, and remove only that image without force:

```bash
read -r -p 'Verified obsolete image ID: ' OLD_IMAGE_ID
podman ps -a --filter "ancestor=$OLD_IMAGE_ID"
# Only when the preceding command shows no container and rollback is not needed:
podman rmi "$OLD_IMAGE_ID"
```

Keep the previous application image until verification if rollback capacity
allows. Do not delete Postgres/Neo4j/upload volumes, prune volumes, reset Podman,
or move graphroot to /tmp. Cleanup cannot compensate for insufficient persistent
capacity for the active images plus data. A shared Docling endpoint is the lowest
local-disk option supported by this package.

## Disable the trial or recover

The simplest reversible fallback keeps this code and additive schema, changes
EVIDENCE_CONVERSION_ENGINE=native in backend/.env, and recreates backend,
memory-worker and evidence-worker using the chosen dc function. Finish conversion
jobs before stopping the local Docling service. New uploads then use PDF/DOCX/TXT
native extraction and existing CSV/JSON ingestion. Already saved converted sources
continue to use their artifacts for indexing/drafts and remain searchable.

For a full source rollback, first drain/resolve new preparation jobs, preserve
this trial's source and backups, stop its workers, restore the reviewed source
baseline or previous Git revision and rebuild/recreate the old application with
its original combined memory-worker command. Stop evidence-worker so two workers
do not compete. The additive database migration can remain; do not automatically
restore an old database dump over new work. Old code cannot process new-format
drafts/preparation jobs; keep the native-mode fallback above if those must remain
usable. A branch switch alone is not a complete runtime rollback.

## Package contents and verification

The exact production file list is FILES_TO_COPY.txt. Transfer-only files are this
README, FILES_TO_COPY.txt, BASELINE.json, MANIFEST.json, SHA256SUMS.txt and
PRE_DEPLOY_CHECK.py. They stay in staging. Only listed production paths are copied.
MANIFEST.json protects all other packaged files; SHA256SUMS.txt additionally
covers the manifest. Baseline hashes normalize line endings for company comparison.

Verified locally against the adapted company snapshot: 60 backend tests passed,
12 frontend tests passed, and the TypeScript/Vite production build passed. Three
stale company memory-test fixtures were first confirmed failing on the unchanged
snapshot, then corrected to the existing five-note/error-message contracts.
Preflight passed on original and adapted snapshots; merged Compose configuration
validated with placeholder settings; the migration and 28 repository SQL calls
parsed successfully. Actual Podman runtime remains untested.
Conversion tests use mocked HTTP; no live OCR, Nexus pull, company database
migration or Podman service startup has been performed.

Exact production paths:

- `backend/app/api/evidence_routes.py`
- `backend/app/core/config.py`
- `backend/app/evidence_worker.py`
- `backend/app/repositories/evidence_repository.py`
- `backend/app/services/ai_agent/tools/evidence_search.py`
- `backend/app/services/evidence/conversion/__init__.py`
- `backend/app/services/evidence/conversion/artifacts.py`
- `backend/app/services/evidence/conversion/client.py`
- `backend/app/services/evidence/conversion/formats.py`
- `backend/app/services/evidence/conversion/normalizer.py`
- `backend/app/services/evidence/conversion/preparation.py`
- `backend/app/services/evidence/document_processor.py`
- `backend/app/services/evidence/retrieval.py`
- `backend/app/services/evidence/service.py`
- `backend/app/services/memory/ingestion/worker.py`
- `backend/migrations/20261008_docling_preparation.sql`
- `compose.docling-local.yaml`
- `compose.docling.yaml`
- `frontend/src/api/evidenceApi.ts`
- `frontend/src/components/import/EvidenceImportPanel.tsx`
- `frontend/src/components/import/evidenceReviewModel.ts`
- `frontend/src/hooks/useEvidenceImport.ts`

Upstream configuration and bundled-model references:
[Docling Serve v1.36.0 configuration](https://github.com/docling-project/docling-serve/blob/v1.36.0/docs/configuration.md)
and [pinned Containerfile](https://github.com/docling-project/docling-serve/blob/v1.36.0/Containerfile).
