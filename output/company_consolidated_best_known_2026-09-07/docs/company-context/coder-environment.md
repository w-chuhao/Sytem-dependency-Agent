# Coder environment and safe operations

For the latest graph-chat runtime diagnosis and test-layout caveats, read
[the September 7 handover](current-session-2026-09-07.md). Unit tests with
dummy graph services do not validate the live model or Neo4j. The production
image exposes `app`, while repository-root tests import `backend.app`; tests
must be present and imports compatible before running them in a container.

The company deployment is the separate Linux Coder workspace at `/home/coder/projects/cs-innovation`. Its `docker compose` command delegates to Podman Compose 1.0.6, so Docker Compose options are not universally supported. It uses host networking; do not infer port mappings from Compose output.

The normal services are `postgres`, `neo4j`, `backend`, `memory-worker`, and `frontend`. The backend and memory worker share an image. A restart or plain build can leave the worker running older code, so use the targeted rebuild/recreate command in the context guide for backend or worker source changes.

Preserve named data volumes, including the shared `evidence_uploads` volume mounted at `/app/data/evidence_uploads` in both backend and worker. Do not disable TLS, replace company Nexus configuration, or use public package registries in the company Dockerfiles.

When correcting graph-chat workflow source, copy the targeted source file only,
then rebuild the shared backend image and recreate both `backend` and
`memory-worker`. A running worker or backend can otherwise retain the stale
LangGraph class. Before testing graph chat, verify the deployed runner exposes
`_should_start_with_evidence`.

The complete original operational details, commands, known Podman limitations, service URLs, Coder proxy configuration, CA facts, worker checks, and recovery history are preserved in [the raw environment note](raw/other_machine_environment.md) and [the raw consolidated context](raw/context.md).
