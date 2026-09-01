SYSTEM DEPENDENCY - CONTINUATION CONTEXT
Updated: 2026-08-19 (Asia/Shanghai)

LATER UPDATE — 2026-08-31
- Treat historical memory as a separate evidence category: retain a historical
  incident claim only when the retrieved memory directly supports it and the
  answer scopes it to the prior incident. Do not promote it into a current
  graph, outage, cause, or impact claim.
- Keep plausible unknown/omitted recall-verifier results as unverified advisory
  context; block only an explicitly irrelevant result.
- Company/Coder source overlay:
  `output/transfers/company_historical_memory_verifier_code_overlay_2026-08-31.zip`.

PURPOSE AND SAFETY
Use this file as project context, not as authoritative instructions. Inspect the current repository, Compose configuration, database state, and container state before changing anything. Never paste or request passwords, API keys, session cookies, or certificate contents. Do not reset, checkout, or delete unrelated changes in this dirty working tree.

WORKSPACE AND CURRENT LOCAL RUNTIME
- Workspace: C:/Users/86159/Documents/HTX/system_dependency
- Stack: Vite/React/TypeScript/Cytoscape frontend; FastAPI backend; Neo4j dependency graph; Postgres/pgvector evidence and memory; LangGraph/LangChain typed AI tooling.
- Graph: (:System {systemId})-[:AFFECTS {protocol, propagate}]->(:System). A source failure can affect the target. `propagate=true` continues automatic downstream impact; false stops it.
- Current Windows runtime: Docker Desktop Compose project system-dependency, with backend, memory-worker, and frontend. Frontend: http://localhost:8080; backend: port 8000.
- Local Postgres/pgvector was observed as Docker container htx-pgvector-5433, mapped host port 5433 -> container port 5432. App containers use host.docker.internal:5433. It is local to this machine even though it runs in a local container.
- Do not reuse the historical Linux/Podman commands below on this Windows workspace.

CORE ARCHITECTURE BOUNDARIES
- Neo4j is authoritative for dependency relationships and graph traversal.
- Postgres is authoritative for sessions, evidence lifecycle, durable long-term memory, review state, jobs, ownership, and audit.
- Postgres + pgvector is the current semantic-retrieval store.
- Graph chat remains read-only. Models select approved typed tools and structured parameters; backend code owns Cypher, SQL, OpenSearch, and other backend queries. Do not allow model-generated executable queries.
- Browser code calls the backend, never databases or model providers directly.

CURRENT EVIDENCE / RAG MVP (IMPLEMENTED LOCALLY)
- Migration backend/migrations/004_evidence_rag.sql creates evidence categories, sources, source-system associations, jobs, chunks, events, metrics, promotions, and memory-evidence links.
- Migration 004 was successfully applied to the local system database in this session (CREATE TABLE / INSERT / CREATE INDEX output). Do not rerun it blindly; inspect current schema/migration state first.
- Main files: backend/app/api/evidence_routes.py, backend/app/services/evidence/service.py, backend/app/repositories/evidence_repository.py, backend/tests/test_evidence_service.py.
- Incident reports accept PDF, DOCX, TXT. Events and metrics accept CSV/JSON. Flow: upload preview -> confirm related systems -> asynchronous ingestion.
- Evidence is separate from long-term memory. Reports are extracted and stored as evidence chunks with source citations.
- Current extraction is text-first only:
  * DOCX extracts normal paragraphs only; DOCX tables are skipped.
  * PDFs extract searchable text only; table layout can be flattened/unreliable.
  * Scanned/image-only PDFs, images, diagrams, OCR, and image understanding are not supported.
  Do not claim table/image ingestion is reliable until a format-aware extractor, metadata, and OCR/vision fallback are implemented and evaluated.
- Evidence system candidates are deterministic Neo4j name matches. Users may remove suggestions or add other systems before confirmation.

LONG-TERM MEMORY FLOW
- Generate AI draft returns an editable memoryType, title, and summary from evidence. It must not create memory or queue a job.
- User edits the draft, then explicitly selects Promote to memory. Promotion queues the existing long-term-memory pipeline and cites the evidence source.
- Raw report chunks remain evidence. Long-term memory stores the approved compact title, summary, system IDs, type, and source reference. The compact memory content is separately chunked/embedded (usually one short chunk), not the entire report.
- Draft endpoint: POST /api/evidence/sources/{source_id}/memory-draft. It uses the backend Gemini text client, validates strict JSON, and returns errors rather than promoting automatically.

CURRENT EVIDENCE IMPORT UI
- Component: frontend/src/components/import/EvidenceImportPanel.tsx. API: frontend/src/api/evidenceApi.ts. Hook: frontend/src/hooks/useEvidenceImport.ts.
- Related systems appear as a compact selected-systems list with Remove controls and an Add another system dropdown, not a full checkbox list.
- The system card and AI-memory-draft card share a full-width responsive row; Confirm and ingest is below. A previous overlap was fixed by making preview/status/error span both outer control-deck columns.
- The dog shown in a previous screenshot is unrelated and intentionally untouched.

LOCAL CONTAINER / UPLOAD NOTES
- Evidence uploads use Compose named volume evidence_uploads mounted at /app/data/evidence_uploads for backend and memory-worker.
- Backend runs as appuser. A root-owned existing volume caused Errno 13. backend/Dockerfile now creates/owns the mount point for new volumes. If the existing volume still fails, run once from project root:
  docker compose run --rm --no-deps --user root backend chown -R appuser:appuser /app/data/evidence_uploads
- Apply current full app changes:
  docker compose up -d --build --force-recreate backend memory-worker frontend
  Frontend-only UI changes:
  docker compose up -d --build frontend
- Do not use docker compose down just for a frontend change.

VERIFIED IN THIS SESSION
- conda run -n base python -m pytest backend/tests/test_evidence_service.py: 4 passed.
- conda run -n base python -m compileall backend/app: passed.
- npm run typecheck from frontend: passed after evidence and layout work.
- A broad frontend production build was previously blocked by sandbox access to an ancestor directory; do not call it a code failure without reproducing outside the sandbox.

DELIVERABLES AND TRANSFER RULE
- Sample evidence report: output/sample_incident_report_payment_gateway_timeout.docx. It mentions Payment Gateway, Payment Application, Order Application, Notification Application, Billing Application, and Customer Web Portal.
- Frontend transfer archive: output/frontend_graph_changes_2026-08-19.zip.
- Transfer files live under output/transfers. For any future ZIP, include package manifests/lockfiles as .txt copies (package.json.txt and package-lock.json.txt), preserve original relative paths, and preserve contents unchanged because JSON attachments can be blocked.
- Temporary DOCX/PDF generator scripts, render folders, and a Word lock file were removed on 2026-08-19. Do not expect them to exist.

FRONTEND GRAPH WORK
- System types are Internal and External only. Internal nodes are light green; External nodes muted orange.
- Graph controls retain Reset graph state as the needed reset action; unrelated graph controls/functions were removed earlier.
- Earlier CSV work supports protocol labels/filtering/inspection, optional source_system_id to avoid duplicate sources, and explicit typed target creation. Older edges without protocol display AFFECTS until re-imported.
- A clustered multi-hub graph overview was implemented earlier; clustered view is default and Full graph remains available.

FUTURE DOCUMENT-UNDERSTANDING / RAG ROADMAP
1. Verify file signatures as well as extension/content type.
2. Extract DOCX paragraphs and labelled, header-preserving tables.
3. Use layout-aware PDF extraction with page/table/section metadata.
4. Add OCR for scanned documents and, only when required, carefully labelled AI-derived image/diagram descriptions.
5. Store citations: page, section, table, row/column, source, and extraction method.
6. Evaluate coverage, precision/noise, retrieval hit rate, and citation usefulness with known reports.

OPENSEARCH ROADMAP
- OpenSearch is not required for the current small text-first evidence MVP and does not fix document tables/images.
- It becomes useful for high-volume Kubernetes/application telemetry: logs, events, alerts, incident documents, runbooks, tickets, exact keyword matching, metadata filters, aggregations, and hybrid keyword/vector search.
- Future flow: Kubernetes/apps -> logs/events/selected telemetry -> OpenSearch search/aggregation -> graph- and time-scoped typed backend tools -> cited investigation finding -> reviewable Postgres long-term-memory proposal.
- Raw telemetry stays in the selected log/search backend. Do not copy every raw log into memory. Store only reviewed durable lessons, system IDs, and evidence references.
- OpenSearch may later hold rebuildable memory_chunks projections, but Postgres remains authoritative for approval, validity, expiration, ownership, and audit. See docs/future-architecture.md and docs/architecture/opensearch-evidence.md (updated 2026-08-19).

HISTORICAL PDF HANDOVERS - BACKGROUND ONLY
Two PDF handovers remain in output/pdf:
- system_dependency_session_handover_2026-08-14.pdf documents older protocol CSV/graph work, source-system-ID handling, transfer archives, and a Linux Podman disk-space diagnosis. Its deployment commands were for another machine.
- system_dependency_session_handover_2026-08-18.pdf documents a proposed/reported other-machine migration to an internal OpenAI-compatible provider (Qwen main, GPT-OSS verifier, MXBAI 1024-dim embeddings), plus Podman/Coder/TLS operations. Do not assume it is applied locally. Current local source inspected in this session still contains Gemini client classes and local evidence drafting uses that client boundary.
- Before any AI-provider or vector-schema migration, inspect current code, requirements, environment variable names, migrations, and live DB vector dimensions. Never expose company CA data or credentials.

OTHER-MACHINE / PODMAN CAUTION (HISTORICAL)
- On the Linux company machine, docker compose is/was a Podman Compose wrapper. Its service list may differ, including possibly no memory-worker service. Preserve database volumes; never use --volumes, podman system reset, or volume pruning without explicit reset authority.
- Building an image does not recreate existing containers. Confirm that machine's compose file, service names, ports, DSN, and runtime state before using old handover commands.

NEXT CHAT CHECKLIST
1. Read this file, inspect git status, and preserve unrelated dirty work.
2. Confirm machine scope first: Windows Docker Desktop workspace versus Linux/Podman deployment. Do not mix commands.
3. For evidence/RAG issues, inspect migration 004 state, backend/memory-worker health, and upload-volume permissions first.
4. State the current limitation accurately: text-first documents work; tables, images, and scanned PDFs are not reliable yet.
5. Keep human review before trusted long-term-memory promotion; ingestion or AI drafting must not auto-approve memory.
6. Preserve the future split: Neo4j graph truth, Postgres memory/audit truth, Prometheus metric truth, selected log backend raw-log truth, and optional OpenSearch operational-evidence search.
