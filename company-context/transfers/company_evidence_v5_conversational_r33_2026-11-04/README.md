# Evidence R33: V5 conversational retrieval and evidence sufficiency

Prepared November 4, 2026. Additive, **not cumulative**. Seven production
Python files plus this local handoff README; no tests or deployment helpers.

## Required company baseline

Apply over evidence **R32 (V4)** and its merged prerequisites: evidence R5–R19,
R22 (incorporates R20/R21), R23/R24, R29/R30/R31; AI-agent R1–R6; and Docling
R9/R10 or verified equivalent source. Retain the separate R25–R28 evaluator.
Also retain chat-continuity **R1/R3**: this overlay preserves R3's semantic
session-context selection and prompt changes; it does not install that family.
Optional superseded chat-continuity R2 is not required.

The five replacement files carry their already merged baseline behavior,
including company JSON parsing, diagnostics, R6 tools/verifier and R3 prompts.
Earlier revisions are prerequisites, not bundled installations. Existing
provider-neutral clients, model assignments, private configuration and TLS stay
under the live checkout's control. No new settings or dependencies are needed.

## Files to compare and copy

```text
backend/app/services/ai_agent/conversation_retrieval.py
backend/app/services/ai_agent/evidence_sufficiency.py
backend/app/services/ai_agent/constants.py
backend/app/services/ai_agent/workflow_state.py
backend/app/services/ai_agent/langgraph_workflow/nodes.py
backend/app/services/ai_agent/langgraph_workflow/workflow.py
backend/app/services/graph/graph_chat_support.py
```

The first two files are new. Compare the other five with the live files,
especially JSON parsing, diagnostics and chat-context prompt changes. Merge any
newer/conflicting live edits instead of overwriting them. This is the reconciled
November 3 company candidate plus R33, not a fresh export from your live Coder.

## Local computer: extract and prepare individual files

Extract the ZIP into a separate local folder outside every project checkout.
Keep this README locally. The seven production paths start directly at
`backend/`; do not add the transfer folder name to their destination paths.
No filenames need conversion; this package contains no JSON files.

## Remote NGINe Coder: compare, copy, then rebuild

ZIP upload/remote unzip is not required. Copy/paste the extracted individual
files or their full contents into Coder, preserving the seven relative paths.
Stage loose files outside the live checkout first when practical, compare with
the live checkout, then merge/apply only the listed paths. Save Python as UTF-8.

Run commands below from the **verified company checkout root**, historically
`/home/coder/projects/cs-innovation`; confirm the actual path first:

```sh
pwd
git status --short
```

Before rebuilding, scan active source for forbidden provider-specific code:

```sh
rg -n 'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' backend/app backend/requirements.txt backend/.env.example frontend/src
```

Expected: no active-source matches (`rg` exits 1 for no matches). Resolve any
active-source match before rebuilding. No match was found in the prepared
company candidate. Do not copy local Windows model clients or configuration.

Build the shared backend image and recreate its three consumers individually
for the company Podman Compose wrapper:

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
curl --fail http://127.0.0.1:8000/health
docker compose ps
```

Verify imports in the rebuilt backend:

```sh
docker compose exec -T backend python -c "from app.services.ai_agent.conversation_retrieval import prepare_retrieval_context; from app.services.ai_agent.evidence_sufficiency import EvidenceSufficiency; from app.services.ai_agent.langgraph_workflow.workflow import LangGraphInvestigationAgentRunner; print('R33 imports OK')"
```

Compare running image IDs for backend and both workers using the existing
operator runbook. No frontend rebuild, database migration, document refresh,
re-embedding or index rebuild is required for this chat-only change.

## Verify the behavior in the application

1. Ask about a known incident document, then ask "How was it resolved?".
   Confirm the current question is retained and the executed search query
   identifies the incident subject. `retrievalContext` records both wordings.
2. Start a new question about another system. Confirm previous source/system
   filters are not silently inherited.
3. Ask for a documented recovery procedure and current downstream dependencies.
   Confirm document facts cite passages and current dependency claims have a
   graph result. The agent must resolve approximate system names when needed.
4. Inspect `evidenceSufficiency` and the `evidence_sufficiency` orchestration
   entries: answered parts cite successful tool steps; missing parts and source
   failures remain explicit. At most two extra coverage lookups may be scheduled,
   without repeating identical calls or exceeding the global tool budget.
5. For a question with unavailable evidence, confirm a supported partial answer
   states the precise gap. Failed searches must not become a claim that no data
   exists. Clients omitting the assessment remain `not_provided` and use the
   existing verifier path; that is not proof of structured-coverage acceptance.

## Local verification and status

The reconciled company snapshot passed **156 offline tests** covering V5,
agent/writer/verifier flow, shared search, session memory, existing graph chat,
semantic context selection and V4 retrieval. Tests remain in the snapshot,
including `backend/tests/test_conversational_retrieval.py`; they are excluded
from this ZIP. Package CRC, inventory, source-byte equality and provider scans
are checked locally before delivery.

Prepared only: sending, copying, rebuild, live-model quality and company
acceptance are not confirmed. Coverage checks validate provenance; semantic
claim-to-citation grounding beyond the current verifier remains V6 work.
