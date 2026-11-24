# R42: bounded context assembly for company graph chat

Prepared November 19, 2026. Additive/non-cumulative overlay: 16 runtime Python
files and three owning guides, plus this local-only README. This is a source
candidate, not proof of what is installed in remote NGINe Coder.

The assembler bounds complete prompts for the investigation agent, answer writer,
final verifier and existing chat fallback generation. It preserves provenance,
marks omissions, keeps historical memory separate, and saves content-free
selection diagnostics outside displayed conversation history. No extra model
calls, frontend changes, dependencies, SQL migrations, data refresh, re-embedding
or search-index rebuild are required.

## Required baseline

Use the restored company V5/R33 baseline with its earlier Evidence R5-R19,
R22 (incorporates R20/R21), R23/R24, R29-R32, AI-agent R1-R6, chat-continuity
R1/R3 and compatible Docling R9-R11, or verified equivalent merged source.
Retain R38 answer-presentation behavior (R38 incorporates R37); its prompt/UI
files are not bundled here. If withdrawn R34/V6 is present, apply the separate
R36 restoration first. Cancelled R35 is not a prerequisite. Retain existing
R25-R28 evaluator changes; R39-R41 evaluator updates are independent and are
neither required nor bundled. R42 does not replace those packages or deliver a
full application. Relevant earlier behavior is retained only in the listed
whole-file replacements; other prerequisite files must already exist.

Company semantic session-context selection, tolerant JSON extraction, provider
clients/retries, model/output budgets and unavailable-response behavior are
preserved. Keep live .env files, URLs/keys, CA certificates, TLS/Nexus setup,
embedding dimensions, Compose files and named volumes unchanged.

## Local extraction and manual Coder copy

On the company laptop, unzip into a separate local folder outside all project
checkouts. Keep the ZIP and this root README locally; no ZIP upload or remote
unzip is needed. No local commands or filename conversions are required.
There are no JSON transport files.

In remote NGINe Coder, confirm the actual checkout path (the historically observed
/home/coder/projects/cs-innovation may differ). Where practical, stage the loose
files outside that checkout. Compare every listed destination with the live
file before copying; merge newer/conflicting live edits rather than overwriting
them. Create missing directories and copy/paste complete individual files at
these exact repository-relative paths, saving Python files as UTF-8/LF:

- `backend/app/core/config.py`
- `backend/app/services/ai_context/__init__.py`
- `backend/app/services/ai_context/assembler.py`
- `backend/app/services/ai_context/diagnostics.py`
- `backend/app/services/ai_context/policy.py`
- `backend/app/services/ai_context/records.py`
- `backend/app/services/ai_context/rendering.py`
- `backend/app/services/ai_context/selection.py`
- `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/workflow_state.py`
- `backend/app/services/ai_model/ai_clients.py`
- `backend/app/services/graph/graph_chat_support.py`
- `backend/app/services/graph_chat/chat_service/service.py`
- `backend/app/services/graph_chat/tool_explanations.py`
- `backend/app/services/memory/coordinator.py`
- `docs/ai/current-graph-chat.md`
- `docs/ai/current-memory.md`
- `handover/ai/investigation-workflow.md`

Copy all seven ai_context modules together with all integration files before
rebuilding. Do not copy this README into the repository. Earlier packages,
local .codex skills, company context, tests, private data and credentials are
not included.

## Rebuild in remote Coder

Run only in the verified remote Coder checkout root, after comparing and applying
all files. These commands were not executed against your company environment.
The docker compose wrapper is Podman Compose 1.0.6; recreate each consumer
separately using the established handbook sequence:

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
curl --fail http://127.0.0.1:8000/health
docker compose ps
docker compose logs --tail=100 backend
```

All three consumers share the backend image. If storage prevents rebuilding,
follow handover/code-changes.md's existing storage procedure before retrying;
retain volumes and configuration. No frontend rebuild is needed.

Optional positive settings default to AI_CONTEXT_AGENT_MAX_BYTES=65536,
AI_CONTEXT_WRITER_MAX_BYTES=98304, AI_CONTEXT_VERIFIER_MAX_BYTES=131072 and
AI_CONTEXT_FALLBACK_MAX_BYTES=65536. No private .env edit is required. These are
UTF-8 prompt-byte caps, not output-token budgets or model-window guarantees.

## Verify after applying

Check a simple graph lookup, an investigation using documented/historical
sources, a same-session follow-up with an implicit subject, and an explicit
new-topic question. Confirm company context selection and existing unavailable
responses behave as before. Inspect ai_context_assembly JSON lines: stages,
callSequence, policyVersion, finalBytes/maxBytes, and omission reasons. Prompts
must remain within their stage cap; reduced results must not be described as
complete. Verifier input must retain the full candidate answer/explanation and
supporting writer evidence. Confirm visible chat history contains no diagnostic
metadata. Health alone does not establish these behaviors.

Offline verification of the updated company snapshot: 185 focused tests passed
using model/database doubles, including semantic follow-ups, context budgets,
provenance, verification, fallback and persistence. Provider/parser/selector
preservation and archive integrity were checked locally. Tests are retained in
the local company snapshot under backend/tests/ and deliberately excluded here.
Live source conflicts, model/gateway token fit, answer quality, rebuild and
installation remain unverified. Prepared only; sending is not confirmed.
