# Coder environment and safe operations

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

The latest [handover](current-session-2026-10-09.md) is R8, prepared locally and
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
[the September 7 handover](current-session-2026-09-07.md). Unit tests with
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

The complete original operational details, commands, known Podman limitations, service URLs, Coder proxy configuration, CA facts, worker checks, and recovery history are preserved in [the raw environment note](raw/other_machine_environment.md) and [the raw consolidated context](raw/context.md).

The latest volume/authentication diagnosis and rebuild boundaries are recorded
in [the September 14 handover](current-session-2026-09-14.md).
