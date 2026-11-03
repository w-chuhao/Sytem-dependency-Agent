# Company Docling direct Python conversion — R2

Prepared 2026-10-08. This is an additive nine-file update requiring Docling R1
source changes and R1's documented company baseline. It is not cumulative.
R1's queued preparation, saved artifacts, confirmation, frontend and migration
remain required. R2 replaces the conversion transport with local Python execution.
No Docling Serve package, service image, endpoint or port is needed.

**If you have not applied R1:** stage both ZIPs outside your checkout, compare/copy
R1's FILES_TO_COPY.txt paths, then compare/copy R2's paths. Follow this R2 guide for
deployment. Do not pull/start the R1 Docling service or follow R1's service setup.
Keep compose.docling-local.yaml unused; the active command uses only compose.yaml
and compose.docling.yaml. You do not need to deploy R1 first.

## What changes and what you still need

The API saves an upload and queues preparation. The evidence worker calls Docling
2.92.0 locally in a separate Python process, then uses the existing saved-output,
review, confirmation, embedding and Postgres paths. Company text/embedding model
assignments stay in backend/.env. Your Qwen embeddings are not replaced.

PDF/images use CPU layout detection, TableFormer and EasyOCR. The default OCR
language is English. DOCX/PPTX/HTML/Markdown use format parsers; TXT and CSV/JSON
retain their existing paths. Optional VLM, picture description and code/formula
enrichment are disabled. Existing uploaded sources are not automatically reprocessed.

The derived evidence-worker image contains a separate /opt/docling environment.
The API and memory worker retain the shared backend image and its dependencies.
Models are mounted read-only from one persistent host directory; they are not
duplicated into the image or upload volume. A conversion process is stopped after
the configured timeout and exits after every job, releasing model memory. This
adds startup/model-loading cost to each conversion, appropriate for the serial trial.

Automatic model downloads and remote inference are disabled during conversion.
A Python network guard also rejects socket connections, including remote image
fetches. This is an application guard, not an OS network sandbox. Dependencies or
formats that require network access fail visibly. The worker still reaches your
company databases and configured text/embedding APIs outside that child process.

Two prerequisites remain company-specific:

1. Nexus must resolve the supplied requirements, including CPU torch 2.9.1+cpu and
   torchvision 0.24.1+cpu for Linux/Python 3.13. The screenshot proves availability
   of docling-slim 2.92.0 only. Do not substitute CUDA wheels to bypass a failure.
2. Approved layout/table/OCR weights must be supplied locally. Python wheels do
   not establish that these model files are present.

No model weights, credentials, certificates, private cases, dependencies or tests
are inside this source ZIP. We cannot verify the company Nexus or machine remotely.

## 1. Stage, compare and copy

Use Bash on the documented company Coder machine. Change the Downloads path if
your file upload tool uses another directory. The ZIP is transport only.

```bash
PACKAGE=company_docling_python_r2_2026-10-08
TRANSFER_DIR="$HOME/company-transfers/$PACKAGE"
TARGET_REPO=/home/coder/projects/cs-innovation
mkdir -p "$TRANSFER_DIR"
unzip "$HOME/Downloads/$PACKAGE.zip" -d "$TRANSFER_DIR"
python3 "$TRANSFER_DIR/PRE_DEPLOY_CHECK.py" "$TARGET_REPO"
```

Preflight requires the R1 source paths. If absent, first apply R1 files using its
external-staging comparison/copy steps, then return here. R2 requires the same
earlier evidence-classification R5, evidence-import R1-R3, evidence-memory R1-R4,
runtime filters through R15, persistent-volume R2 and initialized halfvec(2560)
schema as R1 (or verified equivalents). Evaluator R16/R17 and graph UI revisions
remain separate. R2 incorporates no full historical baseline.

```bash
cd "$TARGET_REPO"
git status --short
# Keep your existing trial branch, or create this after preserving existing work:
git switch -c codex/docling-python-r2
BACKUP_DIR="$HOME/company-backups/docling-python-r2-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR/source"
chmod 700 "$BACKUP_DIR"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
    install -D -m 0644 "$TARGET_REPO/$path" "$BACKUP_DIR/source/$path"
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Merge newer/conflicting live changes. Do not run the next copy loop over a file
you have manually merged. Preserve company Dockerfiles, Nexus pip configuration,
TLS trust, private environment files, the main Compose file and database volumes.

```bash
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python3 "$TRANSFER_DIR/PRE_DEPLOY_CHECK.py" "$TARGET_REPO" --installed
```

Use --installed --reviewed-merges only for intentional reviewed byte differences.
Missing contracts and provider-specific source still fail. A branch does not
isolate databases or named volumes.

## 2. Check disk, persistent mounts and dependency access

```bash
cd "$TARGET_REPO"
GRAPHROOT=$(podman info --format '{{.Store.GraphRoot}}')
findmnt -T "$GRAPHROOT"
df -h "$GRAPHROOT"
free -h
podman system df
for container in postgres neo4j backend memory-worker; do
  podman inspect "$container" --format '{{range .Mounts}}{{println .Name "->" .Destination}}{{end}}'
done
```

Retain the exact established volumes:
cs-innovation_htx-postgres-data, cs-innovation_htx-neo4j-data,
cs-innovation_htx-neo4j-logs and cs-innovation_evidence_uploads.
Stop if graphroot is under /tmp or a database is attached to an unexpected volume.
Do not create fresh empty replacements. The last reported ~1.1 GiB free space
would not provide adequate headroom. Dependencies/models and build intermediates
still need substantial space; replacing docker pull with pip does not remove it.

The new Dockerfile derives from localhost/system-dependency-backend:local and
inherits its company CA and pip configuration. Its installer requires an HTTPS
Nexus host under nexus.ngine.htd.gov.sg, rejects public extra indexes and rejects
trusted-host TLS bypasses. It prints no resolved credential-bearing URLs.
If your actual approved Nexus hostname or backend image tag differs, review and
adapt docling_install.py / the Dockerfile base argument before building.

The build will identify unavailable dependency versions. Ask the Nexus owner to
mirror the missing compatible wheels; keep TLS enabled. The CPU torch/torchvision
pair is pinned together. Do not change just one package or switch to the default
Linux CUDA distribution. The supplied standard Docling bundle includes format
dependencies needed by eager imports; the app's upload allowlist remains unchanged.

## 3. Provision models through an approved route

Ask the platform/model owner for Docling 2.92.0 layout and TableFormer artifacts
plus EasyOCR English weights. Preserve the Docling artifact directory layout,
including its EasyOcr subdirectory. These are separate from Qwen embeddings.

If an approved provisioning machine can access upstream model artifacts, use
the same pinned Python dependency environment and the transfer-only helper:

```bash
# Run only on the approved model-provisioning machine, in its pinned environment.
python PREPARE_MODELS.py /approved/export/docling-2.92.0-en \
  --languages en --allow-upstream-downloads
```

This is the only included helper that deliberately downloads models. It fetches
layout, TableFormer and the selected EasyOCR language weights, then writes a file
hash manifest. It does not receive documents. Do not run it on a restricted company
machine without an approved outbound route. If the company provides mirrored
model files instead, use those and perform the offline readiness check in step 5.

Transfer the resulting directory through the approved route to persistent storage,
for example /home/coder/model-artifacts/docling-2.92.0-en. Keep directory structure
and make it readable/traversable by the container's appuser. Do not copy weights
into the source checkout or Git. Check free space before copying large files.

In the existing project-root .env add the actual absolute directory:

```dotenv
DOCLING_MODELS_DIR=/home/coder/model-artifacts/docling-2.92.0-en
```

This variable is for Compose interpolation. In the existing backend/.env add or
update (no duplicate keys):

```dotenv
EVIDENCE_CONVERSION_ENGINE=docling
DOCLING_BACKEND=python
DOCLING_PYTHON_VERSION=2.92.0
DOCLING_PYTHON_EXECUTABLE=/opt/docling/bin/python
DOCLING_ARTIFACTS_PATH=/opt/docling-models
DOCLING_OCR_LANGUAGES=["en"]
DOCLING_NUM_THREADS=2
DOCLING_MAX_PAGES=200
DOCLING_TIMEOUT_SECONDS=600
```

Existing DOCLING_URL/API_KEY/DOCLING_VERSION entries belong to R1's optional HTTP
backend and are unused by the Python path. Leave AI_*, Qwen dimensions, database,
upload and CA settings unchanged. Additional OCR languages require matching
EasyOCR weights and the same language list in the readiness check.

## 4. Build the shared backend, then the dedicated evidence worker

Use these two Compose files for every trial command; exclude compose.docling-local.yaml.
The company wrapper is Podman Compose 1.0.6. The commands avoid modern-only flags.

```bash
cd "$TARGET_REPO"
dc() { docker compose -f compose.yaml -f compose.docling.yaml "$@"; }
dc config >/dev/null
dc build --no-cache backend
dc build evidence-worker
```

Stop on a build failure. The old running containers can stay up while images build.
Building backend first ensures the worker derives from the current source and
company configuration. There is no database-image rebuild. The derived worker has
a different image ID from backend; this is expected in R2. It shares backend layers
but adds its own isolated Docling environment.

If R1's frontend changes have not yet been built:

```bash
dc build --no-cache frontend
```

R2 alone has no frontend changes and needs no frontend rebuild.

## 5. Verify actual model loading offline before changing services

Set the shell variable to the same actual path you put in project-root .env:

```bash
DOCLING_MODELS_DIR=/home/coder/model-artifacts/docling-2.92.0-en
test -d "$DOCLING_MODELS_DIR/EasyOcr"
podman run --rm --network none \
  -v "$DOCLING_MODELS_DIR:/opt/docling-models:ro" \
  localhost/system-dependency-evidence-worker:docling-r2 \
  /opt/docling/bin/python /app/app/services/evidence/conversion/runtime_check.py
```

The runtime check loads the CPU layout, table and OCR pipelines with container
networking disabled. Do not proceed until it passes. For a real scanned PDF/image
test, mount a small approved sample directory read-only and pass --file:

```bash
SAMPLE_DIR=/home/coder/docling-smoke-samples
podman run --rm --network none \
  -v "$DOCLING_MODELS_DIR:/opt/docling-models:ro" \
  -v "$SAMPLE_DIR:/samples:ro" \
  localhost/system-dependency-evidence-worker:docling-r2 \
  /opt/docling/bin/python /app/app/services/evidence/conversion/runtime_check.py \
  --file /samples/scanned-report.pdf
```

This reports completion and text-item count; it does not print document contents or
write to Postgres. Inspect extraction quality in the later application trial. If it
reports a dependency/model failure, obtain the missing files rather than enabling
runtime downloads. Permission failures require correcting read access to the
approved model directory; do not grant broad permissions to database volumes.

## 6. Apply R1's migration if needed, then recreate consumers

Drain existing preparation/indexing work before switching workers. If this is the
first Docling rollout, apply the R1 incremental migration before starting the new
code. R2 introduces no additional database migration.

```bash
dc stop backend memory-worker
if podman container exists evidence-worker; then podman stop evidence-worker; fi
umask 077
podman exec postgres pg_dump -p 5434 -U postgres -d postgres -Fc > "$BACKUP_DIR/before-docling.dump"
test -s "$BACKUP_DIR/before-docling.dump"
```

Verify pg_dump succeeded and the backup has room on persistent storage. On the
first rollout (or to reapply its idempotent SQL after review):

```bash
podman exec -i postgres psql -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 < backend/migrations/20261008_docling_preparation.sql
```

Stop on SQL failure. Do not run fresh-database schemas over an existing installation.

```bash
dc up -d --force-recreate --no-deps backend memory-worker evidence-worker
# Only when the R1 frontend image was rebuilt:
dc up -d --force-recreate --no-deps frontend
curl --fail http://127.0.0.1:8000/health
curl --fail http://127.0.0.1:8000/api/evidence/formats
podman inspect memory-worker --format '{{.Config.Cmd}}'
podman inspect evidence-worker --format '{{.Config.Image}} {{.Config.Cmd}}'
podman inspect evidence-worker --format '{{range .Mounts}}{{println .Name .Source "->" .Destination}}{{end}}'
podman logs --tail 80 evidence-worker
```

Memory-worker must use --memory-only. Evidence-worker must use the dedicated R2
image, the existing upload volume and the read-only model mount. If an R1 docling
container exists, stop it after the switch (`podman stop docling`); R2 doesn't use
it. Do not delete its image until any needed rollback is resolved.

## 7. Trial and rollback

Upload new representative files. Check queued preview, explicit confirmation,
index completion and cited answers. Include a scanned PDF/image, a table, PPTX and
mixed DOCX. Verify excluded sections stay excluded and selected child sources can
still generate one memory draft with correct system IDs/references. Re-uploading
identical bytes reuses the old source and cannot measure the new extraction.

For a lightweight fallback, set EVIDENCE_CONVERSION_ENGINE=native, then recreate
backend, memory-worker and evidence-worker. New uploads use the native PDF/DOCX/TXT
and CSV/JSON paths; saved converted sources retain their artifacts and retrieval.
Existing preparation jobs still require conversion, so resolve/drain those before
removing the Docling runtime. Keep the additive SQL and data volumes.

For source rollback to R1, restore the reviewed R1 files and shared-worker Compose
definition and explicitly configure a working HTTP service before using Docling
again. Do not merely switch branches while containers still run old code. Normal
targeted recreation replaces containers; old images/cache can remain. Inspect
`podman system df` and remove only verified unused image IDs without force after
successful verification. Do not prune volumes, reset Podman or use /tmp graphroot.

## Exact contents and verification

Production paths (also in FILES_TO_COPY.txt):

- backend/app/core/config.py
- backend/app/services/evidence/conversion/preparation.py
- backend/app/services/evidence/conversion/local.py
- backend/app/services/evidence/conversion/local_runner.py
- backend/app/services/evidence/conversion/runtime_check.py
- backend/Dockerfile.evidence-worker
- backend/requirements-docling.txt
- backend/docling_install.py
- compose.docling.yaml

Transfer-only files: README.md, FILES_TO_COPY.txt, BASELINE.json,
PREREQUISITES.json, PRE_DEPLOY_CHECK.py, PREPARE_MODELS.py, MANIFEST.json and
SHA256SUMS.txt. These stay in staging; tests remain in company_code/backend/tests.
R1 is preserved unchanged. No main Dockerfile/Compose replacement or private data
is included.

Local verification: 79 backend tests passed, including six real offline conversions
for DOCX, PPTX, HTML/HTM and MD/Markdown, plus hard timeout, credential exclusion,
network denial, artifact reuse, explicit confirmation and company memory behavior.
Real conversion checks used pinned Docling 2.92.0/core 2.73.0 with available Windows
dependencies; they do not validate a clean Linux image build. R2 preflight passed
against an R1 snapshot and the installed R2 snapshot. Merged Compose validated
with placeholder configuration. R1's frontend checks remain applicable; R2 has no
frontend changes. No model download, actual PDF/image OCR, company Nexus build,
Podman deployment or database migration was performed. Complete the offline
model-loading and representative-file checks above on the company machine.

Pinned upstream references: [Docling 2.92.0 dependencies](https://github.com/docling-project/docling/blob/v2.92.0/pyproject.toml),
[Python converter](https://github.com/docling-project/docling/blob/v2.92.0/docling/document_converter.py)
and [model provisioning](https://github.com/docling-project/docling/blob/v2.92.0/docling/utils/model_downloader.py).
