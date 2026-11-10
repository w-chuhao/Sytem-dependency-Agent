# Evidence R36 — remove V6 and restore V5

Prepared November 6, 2026 at the user's explicit request. V6/R34 is withdrawn;
claim-level verification/feedback is a suggestion only, not current functionality.
This is a narrow rollback overlay, not a full application or handbook export.

## Baseline and preserved behavior

Targets R34's changed paths on top of V5/R33, or the equivalent merged company
baseline. R35 was a separately prepared V5-only handoff whose combined delivery
was cancelled; installing it is not a prerequisite for this rollback. The seven
V5 files in the current candidate were independently checked against that baseline.
Keep the later historical-incident prompt amendment in ai_agent/constants.py;
R36 does not replace that unchanged file.

Requires the existing R32/R31/R30/R29, R23/R24, R22 (R20/R21), evidence R5-R19,
AI-agent R1-R6, Docling R9/R10/R11 and chat-continuity R1/R3 behavior or verified
merged equivalents. Retain retrieval evaluator R25-R28, graph/workspace, CSV,
minimal environment examples R5 and other later unrelated work. These prerequisites
are not bundled installations. Company provider-neutral clients, JSON handling,
semantic session context, current model/budget/TLS settings and all data are retained.

Removed: V6 claim-block gate/evidence registry, status/advisory labels, feedback
buttons/API/storage creation, response feedback identities and the separate V6
investigation evaluator. The earlier V5 answer verifier, document citations,
conversation query hints, evidence sufficiency and bounded tools remain.

## Copy and remove files (remote Coder after local extraction)

Unzip on your local computer into a separate folder outside all checkouts. Keep
the ZIP and this transport README locally. Compare the listed individual files
with the live Coder checkout and merge newer unrelated edits before copying.
Copy/paste full files at their preserved relative paths. No JSON rename is needed.

After reviewing each path for edits made since R34, remove only the V6 feature
files listed below in the Coder editor. A replacement-only overlay is insufficient
because the old modules would remain. Preserve unrelated files; no database or
volume deletion is part of these source removals.

V6 production files to remove if present:

- `backend/app/evaluation_test/investigation/__init__.py`
- `backend/app/evaluation_test/investigation/runner.py`
- `backend/app/evaluation_test/investigation/scoring.py`
- `backend/app/repositories/chat_feedback_repository.py`
- `backend/app/services/ai_agent/grounding/__init__.py`
- `backend/app/services/ai_agent/grounding/contracts.py`
- `backend/app/services/ai_agent/grounding/fallback.py`
- `backend/app/services/ai_agent/grounding/registry.py`
- `backend/app/services/ai_agent/grounding/rendering.py`
- `backend/app/services/ai_agent/grounding/service.py`
- `backend/app/services/ai_agent/grounding/workflow.py`
- `backend/app/services/graph_chat/feedback.py`
- `backend/migrations/20261105_chat_response_feedback.sql`
- `frontend/src/components/chat/ChatGrounding.tsx`
- `frontend/src/hooks/useResponseFeedback.ts`

If full snapshot tests were copied rather than the original narrow package,
remove these withdrawn V6-only test files too (tests are not bundled here):

- `backend/tests/test_claim_grounding.py`
- `backend/tests/test_chat_feedback.py`
- `backend/tests/test_chat_feedback_postgres.py`
- `backend/tests/test_investigation_evaluation.py`
- `frontend/src/components/chat/ChatGrounding.test.tsx`
- `frontend/src/hooks/useResponseFeedback.test.ts`

Delete now-empty grounding/investigation feature directories if convenient;
do not delete the broader ai_agent or evaluation_test packages. Remove obsolete
V6-only test fixtures importing/setting RAG_GROUNDING_MODE if they were copied;
keep V5 tests and independent offline shared-search/router isolation.

## Rebuild in the verified remote company checkout root

After applying the source files/removals, use the existing build/storage procedure:

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
docker compose build frontend
docker compose up -d --force-recreate --no-deps frontend
curl --fail http://127.0.0.1:8000/health
```

Preserve named database/upload volumes and private configuration. This changes
code, so changing .env/restarting alone does not complete the rollback.
RAG_GROUNDING_MODE is obsolete and may be removed from a private env file; a
leftover entry is ignored. Keep current API keys/URLs, model routes, token budgets,
embedding dimensions, Postgres DSN and generated Docling records unchanged.

No SQL rollback, feedback-data deletion, document refresh, search backfill,
re-embedding or index rebuild is required. If R34's feedback table was created,
leave it unused; do not drop it just to roll back application code. The included
backend SQL file is the corrected fresh-install schema, not a migration to rerun
on existing data. Existing chat-history JSON can retain old extra fields.

## Acceptance and limitations

Local backend: 545 passed, 2 skipped; company backend: 639 passed, 9 skipped.
Both frontends: 25 tests, TypeScript and production builds passed. Restored runtime
files match the verified pre-V6 Git baseline; all seven V5 files also match the
independently prepared V5 source, including the later prompt amendment. Tests
remain in the snapshot, outside this ZIP. No provider/client/dependency changes.

In Coder check graph/document/history questions, correct paraphrases, preserved
recommendations, saved-chat replay, highlighting and CSV preview/apply. V6 badges,
advisory prefixes and feedback buttons should be absent. Original V5 verification
behavior remains. Live source comparison, container/model/browser acceptance and
any remote installation remain unverified; this package performs no deployment.

## Exact replacement destination paths

- `backend/app/api/graph_ai_routes.py`
- `backend/app/core/config.py`
- `backend/app/repositories/postgres_session_repository.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
- `backend/app/services/ai_agent/run_context.py`
- `backend/app/services/ai_agent/workflow_state.py`
- `backend/app/services/graph/graph_chat_support.py`
- `backend/app/services/graph_chat/chat_service/direct_tools.py`
- `backend/app/services/graph_chat/chat_service/service.py`
- `backend/app/services/graph_chat/chat_service/verification.py`
- `backend/app/services/memory/coordinator.py`
- `backend/app/services/memory/short_term/session_memory.py`
- `backend/migrations/README.md`
- `backend/migrations/company_backend_memory_schema_2560.sql`
- `docs/ai-agent-architecture.md`
- `docs/ai/claim-grounding.md`
- `docs/ai/conversational-retrieval.md`
- `docs/ai/retrieval-evaluation.md`
- `docs/app/docling-trial.md`
- `docs/architecture/document-conversion.md`
- `docs/future-rag-improvements.md`
- `docs/index.md`
- `docs/rag/plan-b/implementation-sequence.md`
- `frontend/src/api/aiApi.ts`
- `frontend/src/components/chat/ChatPanel.tsx`
- `frontend/src/graph/types.ts`
- `frontend/src/styles/chat.css`
- `handover/code-changes.md`
- `handover/environment-examples/README.md`
- `handover/future-changes.md`
- `handover/quality/testing-and-search-evaluation.md`
