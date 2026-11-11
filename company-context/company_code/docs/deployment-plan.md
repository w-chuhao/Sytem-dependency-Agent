# Deployment Plan

For takeover of the shared company repository, assume access is already arranged
and use the [company setup sequence](../handover/setup-instructions/README.md).
Retain working build configuration, CA trust and data volumes; configure missing
inputs rather than replacing them. The general release checklist below does not
require reprovisioning existing company infrastructure.


Use this plan after the local Docker test passes. It describes the current
application stack, including the current OpenSearch evidence service, and marks
Docling Serve as an optional future component.

## 1. Confirm the Release Candidate

- Run backend tests and the frontend build.
- Build the Compose images from a clean checkout.
- Verify the frontend, backend `/health`, memory worker, CSV import, graph
  actions, graph chat, and evidence upload/extraction.

## 2. Prepare Infrastructure

- Provide persistent Postgres and Neo4j instances with backups and a persistent
  OpenSearch data volume for the rebuildable evidence index.
- Provide a container runtime with enough persistent image storage.
- Put the frontend behind the approved HTTPS ingress or reverse proxy.
- Restrict backend, database, and graph ports to internal networks.

## 3. Configure and Deploy

- Create production-only backend environment values for Neo4j, Postgres,
  OpenSearch/TLS, AI provider credentials, and optional Telegram settings.
- Apply the Postgres migrations before starting application services.
- Deploy OpenSearch as its own service. Deploy backend, memory-worker, and
  evidence-worker from the shared backend image; deploy the frontend separately.
- Start the frontend only after the backend health check passes.

## 4. Optional Future: Remote Docling

- Deploy Docling Serve on internal infrastructure with sufficient persistent
  storage and model access.
- Protect it with service authentication and limit access to the backend.
- Add and test the backend integration before enabling remote conversion in a
  production environment. This mode is not implemented yet.

## 5. Verify and Operate

- Smoke-test `/health`, OpenSearch health, graph reads, chat, memory-job
  processing, a representative document upload, and cited evidence search.
- Confirm backups and recovery for Postgres and Neo4j. Confirm that the
  OpenSearch projection can be rebuilt from authoritative Postgres evidence.
- Monitor service health, worker failures, storage growth, and conversion
  failures; keep logs free of secrets and raw sensitive document content.
- Roll back by restoring the prior frontend/backend images; use database
  backups for data recovery rather than deleting production volumes.
