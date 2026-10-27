# Scope and verification

This is production Docling R5, cumulative for Docling R1 through R4. The standalone
smoke-kit R1/R2 is a separate family; its tested dependency pins inform this runtime.
No previous Docling deployment is needed. All current files from R1/R2 that this
runtime needs are in COPY_TO_REPO. Exact production contents: FILES_TO_COPY.txt.

R1 files are carried forward together for queued preparation, saved artifacts,
normalization, review/confirmation, retrieval filters, memory reuse and the migration.
R2 local.py/local_runner.py remain because preparation imports the optional Python
adapter and the new HTTP service uses its offline conversion implementation.
R3 replaces the old worker-image build, installer, CPU-wheel-only requirements,
runtime_check.py and compose.docling-local.yaml. Those five obsolete files are
intentionally not copied or used. Older copies already in a checkout may remain
unused; do not follow their R1/R2 deployment instructions.

The existing app baseline remains required: evidence-first/classification R5
(including its R1-R4 lineage); evidence-import UI R1-R3; evidence-memory R1-R4;
evidence-RAG runtime through R15 (R5-R14 lineage); persistent-volume R2 (superseding
R1); initialized Qwen3 halfvec(2560) schemas (schema R1 or equivalent); and the
existing matched provider-neutral model client/settings. Verified equivalent merged
code is fine. R16/R17 evaluator-only files and unrelated graph/agent revisions are
not needed for conversion and are not changed. This is not a full repository backup.

The helper uses the documented company container names, localhost shared backend
image, host networking, and Postgres port 5434/user postgres/database postgres.
If those differ on your live checkout, adjust scripts/company/docling_runtime/deploy.py
and compose.docling.yaml after copying. No live company checkout was available here.
Preserve private settings, current AI model assignments and all four existing volumes.

Dependencies install through the configured HTTPS company Nexus. The known
trusted-host workaround is process-local; saved pip configuration is not edited.
Top-level pins match the reported successful company trial. The first successful
install captures actual Python/package versions and a transitive version lock;
later reconstruction checks that lock. Availability of all locked wheels is still
required. No Linux wheel inventory is invented from the local Windows environment.

The converter binds to loopback, requires a generated persistent API key, limits
uploads to 10 MB and 200 pages, runs one conversion at a time with a 600-second
child timeout, and disables conversion-time downloads and remote inference.
The Python socket guard is not an OS sandbox. MD/HTML/DOCX HTTP smoke checks run
before basic readiness; model readiness requires actual offline pipeline loading.
Model hashes/version/options are recorded in conversion provenance. Completed
artifacts remain persistent and reusable after the runtime disappears.

Failed jobs retain the existing bounded retry limit and visible failure status.
Abandoned processing jobs recover after the existing one-hour heartbeat threshold.
If retries are exhausted while the converter is absent, start it and retry the
upload through the UI. No old-source mass re-ingestion is performed.

No tests, JSON filenames, credentials, weights, installed packages, private cases,
reports, database dumps or data volumes are included. Tests remain under
company_code/backend/tests. SHA256SUMS.txt covers all other archive files; run
`sha256sum -c SHA256SUMS.txt` in the extracted package for an optional integrity check.

Verification: 81 focused backend tests passed across unit and actual-conversion
runs; 12 frontend tests and TypeScript/Vite build passed. Actual local Docling
2.92.0 conversion passed MD/Markdown/HTML/HTM/DOCX/PPTX and the new MD/HTML/DOCX
HTTP boundary. Local Torch was 2.9.1+cpu, not the company's 2.13.0 distribution.
A Linux/WSL lifecycle harness passed start/reuse/stop/restart/reconstruction,
persistent authentication, concurrent-launch locking and port conflicts using
a synthetic conversion child. Merged Compose, shell/Python syntax and ZIP
integrity were verified. No live company deployment or database migration ran.

Live Nexus installation of this new launcher, Linux process lifecycle/Podman 1.0.6,
database migration, full company application flow, PDF/image OCR and model recovery
remain company-machine checks. The user confirmed the earlier standalone Docling
2.92.0 Torch/MD/HTML/DOCX trial, not deployment of this new integration.

R4 repair: R3 copied useEvidenceImport.ts but omitted aiApi.ts. The company
snapshot already exported getMemoryJob; older live files did not. R4 carries
the matching API client as a tightly coupled dependency of memory-job polling.
No new endpoint, backend behavior, migration or runtime change is introduced.
R3 and R4 remain preserved as historical; use R5 for the complete handoff.

R4 validation: an isolated checkout without the helper reproduces TS2305 after
the R3 overlay. The R4 overlay restores the export and passes TypeScript checking,
the frontend production build and all 12 frontend tests. Archive members and
hashes are verified. Earlier backend/runtime checks are carried forward from R3;
no live company deployment was performed.


R5 adds explicit --reclaim-app-images deployment for the user's full persistent
store. It checks named volumes and unrelated image users, captures exact image
IDs in private restart records, stops/removes only captured application containers
without volume flags, then removes their exact images without force. Database
containers/images remain protected. Backup precedes build and migration in this
mode. Partial cleanup resumes from its record; a deployment lock prevents competing
script runs. The backup may be placed in another approved persistent directory
using --backup-dir PATH. No blanket prune, storage relocation or data reset occurs.
The normal deployment mode retains its build-before-stop behavior.

The new compose.sh wrapper supplies both Compose files for ordinary commands.
The hook uses the extensionless aiApi import confirmed working by the user.
Deployment tests use mocked Podman and verify deletion scope, protected volumes,
unrelated image users, interruption recovery, backup failure and operation order.
Frontend typecheck/build and archive checks are verified locally. No live company
deployment or storage-fit guarantee is provided; rebuilding needs room for the
new active images, existing data and backup even after old images are removed.
