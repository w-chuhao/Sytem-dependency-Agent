# Company Docling progress and handover — 2026-10-09

## Current compiled handoff — Docling R9

The user discovered that earlier files were copied into the wrong folder and
explicitly requested a FULL compiled package of all today's Docling changes.
`company_docling_full_latest_r9_2026-10-09.zip` and its loose folder contain
50 latest production paths: all R6 app/frontend/backend/schema/runtime/Neo4j
files plus R7 SQL context and R8 retained-volume corrections. No earlier Docling
ZIP must be copied first. This is an overlay onto the correct existing company
app, not a complete repository or confirmation of deployment.

The R8 operating behavior is unchanged: one Compose file, temporary host Docling,
same four retained volumes, explicit --clear-databases for app records/graph,
uploads and passwords retained, and no volume-deleting --reset-project option.
README starts with verifying the actual checkout path before copying; private
env files, company Dockerfiles/manifests and certificates remain prerequisites.
No tests, JSON transport filenames, credentials, model weights or installed
dependencies are bundled. Original SQL Dockerfile remains unrecovered.

The latest request overrides the preceding NEW FILES ONLY preference for this
one compilation. Future transfer scope should follow the user's then-current
request. R1–R8 artifacts remain preserved. Exact 50-path revision union, current
source agreement, provider-neutral scan, frontend overlay typecheck/build and
archive hashes are locally verified; unchanged R8's 21 mocked tests/six Linux
cluster cases carry forward. Company copy/build/clearing/migration remains pending.


## Current progress — October 9, 2026

The operating behavior was finalized in **Docling R8**; its six-file additive
transfer required R6 app source plus R7 SQL context. The current **R9 cumulative
compilation** includes all of these files and does not require copying prior ZIPs. R6 is the cumulative app
baseline; its volume-deleting reset is superseded, and must not be run.

The user plans to manually remove project containers/images to free space, keep
all four named volumes and the existing database credentials, then rebuild and
clear application SQL records and the Neo4j graph. This has **not been reported
executed**. Uploaded files remain; clearing SQL makes old files unreferenced.
No volume deletion, replacement-volume creation or automatic re-ingestion is
part of the current setup. The original SQL Dockerfile was not recovered; the
R7/R8 replacement and its company Nexus image availability remain unverified live.

Docling is a host process under `/tmp`, accessed at `127.0.0.1:5001`; it is not
a Compose container. One combined `compose.yaml` owns the six app/database/worker
services. `compose.docling.yaml` is superseded. Restoring Docling after `/tmp`
loss is separate from rebuilding images or explicitly clearing database records.

Confirmed on company Coder: the earlier Torch/Docling diagnostic converts
MD/HTML/DOCX, and the user reports the extensionless `../api/aiApi` import works.
Locally: 21 mocked setup/clearing/deployment tests, six Linux existing-cluster
checks, Compose contracts and R8 ZIP hashes pass. Earlier frontend builds/tests
and basic conversion checks are recorded below. Company R8 copying, image build,
store/password checks, clearing, migrations and end-to-end ingestion are pending;
PDF/OCR remains unverified and requires approved weights.

## Current handoff and next action

- Latest additive ZIP: `company-context/transfers/company_docling_retained_volumes_r8_2026-10-09.zip`.
- Its loose folder contains `COPY_TO_REPO`, README, FILES_TO_COPY and SHA256SUMS.
- Separate README: `company-context/transfers/company_docling_retained_volumes_r8_README.md`.
- Replace only `compose.yaml`, `scripts/company/docling_runtime/setup.py`,
  `scripts/company/docling_runtime/database_clear.py`, `infra/sql/Dockerfile`,
  `infra/sql/postgres-entrypoint.sh` and `infra/sql/.dockerignore`.
- From the actual company repository root (the screenshot showed `~/projects/systems`),
  run `bash scripts/company/fresh-setup.sh --check`, then the explicit
  `bash scripts/company/fresh-setup.sh --clear-databases` after manual container/image
  removal with volumes retained. Do not infer completion from the prepared ZIP.
- Existing Postgres data is probed read-only through a second mount of the SAME
  volume at `/company-postgres-store`; pgdata/data/root layouts are supported.
  Missing, ambiguous or non-PG16 clusters stop setup. Original data in another
  or anonymous volume must be located; do not delete it assuming it is unused.
- Stored passwords remain authoritative. SQL/Neo4j clearing is not atomic and
  has no automatic backup; private retry state resumes incomplete clearing and
  skips completed clearing during later setup retries. Category seeds/schema,
  users, graph definitions, uploads and exact volume identities remain.
- Later frontend/backend changes use normal single-file Compose; backend changes
  recreate backend, memory-worker and evidence-worker together. `/tmp` recovery
  uses `bash scripts/company/docling-runtime.sh start`, with Compose up if needed.
- Earlier incremental preference: simple README and NEW/CHANGED FILES ONLY.
  The user now explicitly requests the R9 full compilation after wrong-folder
  copies; this does not automatically authorize unrelated future full bundles.
  No tests, JSON transport filenames, secrets, weights or installed packages in ZIPs.

## Historical R4 follow-up: missing frontend API dependency

The user reported that `useEvidenceImport.ts` could not import `getMemoryJob`
from `../api/aiApi.js` on the company machine. The company snapshot already
exports that helper, and its backend already exposes the memory-job status
endpoint. R3 omitted aiApi.ts from the transfer, so validation against the
complete snapshot masked the missing dependency on older live source.

The cumulative R4 package preserves R3's 34 production files and adds
`frontend/src/api/aiApi.ts`. R3 and earlier transfers remain unchanged. The
repair does not alter runtime code, schemas or data. The README provides a
single-file copy/merge plus frontend-only rebuild option for an existing R3
checkout, alongside the original short full-package deployment instructions.
R4 originally retained the .js suffix; the live user later fixed module resolution
with an extensionless import, carried forward from R5.

Verification first removed the existing helper in an isolated frontend and
applied the R3 frontend overlay, reproducing the missing-export error. Applying
the actual R4 overlay then passes typecheck, production build and all 12 tests.
The R4 ZIP contains 35 production paths with updated checksums and no JSON
transport filenames, tests, secrets, weights or private data. No live company
checkout was accessed or deployed.

The R3 implementation and R4 handoff below are historical. Former handoff:
`company-context/transfers/company_docling_temporary_full_r4_2026-10-09.zip`.

The user requested the full final transfer after reviewing the temporary-runtime
plan, with simple instructions: copy all the files into the company repository
first, then review/edit there. This explicitly supersedes the skill's default
staging/diff/copy procedure for this package.

## Deliverable

- ZIP: `company-context/transfers/company_docling_temporary_full_r3_2026-10-09.zip`.
- Matching loose folder with a short README, PACKAGE_NOTES.md, FILES_TO_COPY.txt,
  SHA256SUMS.txt and `COPY_TO_REPO/` containing 34 production paths.
- Copy the contents of `COPY_TO_REPO/` into the existing company checkout.
- Run `bash scripts/company/docling-deploy.sh` from that checkout.

This is cumulative for production Docling R1/R2, not a fresh full-repository
bootstrap. Both historical ZIPs were checked against their loose folders and
all 31 listed revision file occurrences were compared with the company snapshot.
R1/R2 archives remain unchanged. The package notes retain their existing company
baseline prerequisites and explain five excluded, superseded deployment files.
No tests, secrets, private data, dependencies, weights or JSON filenames are carried.

## Implementation

The existing persistent API/evidence worker uses the saved-artifact preparation
contract through an authenticated HTTP adapter bound to `127.0.0.1:5001` on the
Coder host. The API and both workers share the normal backend image; the new
Compose override contains no Docling worker-image build or model bind mount.
The existing main Compose, Dockerfiles, model clients and private .env stay intact.

`scripts/company/docling-runtime.sh` supports start, status, smoke, stop, rebuild
and explicit models provisioning from an approved directory. Libraries, scratch,
models and caches use a private `/tmp/cs-innovation-docling-<UID>` directory.
Rebuild retains the previous disposable folder instead of recursively deleting it.
Private API-key configuration and dependency/model records live in the persistent,
Git-ignored `.runtime-records/` beside the launcher modules.

The installer preserves the diagnostic trial's requested Docling 2.92.0/Torch
2.13.0/torchvision 0.28.0 direction, accepts GPU-enabled distributions, and forces
CPU execution. It captures Nexus index/CA/client-certificate/proxy settings before
removing inherited trusted-host and disabling pip config for that child only.
It records actual installed versions and a transitive version lock on first setup;
later reconstruction verifies the lock. No company inventory has been fabricated.

The adapter enforces upload/page limits, serial conversion, a bounded child timeout,
authentication, and rejection of incomplete results. Dependency and model probes
are tracked children so shutdown also stops startup probes. It distinguishes process,
basic-format and model readiness, and saves actual runtime provenance in artifacts.
Its network guard is application-level, not an OS sandbox. Model downloads never
occur during conversion. Basic MD/HTML/DOCX HTTP checks precede readiness.

The deployment helper checks exact live volume names, starts the converter, builds
only normal app images, checks pending evidence jobs and backup capacity, stops
app consumers, backs up Postgres, applies the existing additive R1 migration,
recreates consumers, and verifies worker reachability/image/volume contracts.
No data cleanup, graphroot relocation, fresh schema bootstrap or re-ingestion runs.
The small persistent home may still block ordinary image builds or database backup.

## Verification and limitations

- 81 focused backend tests passed across the unit and actual-conversion runs.
  This includes actual offline MD/Markdown/HTML/HTM/DOCX/PPTX conversions and
  MD/HTML/DOCX through the new HTTP boundary, plus retained review/selected-section,
  memory, artifact reuse, retry/failure and authentication/timeout contracts.
- Real conversion used local Windows Docling 2.92.0 and Torch 2.9.1+cpu, not the
  company Linux package distribution. Cold redirected bytecode caches needed the
  production 600-second bound rather than a 120-second local test allowance.
- A WSL Ubuntu Python 3.12 lifecycle harness passed real PID/signal/flock/port
  behavior, reuse, restart and reconstruction, using a synthetic conversion child
  instead of installing the company dependencies. It caught and verified a fix
  for Linux TIME_WAIT causing a false port-conflict report on restart.
- 12 frontend tests and the TypeScript/Vite production build passed. Vite reported
  the existing large-bundle advisory. No browser interaction check was performed.
- Merged Compose validated with placeholder settings: shared backend image, HTTP
  mode, memory-only worker and all four exact external volumes are retained.
- Shell/Python syntax and archive checksums/members were verified; no forbidden
  provider-specific app clients/dependencies were found.

This is prepared source, not a confirmed company rollout. Live Nexus installation
of the new launcher, actual Podman Compose 1.0.6 deployment, database migration,
company upload-to-cited-answer flow, PDF/image OCR, and model restoration remain
unverified. The user's earlier successful diagnostic trial confirms basic Docling
on company Coder, not this new production integration. PDF/images fail clearly
without weights; no platform-team dependency was added for basic formats.


## Low-space deployment follow-up — R5

October 9 Docling R5: the current cumulative transfer is
`company_docling_temporary_full_r5_2026-10-09.zip` (36 production paths).
For the user's full persistent store, copy its files into the existing checkout
and run `bash scripts/company/docling-deploy.sh --reclaim-app-images` there.
This explicitly takes the app offline, records and removes only current app
containers/images, retains database containers/images and all named volumes,
backs up Postgres, builds replacements and applies the additive migration.
Interrupted cleanup resumes with the same command. Old app images are unavailable
for rollback, and data, backup and replacement images still need to fit.
`bash scripts/company/compose.sh ...` supplies both configuration files for future
operations. The hook now uses the extensionless API import confirmed by the user.
Ten mocked deployment checks cover deletion scope, database protection, unrelated
image users, volume mismatch, interrupted cleanup, backups and operation order.
Frontend typecheck/build, shell syntax and ZIP checksums are locally verified.
Live company deployment remains unverified. R1-R4 artifacts are preserved.

The user explicitly reported no space for building replacements alongside
old application images. This revision changes application image ordering;
it does not authorize database deletion or blanket storage pruning.
Cleanup records and deployment locks remain Git-ignored runtime files.


## Historical R6 fresh installation — reset superseded by R8

October 9 Docling R6 was the cumulative baseline; apply R8 before using setup:
`company_docling_temporary_full_r6_2026-10-09.zip` and matching loose folder,
with 44 production paths. It incorporates R1–R5 except the separate Docling
Compose override, whose worker/environment changes are now in compose.yaml.
Copy the production files into the existing company repository; retain private
configuration, certificates, Dockerfiles and the whole live infra/sql directory.
That SQL build context is absent from the reference and is not fabricated here.

fresh-setup.sh --check is read-only. The explicit --reset-project option removes
only this project's six containers, captured image IDs and four exact volumes,
destroying the project graph/memory/session/upload data without an automatic
backup. It refuses unexpected mounts and unrelated image/volume users. It then
builds the images, bootstraps fresh Neo4j interactively, applies complete memory
and evidence schemas followed by the Docling migration, and starts/checks the app.
Setup progress permits retrying unfinished initialization without another reset.
Existing company Neo4j bootstrap files and two complete SQL schemas are included
because fresh volumes cannot use only the upgrade helper.

Ordinary frontend/backend updates now use docker compose with compose.yaml alone.
Restoring /tmp uses docling-runtime.sh start, then compose up if containers need
starting; it does not reset volumes. The converter remains a host process.
The existing low-space app deployment helper also uses the single Compose file.
README gives replacement paths, retained prerequisites, reset/install, code
updates, restart recovery and limitations. A separate README copy is beside the ZIP.
Seventeen mocked deployment/setup tests, single-file Compose config, Python/shell
syntax and archive hashes pass locally. Application source is unchanged from R5;
its frontend and conversion validation carries forward. No live company reset,
Nexus installation, image build, Neo4j password bootstrap or SQL execution occurred.
R1–R5 historical artifacts remain unchanged.


## Missing SQL directory reconstruction — R7

October 9 Docling SQL recovery R7:
`company_docling_sql_recovery_r7_2026-10-09.zip` and matching loose folder provide
an additive four-file SQL build context requiring the R6 single-Compose setup.
The original SQL Dockerfile was not recovered. This is a fresh-install replacement
using the company Nexus proxy for pgvector 0.8.7/PostgreSQL 16 bookworm, company
port 5434 and PGDATA=/var/lib/postgresql/pgdata under the exact existing parent
volume mount. It avoids active data in the upstream image's anonymous /data volume.
The image inherits the upstream initialization entrypoint. Full application schema
initialization remains owned by R6's three ordered SQL scripts.

Files: infra/sql/Dockerfile, postgres.env.example, .dockerignore and .gitignore.
The user creates private postgres.env and aligns its password with backend
POSTGRES_DSN (postgres/postgres at 127.0.0.1:5434). Credentials are not packaged;
the build context excludes all files except the Dockerfile and ignore file.
README recommends checking/building Postgres through Nexus before a destructive
reset. This is not a migration for existing populated stores: changed PGDATA could
select an empty store. No Compose or application source changes are needed.

Archive members/hashes and configuration/file contracts are verified locally.
Upstream pgvector supported tags and PostgreSQL 16 entrypoint/data-volume behavior
were checked in primary source docs. Company Nexus tag availability, actual image
build and live database/schema startup remain unverified. R1–R6 artifacts retained.


## Retained-volume reset correction — R8

October 9 R8 corrects reset semantics at the user's explicit request.
The user will manually remove project containers/images, retains all four named
volumes and existing databases/credentials, and wants only application records
and the graph cleared. `company_docling_retained_volumes_r8_2026-10-09.zip` and
matching folder contain SIX changed/new production files only: compose.yaml,
docling_runtime/setup.py and database_clear.py, SQL Dockerfile/entrypoint/ignore.
Requires the existing R6 single-Compose setup and R7 SQL folder. No unchanged
prior production files, tests, JSON transport files, credentials or data bundled.

The replaced setup has no volume-deletion or creation path and rejects the old
--reset-project flag. It requires all four existing named volumes, rebuilds
images, probes both retained database stores read-only before starting them,
then optionally clears records with --clear-databases while app consumers are
offline. It retains upload files and category seeds; SQL truncates only known
app tables using RESTRICT rather than cascading into unrelated tables. Neo4j
deletes graph nodes/relationships in bounded batches and preserves definitions.
Credentials are read from existing backend settings, never passed as argv text.
Graph authentication is checked before SQL clearing commits. Clearing across
the two stores is non-atomic; progress records resume incomplete clearing and
skip it after completion during later setup retries. No automatic backup runs.

The R7 fresh-only PGDATA could choose a different store on an existing volume.
R8 adds an alternate mount of the SAME Postgres volume at /company-postgres-store
and an entrypoint detecting its existing pgdata/data/root cluster. This bypasses
the upstream image's nested anonymous-volume mount. Missing, multiple or non-PG16
clusters fail instead of being silently replaced. No files/directories are moved.
If original data lived in an anonymous/other volume, it must be located separately;
no data recovery or volume substitution is assumed. Existing passwords remain.

README now covers the six replacements, manual cleanup retaining volumes, explicit
clearing, retries, ordinary one-Compose updates and temporary converter restoration.
It explains unreferenced uploads retained and Neo4j store space retained for reuse.
Twenty-one mocked setup/clearing/deployment tests passed. Compose retained-volume
mapping, six Linux cluster detection cases, syntax and archive hashes are verified.
No real company clearing/build/migration occurred. Historical R1–R7 artifacts
are preserved; R6's old volume-delete reset workflow is superseded by R8.
