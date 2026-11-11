# Company Coder environment: services, storage, and configuration

[Back to handbook](../README.md)

Company access is assumed for takeover. Work from the shared company repository;
retain private settings, certificate trust and data volumes, and check storage
before building. Configure trust only if missing or changed.

For the ordered installation procedure, use [setup instructions](../setup-instructions/README.md), especially [CA prerequisites](../setup-instructions/01-prerequisites-and-ca.md) and [private configuration](../setup-instructions/02-configuration.md). This chapter explains the environment rather than replacing that procedure.

## Identify the company checkout and container tools

The company app runs in a Linux Coder workspace. Use the actual repository
root for commands; database volume names retain the `cs-innovation_` prefix
regardless of checkout directory.

The documented `docker compose` wrapper uses Podman Compose **1.0.6**, historically with Podman 4.9.3. It is not full Docker Compose. Host networking is used, so empty port mappings in Compose output are not proof that the service is inaccessible. Confirm installed versions when taking over.

## Find service ports and endpoints

| Component | Recorded company address/behavior | Qualification |
| --- | --- | --- |
| Frontend | Host port 8080, historically Vite Preview | Browser access may go through Coder proxy |
| Backend | `http://127.0.0.1:8000`, `/health`, `/docs` | Health is process liveness |
| Neo4j | Bolt `127.0.0.1:7687` | Use retained credentials and data volume |
| Postgres | Host port 5434 | Retained PostgreSQL 18 cluster |
| Docling | Host process `127.0.0.1:5001` | Temporary runtime, outside Compose |
| OpenSearch | HTTPS `localhost:9200` in the company stack | Verify application CA, mappings and counts |
| Memory/evidence workers | Background consumers of shared backend image | No browser-facing service port |

The company stack uses the approved Nexus OpenSearch `3.6.0` image. Plan
company-managed certificates, a limited application user, and capacity review
when extending the initial single-node configuration.

## Locate persistent database and upload volumes

| Exact named volume | Purpose |
| --- | --- |
| `cs-innovation_htx-postgres-data` | Postgres cluster and durable application rows |
| `cs-innovation_htx-neo4j-data` | Graph and graph authentication store |
| `cs-innovation_htx-neo4j-logs` | Neo4j logs |
| `cs-innovation_evidence_uploads` | Original uploads and preparation artifacts |
| `cs-innovation_opensearch-data` | OpenSearch configuration rebuildable search data |

These are external named volumes. Preserve their names, mounts and underlying Podman storage. Container recreation does not delete them, but volume deletion, pruning, `podman system reset`, host loss or workspace replacement can. Named volumes are persistence, not backups.

Backend and evidence-worker share `/app/data/evidence_uploads`; inspect all relevant consumers. The alternate Postgres mount at `/company-postgres-store` points at the same retained volume, not a new database. Check retained PostgreSQL 18 layout before any setup or image change.

## Find each private configuration file

| Private location | Purpose |
| --- | --- |
| Root `.env` | Compose interpolation/project identity, Neo4j secret, OpenSearch initial password |
| `backend/.env` | Application database, model, embedding and search settings |
| `infra/sql/postgres.env` | SQL service credentials/settings |
| Docling `.runtime-records/runtime.env` | Persistent small record of temporary converter runtime configuration |
| OpenSearch `.runtime-records/root-ca.pem` | Host CA file mounted into consumers |
| Company CA/Nexus configuration | Build/package trust and registry access |

Do not copy contents of these files into handover docs, Git, snapshots or archives. Restore missing private values through the existing company credential process. Compose `environment` overrides `env_file`, so inspect precedence when a setting appears ignored. OpenSearch configuration intentionally leaves `EVIDENCE_SEARCH_BACKEND` in private `backend/.env` rather than overriding it from root `.env`.

Use the [private configuration chapter](../setup-instructions/02-configuration.md) for field names and defaults, and [OpenSearch consumer checks](../setup-instructions/05-opensearch.md#4-verify-backend-and-worker-certificate-mounts-and-settings) for worker compatibility.

## Preserve certificate trust and company model access

Preserve company Nexus and CA configuration; do not switch package sources to public registries to work around a build. TLS verification stays enabled. The OpenSearch server CA is separate from the company/Nexus CA. A bind source must be a regular certificate file.

Company AI access uses provider-neutral OpenAI-compatible clients and `AI_*` settings. Preserve approved live text assignments and Qwen3-Embedding-4B/2560 configuration. Never copy local Gemini-specific clients, dependency packages or defaults into deployable company source.

## Understand temporary Docling files and persistent document data

The persistent upload volume also holds normalized `.conversion.json` artifacts
and, after a document refresh, private `.rag-refresh/` raw/vector caches and old-chunk
snapshots. These are application data, not the temporary converter installation.
Losing `/tmp` does not clear Postgres, either search index or those retained files.

The company uses `scripts/company/docling-runtime.sh` to prepare/start its host process. Dependencies, caches, models and scratch live under `/tmp`; small runtime records remain persistent. Loss of `/tmp` requires converter restoration, not database clearing. Approved offline dependencies/model assets and available storage remain prerequisites. The current company design uses one main `compose.yaml`; the earlier separate Docling Compose overlay is retired.

Further detail: [Coder operations reference](../../company-context/environment/coder-environment.md), [temporary-runtime plan](../../company-context/archive/plans/docling-temporary-runtime-plan-2026-10-09.md), [Testing and search evaluation](../quality/testing-and-search-evaluation.md).
