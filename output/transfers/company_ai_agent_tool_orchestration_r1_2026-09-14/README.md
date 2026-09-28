# Company AI agent tool-orchestration R1

This is the first (`R1`) revision in the AI agent tool-orchestration family.
It is an **additive production-code overlay**, not a cumulative repository and
not proof of deployment. There are no earlier revisions in this family.

The overlay separates the existing provider-neutral graph-chat workflow into:

```text
AI_AGENT tool selection and evidence-grounded draft
-> AI_MODEL_NAME reasoning answer
-> AI_VERIFIER_MODEL verification
-> approved/revised answer, or bounded evidence gathering
```

`AIAgentClient` uses the same OpenAI Python SDK and Chat Completions transport
style as the company `AITextClient`, but reads only the dedicated
`AI_AGENT`, `AI_AGENT_API_KEY`, and `AI_AGENT_BASE_URL` provider settings.
Application identifiers remain provider-neutral. The model-specific value is
confined to `backend/.env.example`.

## Prerequisites and compatibility

- Start from the current company provider-neutral OpenAI-compatible backend
  baseline. The receiving checkout must already contain the registered
  read-only graph/evidence/memory tool providers, `ToolExecutionGuard`, and
  `backend/app/services/graph_chat/chat_service/direct_tools.py`.
- This package supersedes the September 7 single-model planner/retry behavior
  in the files it replaces. It includes the matching LangGraph `workflow.py`,
  `nodes.py`, and `edges.py` as a tightly coupled set, so the historical
  `company_langgraph_workflow_edge_fix_2026-09-01.zip` is not separately
  required after this overlay is merged.
- It does not replace or infer the live `AI_MODEL_NAME`,
  `AI_VERIFIER_MODEL`, `AI_EMBEDDING_MODEL`, or embedding dimensions.
- Compare every target file with the live checkout before applying. Merge
  newer company-only changes instead of blindly overwriting them.

## Behavior and limits

- `AI_AGENT` alone selects registered tools and receives accumulated evidence
  plus verifier evidence requests.
- The reasoning model receives no tool registry and cannot execute tools.
- Every normal AI-agent answer is verified. Approved and corrected answers
  finish; only `needs_more_evidence` returns to `AI_AGENT`.
- Python continues to validate tool names, arguments, read-only constraints,
  current-turn system grounding, and memory proposals.
- The shared budget permits at most 10 tool executions and 3
  reasoning/verifier passes. Provider errors, malformed structured output,
  verifier failure, and budget exhaustion request the existing bounded direct
  graph-tool fallback. If that path cannot answer safely, the response remains
  `unsupported`.
- Failed tool attempts remain in the public audit trace. Only successful,
  authoritative tool results are sent to the verifier as grounding evidence.

## Environment example

`backend/.env.example` is included because this transfer introduces three new
settings. It contains placeholders only. **Do not copy it over the live
`backend/.env`.** Merge only the new keys and use the company-approved endpoint
and credential handling:

```dotenv
AI_AGENT=kimi-k2.6
AI_AGENT_API_KEY=
AI_AGENT_BASE_URL=https://api.moonshot.ai/v1
```

If company policy routes this model through the existing OpenAI-compatible
gateway, replace the example base URL and model routing value with the approved
gateway values. Keep TLS verification and company CA configuration unchanged.

## Exact included files

- `backend/.env.example`
- `backend/app/core/config.py`
- `backend/app/services/ai_model/__init__.py`
- `backend/app/services/ai_model/ai_clients.py`
- `backend/app/services/ai_agent/constants.py`
- `backend/app/services/ai_agent/workflow_state.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/langgraph_workflow/edges.py`
- `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
- `backend/app/services/graph/graph_chat_support.py`
- `backend/app/services/graph_chat/chat_service/service.py`
- `backend/app/services/graph_chat/chat_service/verification.py`
- `backend/app/services/memory/tool_trace.py`
- `backend/app/services/shared/constants.py`
- `README.md`
- `MANIFEST.sha256`
- `preflight.py`

Tests are intentionally excluded from the ZIP under the company transfer
scope rule. The company snapshot contains the new focused
`backend/tests/test_ai_agent_pipeline.py` and updated graph-chat expectations.

## Apply and verify

1. Extract this ZIP into a temporary directory, not directly over the live
   checkout.
2. From the extracted transfer root, run:

   ```bash
   python preflight.py /home/coder/projects/cs-innovation
   ```

3. Review the diff, back up the exact target files, and copy only the listed
   `backend/` paths into the company checkout.
4. Merge the three `AI_AGENT*` values into the live environment without
   printing or committing credentials.
5. Run focused tests from the checkout root when tests are present:

   ```bash
   python -m pytest backend/tests/test_ai_agent_pipeline.py backend/tests/test_graph_chat_service.py backend/tests/test_graph_chat_memory_coordinator.py -q
   ```

6. Rebuild the shared backend image and recreate both consumers:

   ```bash
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

Never add `-v`, remove named volumes, replace company certificates, or disable
TLS verification.

## Preparation verification

- Focused pipeline test: 10 passed.
- Focused graph-chat/pipeline set: 82 passed.
- Full snapshot suite: collection is currently blocked by an unrelated
  pre-existing evidence-RAG evaluator export mismatch. Excluding that file,
  259 passed, 3 skipped, and 4 unrelated evidence/ingestion tests failed.
- No live company checkout, gateway, model, container, or deployment was
  accessed while preparing this package.
