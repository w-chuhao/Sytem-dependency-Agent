# Current company code reference

September 7 adds targeted routing/parser/diagnostic edits to the snapshot, not
a full live refresh. See [the session handover](current-session-2026-09-07.md)
for confirmed runtime evidence, test limitations, and the proposed live-only
`generate_text` replacement. In particular, the snapshot text client still
uses an older SDK path and must not overwrite the deployed client.

`company_code/` is the current, source-only company reference snapshot. It was copied from the full current repository working tree on 2026-09-01, because the user confirmed that working tree is the newest company code candidate.

The snapshot includes:

- `backend/`: FastAPI application, model/client integration, evidence and graph services, worker, migrations, scripts, and tests.
- `frontend/`: Vite/React application, API clients, evidence import UI, graph UI, and Dockerfile.
- Root deployment files: `compose.yaml`, `docker-compose.database.yml`, examples, and project documentation.

The current changes include the provider-neutral model-client transition (`ai_clients.py` replacing the removed Gemini client module), corresponding graph chat, evidence, memory, evaluation, migration, test, and documentation updates. They also include the RAG evaluation harness under `backend/app/evaluation_test/evidence_rag/` and `backend/tests/test_evidence_rag_evaluation.py`.

The active Qwen embedding migration changes the runtime default to
`Qwen/Qwen3-Embedding-4B` with 2560 dimensions. All retrieval embedding
columns use `halfvec(2560)` with cosine HNSW indexes; ordinary `vector(2560)`
cannot retain an HNSW index. Migration 010 clears only rebuildable vectors,
and the supplied re-embedding script restores them from preserved text.

The snapshot's `backend/app/core/config.py` is not proof of the live
provider-neutral configuration. A 2026-09-03 live graph-chat run used
`deepseek-v4-flash` and exposed that its deployed `AITextClient` reads
`ai_model_max_output_tokens`, while the copied config shape lacked that
attribute and still contained Gemini-oriented defaults. Treat the live
`ai_clients.py` and `config.py` as a matched deployment unit; reconcile the
config with the provider-neutral client before copying either file from this
snapshot or an archive.

For graph chat, `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
and its companion `edges.py` are a coupled unit: the runner inherits
`LangGraphWorkflowEdgeMixin`, which supplies `_should_start_with_evidence`.
Do not apply an old `workflow.py` transfer independently of its matching edge
mixin. The 2026-09-01 corrective transfer restores only `edges.py` for a live
checkout already affected by that incomplete historical overlay.

This is a reference mirror, not a Git checkout and not a deployment artifact. Before applying a change to `/home/coder/projects/cs-innovation`, compare the company file with this snapshot and use the newest compatible material. Do not overwrite the company `.env`, certificates, provider configuration, or the company-local `evaluation_cases.json` containing uploaded-evidence IDs.
