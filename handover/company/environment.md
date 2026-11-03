# Company Coder environment

[Back to handbook](../README.md)

For the ordered installation procedure, use [setup instructions](../setup-instructions/README.md), especially [CA prerequisites](../setup-instructions/01-prerequisites-and-ca.md) and [private configuration](../setup-instructions/02-configuration.md). This chapter explains the environment rather than replacing that procedure.

## Establish the real target

The company app runs in a Linux Coder workspace. Notes have shown both `~/projects/cs-innovation` and `~/projects/systems`; later October 12 terminal evidence identifies `~/projects/cs-innovation`. Verify the actual checkout rather than choosing a path from a historical command. The database volume names remain `cs-innovation_...` regardless of checkout directory.

The documented `docker compose` wrapper uses Podman Compose **1.0.6**, historically with Podman 4.9.3. It is not full Docker Compose. Host networking is used, so empty port mappings in Compose output are not proof that the service is inaccessible. Confirm installed versions when taking over.

## Services and endpoints

| Component | Recorded company address/behavior | Qualification |
| --- | --- | --- |
| Frontend | Host port 8080, historically Vite Preview | Browser access may go through Coder proxy |
| Backend | `http://127.0.0.1:8000`, `/health`, `/docs` | Health is process liveness |
| Neo4j | Bolt `127.0.0.1:7687` | Use retained credentials and data volume |
| Postgres | Host port 5434 | Retained PostgreSQL 18 cluster |
| Docling | Host process `127.0.0.1:5001` | Temporary runtime, outside Compose |
| OpenSearch | HTTPS `localhost:9200` in R22 candidate | Verify application CA, mappings and counts |
| Memory/evidence workers | Background consumers of shared backend image | No browser-facing service port |

The R22 server image is the approved Nexus Docker-group OpenSearch `3.6.0` image specified in that transfer. A successful build or green node does not establish evidence search acceptance. The single-node/demo-certificate/admin-user setup is an initial runtime candidate; company-approved certificates, a limited application user, capacity and security review are production follow-ups.

## Persistent data

| Exact named volume | Purpose |
| --- | --- |
| `cs-innovation_htx-postgres-data` | Postgres cluster and durable application rows |
| `cs-innovation_htx-neo4j-data` | Graph and graph authentication store |
| `cs-innovation_htx-neo4j-logs` | Neo4j logs |
| `cs-innovation_evidence_uploads` | Original uploads and preparation artifacts |
| `cs-innovation_opensearch-data` | R22 rebuildable search data |

These are external named volumes. Preserve their names, mounts and underlying Podman storage. Container recreation does not delete them, but volume deletion, pruning, `podman system reset`, host loss or workspace replacement can. Named volumes are persistence, not backups.

Backend and evidence-worker share `/app/data/evidence_uploads`; inspect all relevant consumers. The alternate Postgres mount at `/company-postgres-store` points at the same retained volume, not a new database. Check retained PostgreSQL 18 layout before any setup or image change.

## Configuration ownership

| Private location | Purpose |
| --- | --- |
| Root `.env` | Compose interpolation/project identity, Neo4j secret, OpenSearch initial password |
| `backend/.env` | Application database, model, embedding and search settings |
| `infra/sql/postgres.env` | SQL service credentials/settings |
| Docling `.runtime-records/runtime.env` | Persistent small record of temporary converter runtime configuration |
| OpenSearch `.runtime-records/root-ca.pem` | Host CA file mounted into consumers |
| Company CA/Nexus configuration | Build/package trust and registry access |

Do not copy contents of these files into handover docs, Git, snapshots or archives. Transfer access through the company's approved credential process. Compose `environment` overrides `env_file`, so inspect precedence when a setting appears ignored. R22 intentionally leaves `EVIDENCE_SEARCH_BACKEND` in private `backend/.env` rather than overriding it from root `.env`.

The documented search settings include `EVIDENCE_SEARCH_BACKEND`, `OPENSEARCH_URL`, `OPENSEARCH_EVIDENCE_INDEX`, `OPENSEARCH_MEMORY_INDEX`, `OPENSEARCH_USERNAME`, `OPENSEARCH_PASSWORD`, and `OPENSEARCH_CA_CERT`. The stable defaults are `evidence-chunks-v1` and `memory-chunks-v1`. Both backend and projection workers need compatible settings.

## TLS and model access

Preserve company Nexus and CA configuration; do not switch package sources to public registries to work around a build. TLS verification stays enabled. The OpenSearch server CA is separate from the company/Nexus CA. A bind source must be a regular certificate file; October 19 failures came from a path that was a directory.

Company AI access uses provider-neutral OpenAI-compatible clients and `AI_*` settings. Preserve approved live text assignments and Qwen3-Embedding-4B/2560 configuration. Never copy local Gemini-specific clients, dependency packages or defaults into deployable company source.

## Temporary Docling runtime

The persistent upload volume also holds normalized `.conversion.json` artifacts
and, after an R30 refresh, private `.rag-refresh/` raw/vector caches and old-chunk
snapshots. These are application data, not the temporary converter installation.
Losing `/tmp` does not clear Postgres, either search index or those retained files.

The company uses `scripts/company/docling-runtime.sh` to prepare/start its host process. Dependencies, caches, models and scratch live under `/tmp`; small runtime records remain persistent. Loss of `/tmp` requires converter restoration, not database clearing. Approved offline dependencies/model assets and available storage remain prerequisites. The current company design uses one main `compose.yaml`; the earlier separate Docling Compose overlay is retired.

Further detail: [Coder operations reference](../../company-context/environment/coder-environment.md), [temporary-runtime plan](../../company-context/archive/plans/docling-temporary-runtime-plan-2026-10-09.md), [PostgreSQL correction](../../company-context/archive/sessions/current-session-2026-10-12.md).
