# Deployment Plan

Use this plan after the local Docker test passes. It describes the current
application stack and marks Docling Serve as an optional future component.

## 1. Confirm the Release Candidate

- Run backend tests and the frontend build.
- Build the Compose images from a clean checkout.
- Verify the frontend, backend `/health`, memory worker, CSV import, graph
  actions, graph chat, and evidence upload/extraction.

## 2. Prepare Infrastructure

- Provide persistent Postgres and Neo4j instances with backups.
- Provide a container runtime with enough persistent image storage.
- Put the frontend behind the approved HTTPS ingress or reverse proxy.
- Restrict backend, database, and graph ports to internal networks.

## 3. Configure and Deploy

- Create production-only backend environment values for Neo4j, Postgres, AI
  provider credentials, and optional Telegram settings.
- Apply the Postgres migrations before starting application services.
- Deploy the backend and memory worker from the same image; deploy the
  frontend separately.
- Start the frontend only after the backend health check passes.

## 4. Optional Future: Remote Docling

- Deploy Docling Serve on internal infrastructure with sufficient persistent
  storage and model access.
- Protect it with service authentication and limit access to the backend.
- Add and test the backend integration before enabling remote conversion in a
  production environment. This mode is not implemented yet.

## 5. Verify and Operate

- Smoke-test `/health`, graph reads, chat, memory-job processing, and a
  representative document upload.
- Confirm backups and recovery for Postgres and Neo4j.
- Monitor service health, worker failures, storage growth, and conversion
  failures; keep logs free of secrets and raw sensitive document content.
- Roll back by restoring the prior frontend/backend images; use database
  backups for data recovery rather than deleting production volumes.
