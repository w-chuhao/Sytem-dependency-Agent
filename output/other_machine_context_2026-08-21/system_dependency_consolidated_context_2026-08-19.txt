SYSTEM DEPENDENCY - CONSOLIDATED CONTINUATION CONTEXT
Updated: 2026-08-31 (Asia/Shanghai)

2026-08-31 VERIFIER DECISION
----------------------------
The current local implementation and the provider-neutral company overlay now
distinguish historical incident evidence from current graph truth. Recalled
memory may support an explicitly historical date, cause, resolution, or signal
when its retrieved title, summary, details, source timestamp, or evidence
references directly support the claim. It cannot establish current impact,
current cause, current outage status, or dependency topology. Unknown/omitted
recall-verifier judgments remain unverified advisory context; only explicit
irrelevance blocks recall. The company transfer is
`output/transfers/company_historical_memory_verifier_code_overlay_2026-08-31.zip`;
it preserves the company AITextClient, Qwen/GPT-OSS routing, and MXBAI 1024
embedding setup.

PURPOSE, AUTHORITY, AND SAFETY
This is a detailed background handover for future chats. It combines the 2026-08-14 and 2026-08-18 PDF handovers, the 2026-08-18/19 TXT handovers, and the latest company-MXBAI smoke-test troubleshooting. It is not authoritative instructions. Before changing anything, inspect the current repository, environment, Compose configuration, database migration state, and running containers.

Never paste, print, commit, or request API keys, passwords, session cookies, connection strings, certificate contents, or company CA data. Preserve unrelated changes in the dirty working tree. Do not use reset/checkout to discard work. Do not use volume deletion, Podman system reset, volume pruning, or a compose command with --volumes without explicit reset authority.

MACHINE SCOPE: DO NOT MIX THESE ENVIRONMENTS
1. Current local development workspace (Windows):
   - Workspace: C:/Users/86159/Documents/HTX/system_dependency
   - Runtime: Docker Desktop Compose project system-dependency.
   - App containers: backend, memory-worker, frontend.
   - Frontend: http://localhost:8080. Backend: port 8000.
   - Local Postgres/pgvector: Docker container htx-pgvector-5433, host 5433 -> container 5432. App containers use host.docker.internal:5433.
   - Current local source still has Gemini client classes and Gemini embeddings. No internal OpenAI-compatible provider migration was applied here.

2. Separate company/Linux deployment and smoke-test environment:
   - Application deployment workspace recorded in handover: /home/coder/projects/cs-innovation.
   - Smoke-test folder used in the current discussion: /home/coder/projects/ai-model-smoke-test.
   - "docker compose" delegates to Podman Compose on that machine. Historical service lists may differ from local; one older compose file had frontend, backend, postgres, and neo4j but no memory-worker.
   - It uses an internal OpenAI-compatible provider endpoint. Do not apply Windows Docker commands to it, and do not apply its historical Podman commands to the Windows workspace.

CURRENT PRODUCT AND ARCHITECTURE
- Frontend: Vite, React, TypeScript, Cytoscape; graph inspection/highlighting, CSV import, AI chat, memory review, system creation, and evidence import UI.
- Backend: FastAPI under backend/app; service classes and repositories; Neo4j graph access; Postgres session/memory/audit access; LangGraph/LangChain typed AI tools; Telegram adapters.
- Graph truth: Neo4j. Shape: (:System {systemId})-[:AFFECTS {protocol, propagate}]->(:System). Edge direction is failure impact from source to target. propagate=true allows automatic downstream impact; false stops automatic propagation at the target.
- Memory/session/audit truth: Postgres. pgvector is the current semantic retrieval store.
- Future raw metrics truth: Prometheus. Future raw operational-log/search truth: selected log backend, optionally OpenSearch. Do not copy all raw logs into memory.
- Graph chat remains read-only. Models choose approved typed tools and structured parameters; backend code owns Cypher, SQL, OpenSearch, PromQL, and other query construction. Never execute model-generated database/search queries.

CURRENT WINDOWS EVIDENCE/RAG MVP (IMPLEMENTED LOCALLY)
- Migration: backend/migrations/004_evidence_rag.sql. It creates evidence categories, sources, source-system associations, jobs, chunks, events, metrics, promotions, and memory-evidence links.
- Migration 004 was successfully applied to the local system database during the 2026-08-19 session. Inspect current schema/migration state before rerunning it.
- Main files: backend/app/api/evidence_routes.py; backend/app/services/evidence/service.py; backend/app/repositories/evidence_repository.py; backend/tests/test_evidence_service.py.
- Input types: incident reports (PDF, DOCX, TXT); events and metrics (CSV, JSON).
- Flow: upload preview -> deterministic Neo4j system-name candidates -> user confirms/removes/adds related systems -> asynchronous ingestion -> stored evidence chunks/citations -> optional editable AI memory draft -> explicit user promotion to the existing long-term-memory pipeline.
- Evidence is separate from long-term memory. The Generate AI draft endpoint must not create a memory record or queue a promotion. Raw evidence chunks stay as evidence; approved compact title/summary/system IDs/type/reference become separately chunked/embedded durable memory.
- Current extraction is text-first only. DOCX normal paragraphs work but tables are skipped. PDF searchable text works but table layout can be flattened/unreliable. Scanned PDFs, images, screenshots, diagrams, OCR, and vision extraction are not implemented. Do not claim reliable table/image ingestion.
- Evidence UI: frontend/src/components/import/EvidenceImportPanel.tsx; frontend/src/api/evidenceApi.ts; frontend/src/hooks/useEvidenceImport.ts. Selected systems use compact Remove controls plus an Add another system dropdown. Preview/status/error span both layout columns to prevent prior overlap.
- Evidence upload volume: Compose named volume evidence_uploads, mounted at /app/data/evidence_uploads for backend and memory-worker. The backend runs as appuser. A prior root-owned volume caused permission errors; backend/Dockerfile fixes new volumes. If the existing local volume still fails, the documented one-time repair is: docker compose run --rm --no-deps --user root backend chown -R appuser:appuser /app/data/evidence_uploads.
- Local update commands: full app: docker compose up -d --build --force-recreate backend memory-worker frontend. Frontend-only: docker compose up -d --build frontend. Do not use compose down solely for frontend refresh.

LOCAL VERIFICATION AND ARTIFACTS
- Passed: conda run -n base python -m pytest backend/tests/test_evidence_service.py (4 passed); conda run -n base python -m compileall backend/app; npm run typecheck in frontend.
- A broad frontend production build was historically blocked by sandbox access to an ancestor directory; do not call it a code failure without reproducing outside that sandbox.
- Sample evidence: output/sample_incident_report_payment_gateway_timeout.docx. It references Payment Gateway, Payment Application, Order Application, Notification Application, Billing Application, and Customer Web Portal.
- Frontend transfer archive: output/frontend_graph_changes_2026-08-19.zip.
- Transfer convention: create archives under output/transfers; preserve relative paths/contents; include package.json and package-lock.json as .txt copies because JSON attachments can be blocked.

GRAPH AND CSV CONTEXT
- System types: Internal and External only. Internal nodes are light green; External nodes are muted orange.
- Clustered multi-hub overview is default; Full graph remains available. Reset graph state is the intended reset control.
- CSV canonical fields include source_system_id, source_node_name, source_node_type, target_node_name, target_node_type, protocol, and propagate. Protocol is required for relationship rows; node-only rows leave it blank.
- Existing source_system_id is authoritative and prevents duplicate source nodes. A supplied target type is explicit intent to create a new target when no exact name match exists, preventing fuzzy matching from resolving it to a nearby existing node.
- Older relationships with no protocol display AFFECTS until re-imported with protocol data.
- The 2026-08-14 PDF's Linux deployment diagnosis was historical: source code then was proven correct but Podman builds failed from disk exhaustion and old images kept running. Its cleanup/build commands are not automatically safe or applicable now. Preserve database volumes.

COMPANY AI-PROVIDER MIGRATION: HISTORICAL/UNVERIFIED IN LOCAL SOURCE
The 2026-08-18 handover records an agreed or reported migration plan and smoke-test observations for the company/Linux environment. It was not applied by Codex to this Windows workspace. Inspect the actual company repository before treating any part as current.

Recorded company smoke-test findings:
- Main graph-chat model: qwen3-5-122b via internal OpenAI-compatible endpoint. A first max_tokens=500 JSON test returned blank final content; it should be retested at 4096, inspecting finish_reason, token usage, final-content length, and any separate reasoning_content. Do not use reasoning_content as the final answer.
- Evidence verifier: gptoss-120b; historical structured evidence-verification smoke test passed.
- Embeddings: internal model ID mxbai-embed. Historical smoke test returned 1024 values. Supplying dimensions=768 caused LiteLLM HTTP 400 UnsupportedParamsError. Embedding requests must omit dimensions= and validate a returned vector length of 1024.
- Intended provider-neutral settings use AI_MODEL_API_KEY, AI_MODEL_BASE_URL, AI_MODEL_NAME, AI_VERIFIER_MODEL, AI_EMBEDDING_MODEL, AI_EMBEDDING_DIMENSIONS, output-token settings, and request timeout. Do not add LiteLLM-specific settings to application code.
- Proposed code migration: replace Gemini client module/classes with provider-neutral ai_clients.py, AITextClient, and AIEmbeddingClient based on the openai Python SDK; retain LangGraph, LangChain typed tools, and deterministic Python tool guard. The current local code has not made this migration.
- Proposed database change: new one-time 003_mxbai_embedding.sql changes embedding columns/indexes to vector(1024) and clears incompatible vectors. Historical handover said that was acceptable only because then-current memory tables were empty. Do not run it without live schema/data inspection and authority.
- The historical company deployment may require rebuilding backend then recreating backend and memory-worker after a completed provider migration. Confirm actual service names first.

COMPANY TLS/CA FACTS
- Internal endpoint access uses a company CA.
- The backend Dockerfile installs that certificate inside the backend image.
- Host-run smoke tests need SSL_CERT_FILE set to a host-readable PEM/CRT file path, not certificate text. Keep the CA file and .env out of Git.
- The current API-only MXBAI probe failed before any embedding request because python-dotenv loaded SSL_CERT_FILE from /home/coder/projects/cs-innovation/backend/.env and the resulting path did not exist on the Coder host. This often indicates a container-only path.
- Do not disable TLS verification. Reuse the exact certificate/configuration approach used by a previously working smoke test. Compare scripts without revealing secrets, for example by searching smoke-test Python files for SSL_CERT_FILE, httpx, verify=, and OpenAI. If a host-readable approved CA path is known, it may be temporarily exported before running the probe; avoid changing shared .env until confirmed.

MXBAI MAX-INPUT/TRUNCATION INVESTIGATION (CURRENT COMPANY SMOKE-TEST WORK)
Goal: determine whether the actual internal mxbai-embed endpoint silently truncates long embedding inputs when its dashboard reports maximum input as N/A.

Important distinction:
- Exact prevention: use the exact tokenizer artifact/revision deployed behind mxbai-embed, count text with it, and reject/split chunks over a conservative budget (for a known 512-token model, use 400 tokens). This requires a real local tokenizer directory or confirmed artifact ID; a literal placeholder path such as /approved/path/to/mxbai-tokenizer is invalid.
- Endpoint-only investigation: no OpenAI-compatible embeddings API standardly reports its true token limit. A black-box marker-tail probe can provide evidence of silent truncation without knowing the tokenizer. It gives an approximate practical boundary in synthetic repeated-word units, not an exact tokenizer token count.
- Never assume internal mxbai-embed is the public Hugging Face model mixedbread-ai/mxbai-embed-large-v1 unless the deployment/model artifact is confirmed. If it is confirmed, that public tokenizer can be used directly or cached locally.

Tokenizer-script troubleshooting already observed:
- A first check_mxbai_input_tokens.py run correctly reported PyTorch absence as a harmless warning; tokenizers/configuration work without PyTorch.
- An earlier version required a positional text_file. A later proposed version used --text-file and automatic boundary checks. Confirm the script version with --help before following its invocation syntax.
- The script failed because MXBAI_TOKENIZER_PATH was set to the literal placeholder /approved/path/to/mxbai-tokenizer. Transformers correctly rejected it as neither an existing directory nor a valid Hugging Face repository ID.
- To find a locally cached tokenizer, a safe inspection is: find ~/.cache/huggingface /home/coder/models /opt/models -type f \( -name tokenizer.json -o -name tokenizer_config.json \) 2>/dev/null | grep -i mxbai. If a tokenizer is only on remote serving infrastructure, it will not appear on the Coder host.

API-ONLY MARKER-TAIL PROBE
- Script name supplied in the discussion: check_mxbai_truncation_probe.py in /home/coder/projects/ai-model-smoke-test.
- It reads the existing company backend .env, uses AI_MODEL_API_KEY, AI_MODEL_BASE_URL, AI_EMBEDDING_MODEL (default mxbai-embed), AI_EMBEDDING_DIMENSIONS (expected 1024), and AI_REQUEST_TIMEOUT_SECONDS. It must not print those values.
- It uses only synthetic filler text and two distinct tails (for example repeated aardvark versus repeated xylophone); no company data or trial_chunk.txt is required.
- For each increasing synthetic prefix, send A twice and B once. Compare repeat variation with A-vs-B variation. If distinct tails become effectively identical embeddings while same-input repeats are stable, the tail was likely discarded and the endpoint is likely silently truncating before it.
- Suggested broad prefix units: 0, 100, 256, 512, 1024, 4096, 8192. These are repeated words, not model tokens. If a likely truncation transition occurs, refine around it with values such as 512, 768, 1024, 1280, 1536, 1792, 2048.
- An API error at a large input is evidence of a request/input cap, not proof of silent truncation. Tail effects at all tested sizes mean no truncation was found within that range; they do not prove the endpoint is unlimited.
- The probe currently cannot run until the host-readable SSL_CERT_FILE issue above is resolved by reusing the working smoke-test TLS setup.

FUTURE RAG/DOCUMENT ROADMAP
1. Verify file signatures as well as extension/content type.
2. Extract DOCX paragraphs and labelled header-preserving tables.
3. Use layout-aware PDF extraction with page/table/section metadata.
4. Add OCR for scanned documents and carefully labelled AI-derived image/diagram descriptions only when required.
5. Store citations with page, section, table, row/column, source, and extraction method.
6. Evaluate coverage, precision/noise, retrieval hit rate, and citation usefulness.

FUTURE OPENSEARCH ROADMAP
- OpenSearch is not needed for the current small text-first evidence MVP and does not solve document table/image extraction.
- It becomes useful for high-volume Kubernetes/application telemetry: logs, events, alerts, incident documents, runbooks, tickets, exact keyword matching, metadata filters, aggregations, and hybrid keyword/vector search.
- Future flow: Kubernetes/apps -> logs/events/selected telemetry -> OpenSearch search/aggregation -> graph- and time-scoped typed backend tools -> cited investigation finding -> reviewable Postgres memory proposal.
- OpenSearch may hold rebuildable memory-chunk projections, but Postgres remains authoritative for approval, validity, expiry, ownership, lifecycle, and audit.

NEXT-CHAT CHECKLIST
1. Confirm machine scope: Windows Docker Desktop workspace or separate Linux/Podman/Coder deployment.
2. Inspect git status and current source/runtime before edits. Preserve unrelated work.
3. For local evidence/RAG work: inspect migration 004 state, backend/memory-worker health, and upload-volume permissions.
4. Keep evidence separate from memory and preserve explicit human review before durable promotion.
5. State text-first extraction limits accurately.
6. For the company AI migration: confirm the 4096-token Qwen smoke test, actual provider code/configuration, requirements, migration state, database vector dimensions, and service layout before changes.
7. For MXBAI truncation testing: first copy the TLS handling from an already working company smoke test; then run the API-only synthetic marker-tail probe. Do not use a placeholder tokenizer path or disable TLS verification.
8. Maintain the ownership boundaries: Neo4j graph truth; Postgres session/memory/audit truth; Prometheus metrics truth; selected log backend raw-log truth; optional OpenSearch operational-evidence search.

SOURCE HANDOVERS CONSOLIDATED
- output/system_dependency_next_chat_context_2026-08-18.txt
- output/system_dependency_session_context_2026-08-19.txt
- output/pdf/system_dependency_session_handover_2026-08-14.pdf
- output/pdf/system_dependency_session_handover_2026-08-18.pdf

2026-08-20/21 OTHER-MACHINE DOCLING HANDOFF (USER-REPORTED; VERIFY AGAINST THAT CHECKOUT)
Scope and provider setup:
- This section concerns the separate company/Linux machine, not the current Windows Gemini workspace. Do not overwrite the Windows Gemini client/configuration based on it.
- The other machine uses the trio GPTOSS, Qwen, and MXBAI embeddings through an OpenAI-compatible/LiteLLM gateway. MXBAI deployment/model label is mxbai-embed and must return native 1024-value vectors.
- The exact main-versus-verifier model-group assignment must come from that machine's working .env. A portable bundle example used AI_MODEL_NAME=gptoss and AI_VERIFIER_MODEL=qwen, while an older handover recorded the reverse (Qwen main, GPTOSS verifier). Never infer the correct routing labels merely from public model names.
- The embedding client must call embeddings.create(model=<mxbai model>, input=<text>) without a dimensions parameter. The gateway previously rejected dimensions=. Validate every returned embedding against AI_EMBEDDING_DIMENSIONS=1024 before storage; the pgvector evidence column must be vector(1024).

Other-machine AI code convention (authoritative user-pasted shape at 2026-08-21):
- Keep backend/app/services/ai_model/ai_clients.py and backend/app/services/ai_model/__init__.py on that machine. Its public exports are AITextClient, AIEmbeddingClient, and GraphExplanationService; it does not use GeminiTextClient or GeminiEmbeddingClient.
- ai_clients.py uses OpenAI-compatible OpenAI(..., api_key=settings.ai_model_api_key, base_url=settings.ai_model_base_url, timeout=settings.ai_request_timeout_seconds). It retries 429/500/502/503/504, uses model chat completions with temperature=0 and max_tokens, and treats an empty final answer as an error.
- AITextClient selects AI_MODEL_MAX_OUTPUT_TOKENS by default, or AI_VERIFIER_MAX_OUTPUT_TOKENS when instantiated with the configured verifier model. It takes model= explicitly when a caller needs Qwen rather than the main model.
- AIEmbeddingClient currently inherits the shared model API key/base URL, even for MXBAI; do not add separate embedding API key/base-URL use unless that class is deliberately extended and tested.
- Any imported Docling/evidence code must import from ai_model as: from ..ai_model import AIEmbeddingClient, AITextClient. The graph workflow import must be: from ...ai_model import AITextClient. Update corresponding type hints and default construction calls. Do not use the legacy Gemini class names.

Portable Docling bundle for other machine:
- Created file: output/docling_mxbai_1024_portable_bundle.zip. It includes only Docling/evidence-RAG-related source, migrations, requirements, .env.example, tests, and APPLY_ORDER.txt/MANIFEST.txt. It intentionally contains no JSON or dependency-lock files and no secrets.
- Do NOT overwrite the other machine's existing backend/app/services/ai_model/__init__.py or ai_clients.py with the bundle's ai_model files. The receiving checkout already has the cleaner AI-named provider implementation above.
- Before applying the bundle, modify backend/app/services/evidence/service.py: replace GeminiEmbeddingClient/GeminiTextClient imports, type annotations, and default constructors with AIEmbeddingClient/AITextClient. Modify backend/app/services/ai_agent/langgraph_workflow/workflow.py similarly from GeminiTextClient to AITextClient.
- Apply evidence migrations only in this order: 004_evidence_rag.sql, 005_system_profile_evidence.sql, 007_prevent_duplicate_active_evidence.sql. Do not carry over the Windows/Gemini-only 006_align_evidence_embeddings_768.sql.
- Default conservative Docling settings while no exact MXBAI tokenizer artifact is available: EVIDENCE_CHUNK_TOKEN_TARGET=150 and EVIDENCE_CHUNK_TOKEN_OVERLAP=20. EVIDENCE_TOKENIZER_PATH is optional; leave it empty unless platform supplies the exact locally readable tokenizer artifact used by the deployed model.

Other-machine environment variables to preserve/configure:
- Required provider settings: AI_MODEL_API_KEY, AI_MODEL_BASE_URL, AI_MODEL_NAME, AI_VERIFIER_MODEL, AI_EMBEDDING_MODEL=mxbai-embed, AI_EMBEDDING_DIMENSIONS=1024.
- Required by the current other-machine ai_clients.py as well: AI_REQUEST_TIMEOUT_SECONDS, AI_MODEL_MAX_OUTPUT_TOKENS, AI_VERIFIER_MAX_OUTPUT_TOKENS. Values must follow existing company gateway policy; do not expose real keys in chat, Git, or context files.
- Required Docling settings: EVIDENCE_CHUNK_TOKEN_TARGET=150, EVIDENCE_CHUNK_TOKEN_OVERLAP=20; optional EVIDENCE_TOKENIZER_PATH, EVIDENCE_UPLOAD_DIR, and EVIDENCE_MAX_UPLOAD_BYTES.
- Legacy LITELLM_API_KEY, LITELLM_BASE_URL, and EMBEDDING_MODEL may be supported by that machine's config aliases, but prefer the established AI_* convention in its current code and use one convention consistently.

Other-machine Postgres facts and commands (user-reported; verify container name/port):
- User/database name are postgres. The user referred to the image as postgres; Docker exec requires the running CONTAINER name, which may or may not also be postgres. Confirm with docker ps before running migration commands.
- If the container name is postgres, Bash migration commands are:
  docker exec -i postgres psql -U postgres -d postgres < backend/migrations/004_evidence_rag.sql
  docker exec -i postgres psql -U postgres -d postgres < backend/migrations/005_system_profile_evidence.sql
  docker exec -i postgres psql -U postgres -d postgres < backend/migrations/007_prevent_duplicate_active_evidence.sql
- POSTGRES_DSN format is postgresql://USERNAME:PASSWORD@HOST:PORT/DATABASE. With the reported user/database and host-exposed default port it is postgresql://postgres:YOUR_PASSWORD@localhost:5432/postgres. Replace port with the actual host mapping; URL-encode special password characters (for example @ becomes %40). Password is not known and must not be written here.
- Passwords can be changed later, but update the Postgres role password, the Compose/database environment source, every service's POSTGRES_DSN, and restart dependent services. Database user/name changes are possible but require updating ownership/permissions and all DSNs; normally leave those stable.

2026-08-21 OTHER-MACHINE IMPORT/CONTAINER TROUBLESHOOTING
- The initial portable archive omitted backend/app/services/evidence/__init__.py. The updated bundle includes it, exporting EvidenceService from .service.
- evidence_search.py must use the direct import: from ...evidence.service import EvidenceService. This avoids a package-export failure and makes a missing service module report clearly.
- The company machine's `docker compose` delegates to podman-compose 1.0.6. Its output showed `docker compose up -d --force-recreate backend` could not remove backend because dependent memory-worker/frontend containers remained; Podman then started the old backend container/image. The unchanged traceback was therefore expected, not a Python import-cache issue.
- Safe full-refresh pattern on that machine: `docker compose down` (never `down -v`), then `docker compose up -d --build --force-recreate`. This removes/recreates containers while preserving named PostgreSQL and Neo4j volumes. If down fails, inspect the named project containers first; manually removing containers is permissible only with no volume-removal command.
- Verify exact source in the running container, rather than relying on historical logs: `docker exec backend sh -lc 'grep -n "EvidenceService" /app/app/services/ai_agent/tools/evidence_search.py'`. Expected import is `from ...evidence.service import EvidenceService`.
- A later memory-worker startup failure correctly reached the new AI client and exposed missing Settings fields, not a model error. Settings/config and .env must define AI_REQUEST_TIMEOUT_SECONDS (default 90), AI_MODEL_MAX_OUTPUT_TOKENS (default 4096), and AI_VERIFIER_MAX_OUTPUT_TOKENS (default 4096). The newest portable bundle has these config fields and .env.example values.

2026-08-21 OTHER-MACHINE BACKEND DOCKERFILE (USER-PASTED; BUNDLE UPDATED)
- The company backend uses `public-docker-grp.nexus.ngine.htd.gov.sg/python:3.13-slim`, not the public Python image. It requires build arg NGINE_ROOT_CA_CERT (base64 certificate), writes it to /usr/local/share/ca-certificates/ngine-root.crt, runs update-ca-certificates, and sets SSL_CERT_FILE to that file. Do not disable TLS verification.
- Its Dockerfile must retain `COPY config/pip.conf /etc/pip.conf` and `COPY config/debian.sources /etc/apt/sources.list.d/debian.sources`, then install requirements using the internal Nexus PyPI proxy `https://nexus.ngine.htd.gov.sg/repository/public-pypi-pxy/simple/` with trusted host nexus.ngine.htd.gov.sg. The portable bundle's Dockerfile was updated to this layout and no longer uses public download.pytorch.org.
- For Docling, preserve `docling` and `transformers` in requirements.txt. The Dockerfile creates `/app/data/evidence_uploads` and gives appuser ownership, so uploads work under the non-root runtime user.
- config/pip.conf and config/debian.sources are prerequisites in the company checkout and intentionally excluded from the portable bundle rather than overwritten.

2026-08-21 FRONTEND EVIDENCE-INTEGRATION CORRECTION
- The other machine correctly showed the new EvidenceImportPanel source file, but grep found no import outside that file and the compiled Vite /app/dist output contained no `AI will identify` text. This proved the component was dead/unmounted, not that browser cache or container recreation was at fault.
- The first portable bundle accidentally omitted the parent integration files. The corrected bundle/context now includes frontend/src/App.tsx and frontend/src/components/ImportWorkspace.tsx, in addition to EvidenceImportPanel.tsx and useEvidenceImport.ts.
- Required wiring: App imports useEvidenceImport, creates `const { evidenceProps } = useEvidenceImport()`, and passes evidenceProps into the /import route's ImportWorkspace. ImportWorkspace imports EvidenceImportPanel, accepts evidenceProps, and renders `<EvidenceImportPanel {...evidenceProps} systems={sourceSystems} />`.
- Do not rebuild merely because the panel source exists. First ensure all parent wiring files are overlaid; then build frontend and verify the compiled text in /app/dist.

2026-08-21 BACKEND EVIDENCE-ROUTER INTEGRATION CORRECTION
- The portable bundle initially included evidence_routes.py but omitted app/main.py, the location that imports and registers that router. Without it, the backend can start but /api/evidence endpoints return 404.
- Correct required additions to the receiving checkout's backend/app/main.py: `from .api.evidence_routes import router as evidence_router` and `app.include_router(evidence_router)`. The latest bundle/context includes main.py as a merge reference; do not blindly overwrite unrelated main.py changes.

2026-08-21 OTHER-MACHINE DOCLING-SLIM BUILD RESULT (SUPERSEDES EARLIER FULL-DOCLING REQUIREMENT)
- The earlier guidance to preserve `docling` and `transformers` in the other-machine bundle is superseded for the constrained Coder deployment. Full `docling` selected CUDA-enabled PyTorch and NVIDIA dependencies, failing with `OSError: [Errno 28] No space left on device` on the 9.8 GB /home/coder filesystem.
- Verified working requirement through the company Nexus proxy: `docling-slim[format-pdf,format-office,feat-chunking]>=2.92,<3`. Remove a standalone `transformers` requirement when it exists solely for Docling. The successful build installed Docling Slim, Docling Core, Docling Parse, PDF/Office support, and HybridChunker dependencies, with no torch/CUDA packages.
- Slim scope: text-based PDF parsing, DOCX extraction, and HybridChunker/RAG chunking. It does not include `models-local`; therefore local ML layout/table recognition, OCR for scanned PDFs, vision-language models, and image understanding are not supported. Evidence upload, Postgres/pgvector embeddings, hybrid retrieval, citations, and the frontend workflow remain unchanged.
- Do not silently claim equivalent advanced table/layout quality for PDFs. Test representative text-based PDF and DOCX uploads after deployment. If default `DocumentConverter()` requests an unavailable local model at runtime, explicitly configure its lightweight PDF backend; do not re-add PyTorch without a platform storage decision.
- The user confirmed the backend and frontend images built successfully after the slim change. If a Podman cleanup has removed local infrastructure images, Compose may try to pull `localhost/system-dependency-postgres:local` and `localhost/system-dependency-neo4j-direct:5.26.12`, then fail. Recovery, preserving data volumes:
  `docker compose build --no-cache postgres neo4j`
  `docker compose up -d --force-recreate`
  Do not add `-v`, volume prune, or system reset.

2026-08-21 SYSTEM PROFILE / MAINTENANCE FACT EXTRACTION STATUS
- Current evidence ingestion retains source chunks and system associations, so cited retrieval can answer both system-purpose and maintenance-plan questions when the statements occur in an uploaded document.
- It does not yet automatically persist those as separate canonical SQL facts. Future enrichment should propose distinct reviewable fact types (for example `system_profile` and `maintenance_plan`) with `system_id`, source ID, chunk citation, confidence, and review status. A model must not silently update system metadata from an uncited inference.
