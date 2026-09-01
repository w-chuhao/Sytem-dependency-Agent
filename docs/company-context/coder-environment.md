# Coder environment and safe operations

The company deployment is the separate Linux Coder workspace at `/home/coder/projects/cs-innovation`. Its `docker compose` command delegates to Podman Compose 1.0.6, so Docker Compose options are not universally supported. It uses host networking; do not infer port mappings from Compose output.

The normal services are `postgres`, `neo4j`, `backend`, `memory-worker`, and `frontend`. The backend and memory worker share an image. A restart or plain build can leave the worker running older code, so use the targeted rebuild/recreate command in the context guide for backend or worker source changes.

Preserve named data volumes, including the shared `evidence_uploads` volume mounted at `/app/data/evidence_uploads` in both backend and worker. Do not disable TLS, replace company Nexus configuration, or use public package registries in the company Dockerfiles.

The complete original operational details, commands, known Podman limitations, service URLs, Coder proxy configuration, CA facts, worker checks, and recovery history are preserved in [the raw environment note](raw/other_machine_environment.md) and [the raw consolidated context](raw/context.md).
