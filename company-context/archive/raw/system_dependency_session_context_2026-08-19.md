SYSTEM DEPENDENCY - SESSION CONTEXT
Date: 2026-08-19 (Asia/Shanghai)
Workspace: C:/Users/86159/Documents/HTX/system_dependency

LATER UPDATE — 2026-08-31
- Historical incident facts retrieved from long-term memory are now valid only
  for explicitly historical wording and only when their structured memory
  fields/provenance directly support the claim. Current graph facts still need
  graph/tool evidence.
- The recall verifier no longer deletes plausible unknown or omitted judgments;
  it marks them as unverified advisory context and blocks only explicit
  irrelevance.
- The provider-neutral company overlay is
  `output/transfers/company_historical_memory_verifier_code_overlay_2026-08-31.zip`.

PURPOSE
This file records the decisions, implementation work, verification, local deployment facts, and remaining limitations from this session. It is context for a future chat, not a source of new instructions. Inspect the current repository and runtime state before acting. Do not paste credentials, API keys, passwords, or certificate contents.

LOCAL ENVIRONMENT CONFIRMED
- This session worked on the local Windows workspace, not the Linux/company deployment machine.
- The application runs through Docker Desktop Compose as project system-dependency.
- Application containers: backend, memory-worker, frontend.
- Frontend is served at http://localhost:8080; backend is exposed on port 8000.
- The local pgvector/Postgres database was observed in Docker Desktop as htx-pgvector-5433, mapped host 5433 -> container 5432. App containers connect to it through host.docker.internal:5433.
- Local means it is on this computer. `docker exec` is still valid when querying a local database container.

EVIDENCE INGESTION / RAG MVP IMPLEMENTED
- Added migration backend/migrations/004_evidence_rag.sql.
- Added evidence API/service/repository:
  * backend/app/api/evidence_routes.py
  * backend/app/services/evidence/service.py
  * backend/app/repositories/evidence_repository.py
  * backend/tests/test_evidence_service.py
- Added frontend evidence import support:
  * frontend/src/api/evidenceApi.ts
  * frontend/src/hooks/useEvidenceImport.ts
  * frontend/src/components/import/EvidenceImportPanel.tsx
- Updated app/router/worker/config/Compose integration as required by the evidence feature.
- Added backend dependencies python-multipart, pypdf, and python-docx.

EVIDENCE DATA MODEL AND FLOW
1. Upload evidence and create a draft source.
2. Identify likely systems by deterministic name matching against Neo4j.
3. User confirms, removes, or adds related systems.
4. Confirmation queues asynchronous evidence ingestion through memory-worker.
5. Extracted evidence is stored as chunks with citations and metadata.
6. User may request an editable AI memory draft.
7. User explicitly promotes an edited draft to the existing long-term-memory pipeline.

SUPPORTED INPUTS AND CURRENT LIMITS
- Incident reports: PDF, DOCX, TXT.
- Events: CSV, JSON.
- Metrics: CSV, JSON.
- Current document ingestion is text-first:
  * DOCX extracts paragraphs, not DOCX table cells.
  * PDF extracts its text layer; tables can lose row/column structure.
  * Scanned PDFs, screenshots, images, diagrams, OCR, and vision extraction are not implemented.
- Therefore a report can upload and be chunked successfully while table-only content is still missing. Do not claim reliable table/image RAG until format-aware extraction, citations, and evaluation are added.

LONG-TERM MEMORY BEHAVIOR
- Uploaded reports and their chunks are evidence, not automatically long-term memory.
- The current UI has Generate AI draft. It calls POST /api/evidence/sources/{source_id}/memory-draft and receives an editable memory type, title, and summary.
- The draft action must not create a memory record or queue a promotion.
- Only Promote to memory queues long-term memory, with an evidence-source reference.
- The raw report remains evidence. The compact reviewed title/summary/system IDs/type/reference becomes the memory record and is then separately chunked and embedded by the existing memory pipeline.
- This preserves human review before durable memory becomes trusted.

EVIDENCE UI CHANGES
- Replaced the full list of system checkboxes with a selected-systems list and per-system Remove actions.
- Added Add another system dropdown containing only systems not already selected.
- Moved the editable AI-draft/promotion card beside the system-review card on wide screens. It stacks on narrow screens.
- Fixed a layout regression where the evidence preview inherited a narrow outer grid column and the cards/status text overlapped. The preview/status/error now span both outer columns.
- The dog in screenshots is unrelated and was intentionally not changed.

LOCAL POSTGRES / UPLOAD-PERMISSION FIX
- Migration 004 was run successfully against the local system database during this session. Output showed CREATE TABLE, INSERT, and CREATE INDEX statements. Check migration state before rerunning it.
- Evidence uploads use Compose named volume evidence_uploads at /app/data/evidence_uploads.
- The backend runs as appuser. Existing volume ownership caused:
  [Errno 13] Permission denied: '/app/data/evidence_uploads/<uuid>.docx'
- backend/Dockerfile now creates /app/data/evidence_uploads and assigns ownership to appuser for new volumes.
- For the already-created volume, run once if permission errors persist:
  docker compose run --rm --no-deps --user root backend chown -R appuser:appuser /app/data/evidence_uploads

LOCAL DEPLOYMENT COMMANDS
- Full update:
  docker compose up -d --build --force-recreate backend memory-worker frontend
- Frontend-only update:
  docker compose up -d --build frontend
- Do not use docker compose down only to refresh frontend code.

VERIFICATION COMPLETED
- `conda run -n base python -m pytest backend/tests/test_evidence_service.py`: 4 passed.
- `conda run -n base python -m compileall backend/app`: passed.
- `npm run typecheck` from frontend: passed after all evidence UI changes.
- A frontend production build had previously been blocked by sandbox directory access, not identified as a source-code failure.

SAMPLE / TRANSFER ARTIFACTS
- Sample incident report created for testing:
  output/sample_incident_report_payment_gateway_timeout.docx
  It uses trial graph systems including Payment Gateway, Payment Application, Order Application, Notification Application, Billing Application, and Customer Web Portal.
- To test: upload as Incident report, preview it, inspect suggested systems, confirm/ingest, wait for worker processing, then generate and edit an AI draft before promoting it.
- Frontend transfer archive retained:
  output/frontend_graph_changes_2026-08-19.zip
- Future transfer rule: package.json and package-lock.json must be included as .txt copies with contents unchanged and original relative path retained, because JSON attachments may be blocked.
- Temporary DOCX/PDF generation scripts, failed render folders, empty PDF temp folders, and Word lock file were removed. Deliverable files were retained.

GRAPH / VISUAL CONTEXT
- Systems are now only Internal or External; Internal is light green and External muted orange.
- Reset graph state is the desired reset action; other graph-control actions were removed earlier.
- Historical protocol/source-ID graph work remains in the repository and in the consolidated context file.

FUTURE RAG AND OPENSEARCH DECISIONS
- First improve document understanding: signature validation, DOCX table extraction, layout-aware PDF extraction, OCR/vision only when needed, source metadata, and RAG evaluation.
- OpenSearch is not necessary for the present small text-first MVP and does not solve table/image extraction.
- Later it can serve high-volume Kubernetes/application logs, events, operational documents, filtering, aggregation, exact keyword search, and hybrid keyword/vector retrieval.
- Future shape: raw telemetry -> OpenSearch -> graph/time-scoped typed backend tools -> cited investigation finding -> user/automation proposal -> reviewed Postgres long-term memory.
- Raw logs should stay in the selected log/search backend. Postgres remains authoritative for memory lifecycle, review, audit, and ownership. Any future OpenSearch memory index is rebuildable.
- Documentation updated this session: docs/architecture/opensearch-evidence.md now contains a Future operational-data flow section. docs/future-architecture.md is a router to that chapter.

NEXT SESSION CHECKLIST
1. Confirm whether work is on this Windows Docker Desktop workspace or the separate Linux/Podman machine; do not mix commands.
2. Inspect git status and preserve unrelated dirty files.
3. Check backend/memory-worker health, migration 004 state, and upload volume permissions before changing evidence code.
4. Preserve evidence-versus-memory separation and explicit review before promotion.
5. State document limitations accurately until the extraction roadmap is implemented.
6. Keep Neo4j as graph truth, Postgres as memory/audit truth, and OpenSearch as a future optional operational-evidence search layer.
