OTHER-MACHINE CONTEXT PACKAGE — 2026-08-26

Purpose
-------
This folder is a portable handoff for the separate company/Linux Coder machine.
It is not a replacement for the current Windows/Gemini workspace.

Contents
--------
- context.txt: consolidated history, decisions, commands, and known issues.
- other_machine_environment.txt: current company runtime, routes, container,
  CA/Nexus, database, frontend, and build facts.
- company-machine-readme/README.md: company-adapted project README with Coder
  bootstrap, safe Compose, 1024-vector SQL setup, and verification guidance.
- company_final_ai_mxbai_evidence_memory_upgrade_2026-08-26/: required base
  company transfer. Its `evidence_memory_upgrade/README.md` is the deployment
  reference; `mxbai_token_limit_probe/` contains the optional diagnostic tool.
- company_context_update_2026-08-28_reliable_memory_drafts/: additive source
  overlay for bounded long-document memory drafts, draft-stage repair retries,
  focused tests, and the current prototype video script.
- ../transfers/company_evidence_ui_status_fix_2026-08-26.zip: additive
  frontend layout and terminal-status overlay.
- ../transfers/company_automatic_impact_evidence_retrieval_2026-08-26.zip:
  additive backend overlay for automatic graph-impact/evidence retrieval.
- ../transfers/company_historical_memory_verifier_code_overlay_2026-08-31.zip:
  additive provider-neutral backend overlay for advisory recall evaluation and
  evidence-backed historical incident verification.

Current verified state
----------------------
1. The current transfer uses model-free PDF/DOCX/TXT extraction. It does not
   require Docling, Hugging Face, or local model assets. Text-based PDFs and
   DOCX work; OCR-heavy/scanned PDFs and reliable PDF table reconstruction
   remain out of scope.
2. The frontend itself built successfully. It is a Vite Preview service on
   port 8080; its compiled files are under /app/dist, not Nginx's usual path.
   The first transfer omitted App.tsx and ImportWorkspace.tsx, so the evidence
   panel was unmounted. The current change bundle includes both parent files.
3. Cleaning Podman images also removes the locally-built Postgres and Neo4j
   images. If `docker compose up` tries to pull
   `localhost/system-dependency-postgres:local` or
   `localhost/system-dependency-neo4j-direct:5.26.12`, run:
   `docker compose build --no-cache postgres neo4j`, then
   `docker compose up -d --force-recreate`.
4. Do not run volume-deletion commands. Postgres and Neo4j use named Podman
   volumes, which survive the documented rebuild commands.
5. Evidence uploads must use one shared named `evidence_uploads` volume,
   mounted at `/app/data/evidence_uploads` in both backend and memory-worker.
   The current transfer retires stale preview records whose upload file no
   longer exists instead of reusing them.
6. For company backend or memory-worker source changes, do not rely on a
   simple restart. Build the shared image without cache and explicitly replace
   both consumers while preserving dependencies and volumes:
   `docker compose build --no-cache backend`, then
   `docker compose up -d --force-recreate --no-deps backend memory-worker`.
   Verify the live worker source includes both `ingestion_results` and
   `evidence_results`; see `context.txt` for the verification command.
   The company `podman-compose 1.0.6` wrapper does not support Docker Compose
   `--rmi`, `ps -a`, or `images` options; use direct, project-scoped Podman
   commands for image cleanup when necessary.
7. The combined worker must process both `ingestion` and `evidence` queues.
   Its constructor must set `self.evidence_service`, and every runnable worker
   entry point must inject `EvidenceService()`. A worker log showing only
   `ingestion` leaves evidence jobs queued at validation. See `context.txt`
   for the code invariant and the safe live-code verification command.
8. The temporary validated MVP evidence configuration is
   `EVIDENCE_CHUNK_TOKEN_TARGET=150` and
   `EVIDENCE_CHUNK_TOKEN_OVERLAP=20`. It is a workaround for the current
   MXBai/LiteLLM endpoint instability, not a confirmed model input limit.
   The endpoint still needs provider-side investigation before production use.
9. System-down impact questions should automatically combine graph impact with
   evidence retrieval; users do not need to name the uploaded report. The
   graph answer remains primary, and report actions must be summarized with
   citations rather than returned as a generic plan referral.
10. The historical-memory verifier fix is available in
    `../transfers/company_historical_memory_verifier_code_overlay_2026-08-31.zip`.
    It was verified locally against the reported rejection behavior: relevant
    retrieved incident details may support explicitly historical claims, while
    graph data and graph tools remain required for any current-state claim.

Company-code rule: use the existing AITextClient/AIEmbeddingClient, Qwen/GPT-OSS
text routing, and MXBai 1024-dimensional embeddings. Do not introduce Gemini
names, clients, settings, metadata labels, or migrations on the company
machine. No real credentials, certificate contents, JSON files, or dependency
lockfiles are included in this context package.
