# Coder environment and safe operations

## Evaluator report storage

Normal evaluator commands now use REPORT=- and host-shell redirection to
`backend/app/data/evaluation-reports/` in the Coder checkout. mkdir and redirection
create the folder/file in one command; no report is stored in the container.
Python diagnostic prints go to stderr, keeping the streamed JSON clean. The
workspace directory is Git-ignored. Empty REPORT still prints readable text;
an explicit REPORT path still refers to container storage as an optional mode.
See [operator commands](../../handover/quality/document-retrieval-evaluator.md).
No mounts, Dockerfiles or volume settings were changed.

## Repository takeover setup

The setup handbook assumes the incoming operator already has company access.
Start from the shared company checkout, check persistent/temporary capacity,
retain working private settings and volumes, then follow the ordered setup.
Existing CA trust is reused; configure it only if missing or changed. The
reference snapshot's generic Dockerfiles still do not reproduce live approved
company build inputs. See [takeover prerequisites](../../handover/setup-instructions/01-prerequisites-and-ca.md).

## Minimal configuration ownership

The maintained examples separate root Compose password/project inputs,
backend gateway/DSN choices, SQL password and optional public frontend API base.
Main company Compose supplies backend/worker Neo4j/OpenSearch connections and
loads manager-owned Docling runtime configuration after backend/.env. Do not
repeat those values merely because an older broad template did. The standalone
root postgres.env example belongs to docker-compose.database.yml, not the main
company deployment. [Examples and destinations](../../handover/environment-examples/README.md).
No live configuration or service was changed during this template cleanup.


## November 3 CI runner feasibility checks

The user reported `/usr/bin/podman` at version 4.9.3, Node at
`/home/coder/nodejs-v22.19.0/bin/node`, Python through
`/home/coder/pyenv/shims/python3`, and `x86_64` architecture. This establishes
available command paths, not a working GitLab Runner installation or Podman API
socket. Runner availability, GitLab permissions, approved Nexus runner/helper
images or binary sources, TLS trust, and workspace process persistence remain
unverified. Do not apply standard Docker socket installation commands unchanged.

## Local extraction and remote NGINe Coder editing

On November 3 the user clarified that company development runs in remote
NGINe Coder, not on the local company computer. ZIP files cannot be copied into
that environment. Extract each ZIP into a separate local folder first, then
copy/paste the extracted files or their full contents into the remote Coder
editor, preserving the listed relative paths. Create missing destination
directories as needed. Do not instruct ZIP upload or remote extraction.

For production changes, stage loose files outside the remote live checkout when
practical, compare the package's requested relative paths and merge newer live edits before
applying. Run builds, preflight and runtime checks inside Coder from the verified
checkout, not in the local extraction folder. Paste `.json.txt` transport contents
into the final `.json` path, and save shell/lock files with LF line endings.

For skill-only installation, copy only `.opencode/skills/<requested-name>/`
into the chosen Coder project. Keep a README locally if required commands/setup
are documented; do not require separate copy lists or checksum files. The
context hub/snapshot are not included and must already be available for
context-dependent work. No container rebuild is needed for installing a skill.
The earlier observed checkout `/home/coder/projects/cs-innovation` is a reference;
confirm the actual Coder project path before applying files. This clarification
does not establish a new deployment, model configuration or runtime acceptance.

## November 3 reconciled setup reference

The [refreshed company snapshot](../company_code/README.md) now includes the
applicable Docling R9/R10/R11, OpenSearch R22–R24, evidence changes through R32
and handover/operator R2. This section describes inspected source and setup
instructions; it does not establish the live company's installed versions or
successful recovery. Older sections below retain dated runtime evidence.

### Docling

- The company converter is a host Python HTTP process on `127.0.0.1:5001`,
  outside backend and Compose. Start through `scripts/company/docling-runtime.sh`.
- Dependencies, caches, models and process markers live under the disposable
  `/tmp/cs-innovation-docling-<uid>/` runtime. Small persistent records under
  `scripts/company/docling_runtime/.runtime-records/` retain generated private
  `runtime.env`, the dependency inventory/lock and model hashes. Preserve them
  when `/tmp` is lost; restore the runtime through its manager.
- Backend, memory-worker and evidence-worker load that generated environment.
  It selects HTTP Docling and carries its generated token; the example file is
  reference only and must not replace private runtime records. The Python
  backend default in config is not proof of the effective deployed HTTP setting.
- Transferred shell wrappers and requirements are normalized to LF in the
  refreshed snapshot. The November 2 CRLF fingerprint diagnosis remains valid;
  successful live converter recovery is still unverified.

Use the snapshot's [Docling setup and recovery chapter](../company_code/handover/setup-instructions/04-temporary-docling.md)
and [runtime manager](../company_code/scripts/company/docling_runtime/manager.py).

### OpenSearch and durable stores

- The [company Compose candidate](../company_code/compose.yaml) runs a separate
  single-node OpenSearch 3.6.0 service from company Nexus, with host networking,
  HTTPS on localhost:9200 and external `cs-innovation_opensearch-data` storage.
- All three backend-image consumers receive the OpenSearch endpoint/auth settings
  and read-only CA mount. The source CA is
  `scripts/company/opensearch_runtime/.runtime-records/root-ca.pem`; it must be
  a regular file and is separate from the company/Nexus CA. Keep TLS enabled.
- `evidence-chunks-v1` and `memory-chunks-v1` are rebuildable search projections.
  Postgres remains authoritative for evidence/memory records, validity and
  lifecycle; Neo4j remains authoritative for graph topology. Document search
  stays document-only; shared knowledge search combines documents and active
  memories with authoritative validation and Postgres fallback.
- The October 20 trace verified OpenSearch-backed document and memory retrieval
  for that request. Current index counts, worker projection health, effective
  mmap workaround, latest source rollout and end-to-end acceptance still require
  live checks. The prepared Compose does not enable `node.store.allow_mmap=false`;
  preserve and compare any live incident workaround rather than overwriting it.

Use the snapshot's [OpenSearch setup chapter](../company_code/handover/setup-instructions/05-opensearch.md)
and the [projection backfill runbook](../../docs/app/opensearch-trial.md#backfill-reingestion-and-postgres-repair).
Backfill is not document reconversion or a Postgres schema migration. Preserve
the named Postgres, Neo4j, uploads and OpenSearch volumes during recovery.

R31 [manual-copy commands](../../handover/code-changes.md#r31-manual-file-copy-update)
use staging outside the checkout. R31 adds no scripts, but existing Compose loads
scripts/company/docling_runtime/.runtime-records/runtime.env for backend and both
workers. Preserve those records, the host converter tooling and the OpenSearch CA.

## Host Docling: November 2 transfer formatting issue

Host `python3` was 3.12.11 through pyenv and matched the saved runtime. The
requirements mismatch was exactly CRLF versus LF, confirmed by both hashes;
Python activation and lock regeneration are not the repair for this incident.
Host wrappers run outside containers; backend refresh calls the host service.
See [safe repair commands](../../handover/setup-instructions/04-docling-installation-and-recovery.md#fix-windows-line-endings-without-changing-the-saved-dependency-lock)
and [observed evidence and pending checks](../archive/sessions/current-session-2026-11-02.md).

## Image rebuilds, container recreation and disk usage

Use the [three-command shortcut sheet](../../handover/shortcut-command.md) for
whole-application rebuilds, stored-document refresh and host Docling restart.
It retains stateful services/volumes, recreates each shared-image consumer
individually and keeps converter lifecycle separate from Compose.


Source copied into the backend image requires a build followed by recreation;
copying files into the checkout or restarting an existing container does not
replace its image. Backend and both workers share the image. In the documented
Podman Compose 1.0.6 environment, recreate each consumer separately:

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
```

A build creates/reuses image content and updates the target tag; container
recreation replaces the old container with one using the selected image. The
previous image can remain as untagged/dangling content or still be referenced
by another container/tag. Repeated builds can accumulate images and build cache.
`--no-cache` bypasses cached build steps; it does not delete previous images or
cache and is not a space-reclamation command. Deleting everything before each
build is not required. Actual disk use was not measured during the October 22
session, and no cleanup was performed or confirmed.

Inspect first:

```sh
podman system df
podman images
podman ps -a
```

After verifying the new application/worker containers, `podman image prune`
prompts to remove unused dangling images. It is a Podman-wide operation, not
limited to this project; inspect other workloads and retain rollback images
before using it. It does not delete images still used by containers or named
database/upload volumes, and it is not a promise to reclaim all build-cache
space. Do not escalate routine cleanup to image prune `-a`, volume pruning,
`down -v` or `podman system reset`. Named volumes and their underlying Podman
storage hold persistent databases/uploads and must be preserved.

See [October 22 handover](../archive/sessions/current-session-2026-10-22.md) for the R28 source
handoff and the separate, still-pending company smoke check.

## October 20 recovery and memory-mapped reads

Live OpenSearch 3.6.0/Lucene 10.4.0 logs showed `Operation not permitted` in
`MappedMemoryUtils.isLoaded0` during Lucene prefetch/search and segment merging.
The proposed restricted-runtime workaround is `- node.store.allow_mmap=false`
under the OpenSearch service's Compose environment, followed by recreation of
only that service with its volume retained. It selects ordinary file reads for
the default store; explicit `mmapfs`/`hybridfs` index settings need checking
before disabling mapping. The exact host restriction and effective setting have
not been verified. Do not describe this as a confirmed Podman seccomp diagnosis.

A subsequent connection-refused/503 trace was followed by a container up for
18 hours, a successful CA-verified authenticated root request, and a completed
chat search reporting OpenSearch for both documents and memories. No fallback
appeared in that final trace. Counts and worker projection health still need
separate checks. See [the October 20 handover](../archive/sessions/current-session-2026-10-20.md).
These runtime repairs do not themselves require reingestion or index renaming.

## October 19 live-log update

Later October 19 logs show an OpenSearch CA bind source that was a directory,
which made `/app/opensearch-root-ca.pem` a directory in backend and caused
`IsADirectoryError`. After correcting the file mount, both search indexes
returned 404; subsequent logs show `evidence-chunks-v1` being created, but
its count is still unknown. Do not treat index creation as completed projection.
The R23 memory-backfill import cycle is addressed by prepared R24; R24 also
adds the same OpenSearch connection settings and CA mount to `memory-worker`.
The live checkout has not been compared with the R24 Compose file. See the
[backfill runbook](../../docs/app/opensearch-trial.md#backfill-reingestion-and-postgres-repair)
before clearing data or reingesting.

The supplied OpenSearch logs show the single node reaching green. This confirms
that the process and shard allocation were working for the captured interval,
but it does not confirm application connectivity or evidence-index use. The
created `top_queries-*` index is not the application's configured
`evidence-chunks-v1` index. Verify the latter explicitly from backend using its
mounted CA and configured credentials, without printing the password.

The captured backend request also returned HTTP 200, superseding the earlier
single failed curl as evidence that backend later served a request. Its trace
used Neo4j resolution and Postgres/pgvector memory only. It provides no evidence
about the backend container's effective OpenSearch environment or CA mount.
Inspect non-secret settings inside both backend and evidence-worker, then use a
direct evidence search and evidence-index count for acceptance.

## October 16 OpenSearch deployment boundary

The current company candidate adds OpenSearch as its own service in the main
`compose.yaml`; it is not part of backend, memory-worker, or evidence-worker.
The image is
`public-docker-grp.nexus.ngine.htd.gov.sg/opensearchproject/opensearch:3.6.0`,
the persistent external volume is `cs-innovation_opensearch-data`, and the
service uses host networking like the rest of the stack. The user reports that
the OpenSearch image builds successfully, and later logs show the node reaching
green. Correct application CA use, the evidence index, completed projection,
and live OpenSearch-backed retrieval have not yet been demonstrated.

The root `.env` supplies `OPENSEARCH_INITIAL_ADMIN_PASSWORD` for Compose and
the OpenSearch container. Compose maps that same private value into backend and
evidence-worker as `OPENSEARCH_PASSWORD`. Retrieval selection and the stable
index name belong in private `backend/.env`:
`EVIDENCE_SEARCH_BACKEND=opensearch` (or `auto`) and
`OPENSEARCH_EVIDENCE_INDEX=evidence-chunks-v1`. Do not commit either password.
The public OpenSearch CA belongs at
`scripts/company/opensearch_runtime/.runtime-records/root-ca.pem`; Compose
mounts it read-only at `/app/opensearch-root-ca.pem`. This is separate from the
existing company/Nexus CA.

An `.env` change does not require an image build, but it does require container
recreation. With Podman Compose 1.0.6, recreate stateless consumers one at a
time and verify each result. If `--force-recreate --no-deps` only restarts the
old container, remove that named stateless container and run `up --no-deps`
for the service. Source changes still require one shared backend image build,
followed by recreation of backend, evidence-worker, and memory-worker.

The Coder home filesystem was reported at 9.8 GB total with 2.2 GB available.
Safe reclaim candidates included `/home/coder/.cache/pip` and the npm cache.
After a verified project rebuild, stopped project containers and dangling
images may be pruned narrowly. Never use image prune `-a`, volume prune,
`down -v`, or `podman system reset`; those can remove required data or reusable
images. Container age and an `Up` status show that a process started, not that
its health check, environment, or HTTP endpoint is working.

## October 12 confirmed PostgreSQL layout

The live retained volume `cs-innovation_htx-postgres-data` contains
`18/docker/PG_VERSION = 18`. Use the R10 SQL correction after R9: the image is
the Nexus-listed pgvector `0.8.6-pg18-bookworm`, and the entrypoint selects the
existing cluster through `/company-postgres-store/18/docker`. The R7–R9 PG16
assumption and unavailable `0.8.7-pg16-bookworm` image are superseded. No data
directory move or major-version migration is needed. Verify the real Nexus build,
database/extension versions and startup; they are not established by the screenshot.
Docling can be started/status-checked independently of containers. Interrupted
fresh-setup retains its original clearing intent even if a retry omits the flag.

## October 9 current setup candidate

The latest [handover](../archive/sessions/current-session-2026-10-09.md) is R8, prepared locally and
not confirmed deployed. The user will manually remove only project containers
and images, retaining the four exact named volumes and stored credentials.
The updated setup requires existing volumes/stores; `--reset-project` is rejected.
Run `bash scripts/company/fresh-setup.sh --check`, then `--clear-databases` only
for the explicitly requested record clearing. A plain setup does not clear data.
Uploads remain in their volume. SQL clearing and graph clearing are non-atomic,
with durable retry phases and no automatic backup; graph files may retain their
size for space reuse. Missing stores or incompatible PG16 data stop the workflow.

The current single `compose.yaml` includes backend, memory-worker, evidence-worker,
frontend, postgres and neo4j. It mounts the SAME Postgres volume at both
`/var/lib/postgresql` and `/company-postgres-store` so R8 can find the original
cluster despite the base image's nested anonymous volume. Do not substitute a
new volume or change existing passwords to try to make a missing store work.

Docling runs on the host at 127.0.0.1:5001 with dependencies/caches/models/scratch
under `/tmp`; small `.runtime-records` settings/locks stay persistent. Clearing
`/tmp` calls for `bash scripts/company/docling-runtime.sh start`, then normal
Compose up if needed, not a database reset. `compose.docling.yaml` is retired.

For routine backend changes, build backend and recreate backend, memory-worker
and evidence-worker together; for frontend changes, build/recreate frontend only.
All use the normal single Compose file. Run from the actual checkout root:
the user screenshot shows `~/projects/systems`; `/home/coder/projects/cs-innovation`
below is the historical location. Existing Podman/Nexus/TLS conventions still apply.

## Established environment and historical observations

For the latest graph-chat runtime diagnosis and test-layout caveats, read
[the September 7 handover](../archive/sessions/current-session-2026-09-07.md). Unit tests with
dummy graph services do not validate the live model or Neo4j. The production
image exposes `app`, while repository-root tests import `backend.app`; tests
must be present and imports compatible before running them in a container.

The company deployment is the separate Linux Coder workspace at `/home/coder/projects/cs-innovation`. Its `docker compose` command delegates to Podman Compose 1.0.6, so Docker Compose options are not universally supported. It uses host networking; do not infer port mappings from Compose output.

The earlier baseline had `postgres`, `neo4j`, `backend`, `memory-worker` and `frontend`; the current Docling candidate adds `evidence-worker`. Backend and both workers share an image. A restart or plain build can leave the worker running older code, so use the targeted rebuild/recreate command in the context guide for backend or worker source changes.

Preserve named data volumes, including the shared `evidence_uploads` volume mounted at `/app/data/evidence_uploads` in both backend and worker. Do not disable TLS, replace company Nexus configuration, or use public package registries in the company Dockerfiles.

The September 14 Compose candidate declares the stores as external volumes with
exact names: `cs-innovation_htx-postgres-data`,
`cs-innovation_htx-neo4j-data`, `cs-innovation_htx-neo4j-logs`, and
`cs-innovation_evidence_uploads`. Create or identify those volumes before
starting Compose. This avoids a workspace or Compose-project identity change
silently selecting a new empty volume.

The user-reported live deployment subsequently confirmed
`cs-innovation_htx-postgres-data -> /var/lib/postgresql` and
`cs-innovation_htx-neo4j-data -> /data`; Neo4j logs were also expected on
`cs-innovation_htx-neo4j-logs -> /logs`. Exact external names preserve data
across normal stop/start, rebuild, and container recreation in the same Coder
workspace. They cannot preserve data after the named volume or underlying
Podman storage is deleted, pruned, reset, moved to a new host, or lost during a
full workspace replacement.

Use the project-root `.env` only for Compose interpolation and stable project
identity. It can provide `COMPOSE_PROJECT_NAME=cs-innovation` and the private
`NEO4J_PASSWORD`; it does not replace `backend/.env` or
`infra/sql/postgres.env`. The Compose candidate passes the same password to
Neo4j, backend, and memory-worker. Never put the real value in Git.

`backend` and `memory-worker` intentionally retain `env_file: ./backend/.env`
for their other application settings. Their Compose `environment` blocks own
`NEO4J_URI`, `NEO4J_USER`, and `NEO4J_PASSWORD` and override duplicate
`backend/.env` entries. The Neo4j service does not need an `env_file`; it
receives `NEO4J_AUTH` directly from the project-root interpolation value.

Neo4j and Postgres initialization credentials apply only to a genuinely fresh
data volume. An existing Neo4j `/data` authentication store or existing
Postgres role remains authoritative after a restart. Changing an environment
variable does not reset either stored password.

The attached live Neo4j store accepted the default credential and required a
password change, and the user reported that it appeared to be a fresh graph
database. Treat the old populated graph as unconfirmed rather than recovered.
Do not delete any other Neo4j-named volumes until they have been inspected.
The final rotated credential and post-rotation backend connectivity were not
captured in this handover; verify them on the live machine without recording
the secret. A newly established graph will persist going forward only while
the exact named volume and underlying Podman storage remain intact.

Podman Compose 1.0.6 does not support `docker-compose ps -q SERVICE`. If a
preflight uses that syntax, an empty result is not proof that the service is
stopped. Identify the container with `podman ps -a`, then inspect its mounts
and ports directly with `podman inspect` and `podman port`.

When correcting graph-chat workflow source, copy the targeted source file only,
then rebuild the shared backend image and recreate both `backend` and
`memory-worker`. A running worker or backend can otherwise retain the stale
LangGraph class. Before testing graph chat, verify the deployed runner exposes
`_should_start_with_evidence`.

The complete original operational details, commands, known Podman limitations, service URLs, Coder proxy configuration, CA facts, worker checks, and recovery history are preserved in [the raw environment note](../archive/raw/other_machine_environment.md) and [the raw consolidated context](../archive/raw/context.md).

The latest volume/authentication diagnosis and rebuild boundaries are recorded
in [the September 14 handover](../archive/sessions/current-session-2026-09-14.md).
