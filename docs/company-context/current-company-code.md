# Current company code reference

`company_code/` is the current, source-only company reference snapshot. It was copied from the full current repository working tree on 2026-09-01, because the user confirmed that working tree is the newest company code candidate.

The snapshot includes:

- `backend/`: FastAPI application, model/client integration, evidence and graph services, worker, migrations, scripts, and tests.
- `frontend/`: Vite/React application, API clients, evidence import UI, graph UI, and Dockerfile.
- Root deployment files: `compose.yaml`, `docker-compose.database.yml`, examples, and project documentation.

The current changes include the provider-neutral model-client transition (`ai_clients.py` replacing the removed Gemini client module), corresponding graph chat, evidence, memory, evaluation, migration, test, and documentation updates. They also include the RAG evaluation harness under `backend/app/evaluation_test/evidence_rag/` and `backend/tests/test_evidence_rag_evaluation.py`.

This is a reference mirror, not a Git checkout and not a deployment artifact. Before applying a change to `/home/coder/projects/cs-innovation`, compare the company file with this snapshot and use the newest compatible material. Do not overwrite the company `.env`, certificates, or provider configuration.
