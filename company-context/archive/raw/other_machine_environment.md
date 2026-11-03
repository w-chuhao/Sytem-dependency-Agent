OTHER-MACHINE CODING AND RUNTIME REFERENCE — 2026-08-21

Machine and container runtime
-----------------------------
- Working directory observed: /home/coder/projects/cs-innovation
- The `docker compose` command delegates to podman-compose 1.0.6 and Podman
  4.9.3. Treat `docker` commands here as the Podman compatibility CLI.
- Compose project: cs-innovation; compose file: compose.yaml.
- Containers/services: postgres, neo4j, backend, memory-worker, frontend.
- It uses host networking. Avoid assuming Docker port mappings will appear in
  `docker compose ps`.
- For a reliable full application refresh:
  `docker compose up -d --build --force-recreate`, then `docker compose ps`.
  This rebuilds/recreates the full stack while preserving data. Never add `-v`
  unless data deletion is explicitly intended.

Service endpoints and routes
----------------------------
- Backend FastAPI: http://127.0.0.1:8000
- Health check: http://127.0.0.1:8000/health
- Frontend Vite Preview: http://127.0.0.1:8080
- Frontend build arguments currently observed:
  VITE_API_ROOT=../8000/api
  VITE_AI_API_BASE=../8000/api/ai
- Evidence API base: /api/evidence
  GET  /api/evidence/categories
  GET  /api/evidence/jobs/{job_id}
  POST /api/evidence/uploads/preview
  POST /api/evidence/sources/{source_id}/confirm
  POST /api/evidence/sources/{source_id}/memory-draft
  POST /api/evidence/sources/{source_id}/promote
  POST /api/evidence/search
- Backend registration requirement: app/main.py imports `evidence_router` from
  api/evidence_routes and calls `app.include_router(evidence_router)`. The
  current context bundle includes main.py as a merge reference.

Frontend facts and debugging
----------------------------
- Frontend image is built from ./frontend/Dockerfile and runs:
  `npm run preview -- --host 0.0.0.0 --port 8080 --strictPort`.
- Its compiled production files live in /app/dist. Check a running image with:
  `docker exec frontend sh -lc 'grep -R -o "AI will identify\|Previewing" /app/dist 2>/dev/null | head'`
- Do not inspect /usr/share/nginx/html: this frontend is not an Nginx image.
- The loading spinner/labels only display while preview, confirmation, draft,
  or memory-promotion requests are in progress. `AI will identify the
  supported source type.` is the persistent visible change.
- EvidenceImportPanel is not self-registering. It must be imported and mounted
  by frontend/src/components/ImportWorkspace.tsx, and its `evidenceProps` must
  be created with useEvidenceImport() in frontend/src/App.tsx then passed to
  ImportWorkspace. An earlier transfer included the panel but omitted those
  parent files; that made the compiled app omit all new evidence UI strings.
- If the build contains the new string but the browser does not, open the
  Coder-forwarded port 8080 rather than backend port 8000 and hard-refresh or
  use a private window.

Backend image and trusted networking
-----------------------------------
- Backend base image:
  public-docker-grp.nexus.ngine.htd.gov.sg/python:3.13-slim
- Build argument: NGINE_ROOT_CA_CERT, containing the base64 company CA.
- SSL_CERT_FILE points to:
  /usr/local/share/ca-certificates/ngine-root.crt
- The Dockerfile retains config/pip.conf and config/debian.sources and installs
  Python dependencies from the Nexus PyPI proxy. Do not use public PyTorch or
  PyPI endpoints in the company Dockerfile.
- Keep TLS verification enabled.

AI coding conventions
---------------------
- Existing other-machine public exports are AITextClient, AIEmbeddingClient,
  and GraphExplanationService from backend/app/services/ai_model.
- Do not use or refer to Gemini names, clients, settings, provider labels, or
  migrations on this machine. This applies to source, tests, UI copy, logs,
  database defaults, and transfer files.
- AITextClient uses the OpenAI-compatible/LiteLLM endpoint, temperature=0,
  retry handling, and a request timeout. Do not add a token-limit setting only
  to control evidence chunking; chunk size is a separate ingestion setting.
- AIEmbeddingClient calls MXBAI without dimensions= and validates a 1024-value
  response before storage.
- Required Settings/.env names:
  AI_MODEL_API_KEY, AI_MODEL_BASE_URL, AI_MODEL_NAME, AI_VERIFIER_MODEL,
  AI_REQUEST_TIMEOUT_SECONDS=90, AI_EMBEDDING_MODEL=mxbai-embed, and
  AI_EMBEDDING_DIMENSIONS=1024. Existing optional model-output-limit settings
  may remain unset when the company client/server defaults are suitable.
- The exact GPTOSS/Qwen primary/verifier labels must match the working company
  gateway configuration; do not infer them merely from names. MXBAI remains the
  embedding model and provider metadata should use the neutral label `ai`.

Current company evidence transfer (2026-08-26)
------------------------------------------------
- Use `company_final_ai_mxbai_evidence_memory_upgrade_2026-08-26/` in this
  context folder as the only current transfer; earlier company archives and the
  obsolete Docling transfer folder were removed.
- It uses native PDF/DOCX/TXT extraction, mixed-DOCX review, 1024-vector schema
  scripts, and automatic memory-to-evidence-chunk provenance.
- Invalid or partial text-model section JSON must create editable unclassified
  review sections, not reject a document preview.
- Large incident-report drafts: `MEMORY_PIPELINE_MAX_SOURCE_CHARS=120000`
  was verified as the appropriate current prompt-input bound. It is separate
  from output-token configuration.
- Preview writes both a Postgres draft record and an upload file before
  confirmation. Mount the same named `evidence_uploads` volume at
  `/app/data/evidence_uploads` in backend and memory-worker. The current
  evidence service retires a reusable draft if that file is missing and emits
  a clear re-upload message for a stale source.

Postgres and graph storage
--------------------------
- Reported database container name: postgres.
- Reported Postgres user/database: postgres/postgres.
- Reported Postgres port: 5434.
- DSN form:
  postgresql://postgres:YOUR_URL_ENCODED_PASSWORD@127.0.0.1:5434/postgres
- Neo4j Bolt endpoint: bolt://127.0.0.1:7687.
- Named data volumes include cs-innovation_htx-postgres-data,
  cs-innovation_htx-neo4j-data, and cs-innovation_htx-neo4j-logs.

Frontend proxy correction for Coder deployment (2026-08-21)
-----------------------------------------------------------
- Symptom: Evidence preview reported `Expected JSON from ../8000/api/evidence/uploads/preview, but received text/html`.
- Cause: `VITE_API_ROOT=../8000/api` resolves under the frontend's port 8080 and Vite Preview returns its SPA HTML fallback. It does not target FastAPI on port 8000.
- Build with `VITE_API_ROOT=/api` and `VITE_AI_API_BASE=/api/ai` so browser requests use the Preview proxy.
- In the other-machine `frontend/vite.config.ts`, retain `base: "./"` and proxy `/api` for both `server` and `preview` to `http://127.0.0.1:8000`. Host networking makes that backend address correct from the Vite process:
  `const backendProxy = { "/api": { target: "http://127.0.0.1:8000", changeOrigin: true } };`
  Configure `server.proxy` and `preview.proxy` as `backendProxy`.
- This proxy covers every evidence endpoint, including `POST /api/evidence/uploads/preview`; no evidence-route-specific frontend proxy rule is needed.

Evidence worker and embedding operational state (2026-08-26)
------------------------------------------------------------
- `memory-worker` must run the combined worker. Its log result has two keys:
  `ingestion` for long-term-memory jobs and `evidence` for uploaded evidence
  jobs. Evidence jobs stuck at `queued`/`validation` indicate that the evidence
  queue is not being claimed, not a frontend polling failure.
- The working temporary demo configuration is
  `EVIDENCE_CHUNK_TOKEN_TARGET=150` and
  `EVIDENCE_CHUNK_TOKEN_OVERLAP=20`; recreate `backend` and `memory-worker`
  after changing these values.
- The current internal MXBai/LiteLLM endpoint is unhealthy for larger requests:
  a short health request returns 1024 dimensions, but a synthetic probe had
  unstable repeated results and 500 `Failed to fold embeddings stream` errors
  from 250 repeated-word units. Use the reduced setting only for the demo and
  raise the endpoint/proxy issue with the provider team.

Automatic graph-impact evidence retrieval (2026-08-26)
-------------------------------------------------------
- The local graph-chat workflow now expands a system-down/impact question into
  an approved evidence search containing the original question, the resolved
  system reference when available, and operational retrieval terms such as
  `mitigation actions`, `recommendations`, `action items`, and `maintenance
  procedures`. The user does not need to name the uploaded report.
- Graph impact remains the primary answer. Evidence may supplement it only
  with directly relevant, cited content. The agent prompt prohibits a bare
  `refer to the maintenance plan/report` response and requires a summary of
  returned report facts or actions instead.
- Apply the provider-neutral files in
  `../transfers/company_automatic_impact_evidence_retrieval_2026-08-26.zip`
  after the base company transfer, then rebuild the shared backend image and
  force-recreate `backend` and `memory-worker`. Do not overwrite the company
  AI client/configuration code while merging the overlay.

Historical-memory verifier update (2026-08-31)
----------------------------------------------
- Transfer:
  `../transfers/company_historical_memory_verifier_code_overlay_2026-08-31.zip`.
- It combines the advisory recall-verifier fix with the final-answer historical
  evidence fix. Explicitly irrelevant recall is blocked; plausible unknown or
  omitted relevance judgments remain `unverified` advisory context.
- Recalled memory now carries structured incident details, source timestamp,
  and evidence references to the final verifier. A claim may be retained only
  when it is explicitly historical and those retrieved fields directly support
  it. Current outage, cause, impact, and dependency-topology claims still need
  current graph/tool evidence.
- The supplied verifier files use the existing provider-neutral `AITextClient`
  and the configured `AI_VERIFIER_MODEL`; retain the company Qwen, GPT-OSS,
  MXBAI, and 1024-vector setup. Do not copy the local AI client or `.env`.
- Apply as a source overlay after comparing files, then run the targeted tests
  and rebuild/recreate only `backend` and `memory-worker` using the safe Coder
  commands above.
