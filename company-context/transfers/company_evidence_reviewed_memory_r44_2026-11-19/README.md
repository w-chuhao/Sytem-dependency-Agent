# R44: reviewed learning and temporary AI overviews

Prepared November 19, 2026. Additive/non-cumulative overlay: 30 production files
and six owning guides. Requires R43 on R42 and their recorded company baseline:
restored V5/R33, R38 (includes R37), R36 first if withdrawn R34/V6 is installed,
Evidence R5-R19/R22 (R20/R21)/R23/R24/R29-R32, AI-agent R1-R6, chat continuity
R1/R3 and compatible Docling R9-R11, or verified equivalent merged behavior.
Cancelled R35 is not required; evaluator R39-R41 remains independent. Earlier
pending archives are retained. This is not a complete checkout or rollback copy.

## Resulting behavior

- Generate AI overview is an explicit, temporary preview, with company multi-source
  selection preserved. Source/file selection changes or leaving the screen clear it.
  It never writes memory, session/source metadata, embeddings or search projections.
  Legacy memory-draft POST/response stays compatible; promotion always returns 410.
- Learning requires added insight across two distinct incidents, a scoped conditional
  pattern across three, or an attributed concrete user outcome not yet documented.
  Code checks source scope/quotes/counts and exact duplicates; humans confirm case
  independence, source support, novelty/usefulness or outcome/documentation status.
  Passing evaluations remain pending_review. Explicit review approval is mandatory.
- Legacy rows remain stored but excluded from recall/indexing until re-curated.
  Review shows original quotations/cases/dates/conditions/uncertainties or attributed
  user statements. Reviewers can link later active KB sources and supersede outcomes.
- Documents are searched independently; at most two approved memories supplement
  a question. Failed memory retrieval preserves document results. Postgres filters,
  vector fallback, index rechecks and projection reconciliation require the same
  policy approval. A stale OpenSearch copy cannot bypass those checks.
- Conditional original-source lookup accepts only current-run recalled memory IDs:
  two calls/six passage anchors within the normal tool budget, scoped active-source
  checks, cache reuse, no extra RAG search/model. Writer/verifier receive source
  outcomes and omissions. Missing originals allow attributed summary-level history
  only, never unsupported procedural details/actions.
- Existing JSONB/references/statuses are reused: no migration or new dependency.
  Handover assigns authentication/authorization design to the incoming team: trusted
  identity and team scope, API/tool/job permissions, review roles, audits and tests.
  No auth runtime is installed; browser IDs are attribution, not authorization.

## Local extraction and individual-file copy

On the company laptop, unzip into a separate local folder outside project checkouts.
Keep the ZIP and this README locally. In remote NGINe Coder, confirm the checkout
and prerequisites, stage loose files outside it where practical, and compare each
listed destination. Merge newer/conflicting live edits before copying complete
individual files or their contents at these preserved paths:

- `backend/app/api/evidence_routes.py`
- `backend/app/api/graph_ai_routes.py`
- `backend/app/repositories/evidence_repository.py`
- `backend/app/repositories/ingestion_pipeline_repository.py`
- `backend/app/repositories/long_term_memory_repository.py`
- `backend/app/services/ai_agent/constants.py`
- `backend/app/services/ai_agent/evidence_sufficiency.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/run_context.py`
- `backend/app/services/ai_agent/tools/evidence_search.py`
- `backend/app/services/ai_agent/tools/knowledge_search.py`
- `backend/app/services/ai_agent/tools/long_term_memory.py`
- `backend/app/services/ai_agent/tools/memory_schemas.py`
- `backend/app/services/ai_agent/tools/tool_metadata.py`
- `backend/app/services/evidence/service.py`
- `backend/app/services/knowledge/service.py`
- `backend/app/services/memory/coordinator.py`
- `backend/app/services/memory/ingestion/pipeline.py`
- `backend/app/services/memory/long_term/admission.py`
- `backend/app/services/memory/long_term/curation.py`
- `backend/app/services/memory/long_term/retrieval/service.py`
- `backend/app/services/memory/long_term/service.py`
- `backend/app/services/memory/long_term/source_evidence.py`
- `backend/app/services/shared/constants.py`
- `frontend/src/api/aiApi.ts`
- `frontend/src/api/evidenceApi.ts`
- `frontend/src/components/MemoryReviewWorkspace.tsx`
- `frontend/src/components/import/EvidenceImportPanel.tsx`
- `frontend/src/graph/types.ts`
- `frontend/src/hooks/useEvidenceImport.ts`
- `docs/ai/current-memory.md`
- `docs/ai/current-graph-chat.md`
- `docs/ai/conversational-retrieval.md`
- `handover/README.md`
- `handover/ai/investigation-workflow.md`
- `handover/roadmap/future-platform.md`

Copy backend and frontend together: approval requests now supply confirmations.
Save UTF-8/LF. Company provider clients, settings, TLS/private configuration, semantic
session selection, graph semantics and R42 context caps remain. No JSON renaming,
remote ZIP upload/unzip, installer or helper is needed. Tests remain in the local
company snapshot and are excluded from this ZIP.

## Rebuild in remote Coder

After manual comparison/copy, run from the verified Coder checkout root. These are
instructions; no live company rebuild, index operation or deployment ran here:

```sh
docker compose build --no-cache backend
docker compose build --no-cache frontend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
docker compose up -d --force-recreate --no-deps frontend
curl --fail http://127.0.0.1:8000/health
```

Recreate consumers separately for Podman Compose 1.0.6; retain all named volumes.
No private settings change or Postgres migration is required. Recall immediately
blocks legacy rows. After a reviewed rollout, the existing optional memory-index
reconciliation command removes stale projected copies without changing Postgres
memory validity or uploaded documents:

```sh
docker compose exec backend python -m app.services.memory.long_term.opensearch_backfill --apply
```

## Validation and acceptance

Offline backend checks: local 638 passed/2 skipped, company 732 passed/9 skipped.
Each frontend: 26 tests, typecheck and production build passed. Company frontend
was checked in an isolated local copy using installed local dependencies; private
registry/container parity needs a live check. Known notices: LangGraph deprecation
and Vite bundle size. No private production data/logs or live model calls were used.
Tests establish lifecycle, provenance, bounds and contracts, not answer-quality
improvements, semantic novelty or model compliance.

Before rollout, compare fixed real investigations: document-only history, useful
cross-case insight, duplicate reports about one incident, scoped recurring pattern,
attributed outcome, missing/stale originals, follow-up and fallback. Check no memory
job from overview, promotion 410, confirmations/stale-source blocks, legacy exclusion
with stale index entries, document search alongside memory and memory failures,
source call/anchor bounds and coverage disclosure. Assign review ownership before
wider production use. Exact candidate uncommitted; sending, live source conflicts,
container build/deployment and real-model compliance remain unverified.
