# Company handover R3 + V5 evidence R35 - November 6, 2026

This delivery contains the complete current handover/ folder, supporting docs/
guides and structure.md, plus seven V5-only backend files. Interview material
and RAG V6/R34 code, configuration, feedback SQL, UI and upgrade instructions are
excluded. The CSV sample has six columns, no ID column, and System A through E.
Historical Docling/database "v6" references mean a different version, not RAG V6.

## Revision scope and prerequisites

Handbook R3 is cumulative for documentation over handover R1/R2 and incorporates
the revised CSV guide/sample from CSV guide R1. It does not replace R2 scripts
or migrations. No earlier documentation ZIP is required.

Evidence R35 is V5-only: it incorporates all seven production files from R33,
plus the later historical-incident/outage advice prompt amendment in constants.py.
It does not require or incorporate R34/V6. R33 need not be applied separately.
The live checkout must already have R32/V4 and its merged evidence R5-R19,
R22 (R20/R21), R23/R24, R29/R30/R31, AI-agent R1-R6, Docling R9/R10 and
chat-continuity R1/R3 baseline or verified equivalent behavior. Retain evaluator
R25-R28. Those prerequisites are not bundled installations; compare live source.
Do not apply this V5-only overlay if the live checkout already has V6: merge
against that newer implementation instead of overwriting it.

The exact destination inventory is recorded in the local transfer ledger; the
archive's preserved paths are the copy scope. All seven code paths are:

- backend/app/services/ai_agent/conversation_retrieval.py
- backend/app/services/ai_agent/evidence_sufficiency.py
- backend/app/services/ai_agent/constants.py
- backend/app/services/ai_agent/workflow_state.py
- backend/app/services/ai_agent/langgraph_workflow/nodes.py
- backend/app/services/ai_agent/langgraph_workflow/workflow.py
- backend/app/services/graph/graph_chat_support.py

Company-specific JSON parsing, diagnostics, session-context behavior and model
settings are preserved. No dependencies or new environment settings are needed.
No tests, migration, actual .env, certificates or generated artifacts are shipped.

## Local computer: extract

Unzip locally into a separate folder outside every checkout; keep the ZIP and
this transport README locally. No filenames need conversion. Do not copy this
README over the project root README.md. No ZIP upload or remote unzip is needed.

## Remote NGINe Coder: compare and copy individual files

Confirm the actual checkout (historically /home/coder/projects/cs-innovation).
Stage loose files outside it when practical. Compare each destination and merge
newer/conflicting live edits. Copy/paste individual files or full contents into
Coder at the extracted relative paths, creating directories as needed.
The documentation overlay deletes no old files; use handover/code-changes.md
rather than an old handover/future-changes.md copy.

If copying only documentation, no rebuild is needed. After copying backend V5
code, run from the verified Coder checkout root:

```sh
pwd
git status --short
rg -n 'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' backend/app backend/requirements.txt backend/.env.example frontend/src
```

The provider scan should have no active-source matches (rg exits 1 for no matches).
Preserve private model assignments, TLS/Nexus configuration and named volumes.
Resolve any active-source matches before building. Use the storage procedure in
handover/code-changes.md if image space is insufficient; do not remove volumes.

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
curl --fail http://127.0.0.1:8000/health
docker compose ps
docker compose exec -T backend python -c "from app.services.ai_agent.conversation_retrieval import prepare_retrieval_context; from app.services.ai_agent.evidence_sufficiency import EvidenceSufficiency; from app.services.ai_agent.langgraph_workflow.workflow import LangGraphInvestigationAgentRunner; print('V5 imports OK')"
```

No frontend rebuild, migration, source refresh, re-embedding or index rebuild is
required. Compare running image IDs for backend and both workers via the handbook.
Check a known incident followed by "How was it resolved?", a topic change and a
mixed graph/document question. Inspect retrievalContext, toolTrace and structured
evidenceSufficiency. Historical incident advice must cite support and remain
separate from current observed graph facts. Missing evidence must remain explicit.

## Audit and source authority

The company snapshot's documentation is synchronized to this delivery. Its main
runtime tree retains the already prepared V6 candidate; it has not been reverted.
To exclude V6, R35's six unchanged code files come from the verified retained
R33 source (also byte-identical to Git HEAD cbaa2f49a99590ce7be1269c1a7cb76bb319514d).
The amended constants.py exactly matches the current company snapshot. V5 was
verified in a separate checkout of that pre-V6 company baseline with the seven
R35 files overlaid. This deliberate older-baseline selection must not be mistaken
for byte equality to the six V6-modified files in the latest snapshot.

The audit compared local source, the company snapshot and transfer history.
Company reachability, provider/TLS, Docling, multi-source promotion, evaluator
isolation and semantic routing are intentional differences and were preserved.
The older company evidence fresh-install SQL differs from the local file;
company dated preparation/parent migrations provide those upgrades. No SQL ships.
A local V6 workflow-edge edit is absent from the recorded R34 member list and
needs separate V6 review; it is excluded here. No other independent runtime gap
was established by this comparison. V5/R33 had no confirmed sending, so it is
included here at your request. No live checkout was available to prove what was
copied or deployed on the company machine. This package is prepared, not sent
or confirmed deployed.
