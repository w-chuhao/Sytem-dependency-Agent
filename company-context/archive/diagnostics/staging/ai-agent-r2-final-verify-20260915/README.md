# Company AI agent tool-orchestration R2

This is the second (`R2`) revision in the AI agent tool-orchestration family.
It is an **additive production-code overlay**, not a cumulative repository and
not proof of deployment. Apply it only after
`company_ai_agent_tool_orchestration_r1_2026-09-14.zip` has been merged.

R2 restores the detailed operator-report behavior that became too terse after
the staged pipeline was introduced. It does not change the model roles:

```text
AI_AGENT tool selection and evidence-grounded draft
-> AI_MODEL_NAME detailed reasoning answer
-> AI_VERIFIER_MODEL groundedness and completeness verification
```

## Behavior changes

- Successful investigations use Summary, Current Graph Findings or Results,
  Uploaded Report Evidence, Relevant Historical Memory, Key Observations,
  Recommended Next Steps, and Data Gaps / Limitations when applicable.
- The reasoning model receives full recalled-memory records and current
  authoritative graph/tool data, rather than only compact memory/tool
  summaries.
- Representative graph arrays, rows, nodes, and edges include up to ten items.
- Relevant memory is named and explicitly described as historical context,
  including its type, source timestamp, match reason, details, and evidence
  references when present.
- Report claims retain returned citation labels and source metadata.
- Incident, outage, degradation, troubleshooting, dependency-impact, and
  system-status investigations perform a focused uploaded-evidence search when
  that tool is available, in addition to current graph checks and relevant
  long-term-memory recall. This intentionally favors report completeness and
  may add one provider/tool round trip compared with a graph-only answer.
- The verifier checks material omissions as well as unsupported claims and may
  revise an otherwise grounded but incomplete answer.
- AI-agent logs record model, stage, response size/action metadata, and safe
  failure metadata without printing the parsed answer or tool arguments.
- The graph-chat route call and router now share the five-argument contract,
  while retaining the existing deterministic safety overrides. This corrects
  the live `routing_policy`/question argument shift seen after R1.

The ten-tool and three-review limits, read-only tool guard, direct safe
fallback, frontend response shape, and provider assignments are unchanged.

## Prerequisites and compatibility

- Requires R1 from this family and the current R5 evidence-first routing
  baseline.
- Compare the included `routing.py` and `service.py` with the live checkout as
  a matched pair. Preserve any newer company-only route rules while retaining
  the five-argument `classify_route(intent_classifier, routing_policy,
  question, history, session_state)` contract.
- This package contains no configuration file because it introduces no new
  settings. Keep the R1 `AI_AGENT*` entries already merged into the live
  `.env`; do not replace `.env` from any transfer.
- The company main/reasoning, verifier, and embedding model assignments remain
  unchanged. No model-specific identifier is added to application code.

## Exact included files

- `backend/app/services/ai_agent/constants.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
- `backend/app/services/ai_model/ai_clients.py`
- `backend/app/services/graph/graph_chat_support.py`
- `backend/app/services/graph_chat/chat_service/routing.py`
- `backend/app/services/graph_chat/chat_service/service.py`
- `backend/app/services/shared/constants.py`
- `README.md`
- `MANIFEST.sha256`
- `preflight.py`

Tests remain in `company_code/backend/tests/test_ai_agent_pipeline.py` and are
intentionally excluded under the transfer package-scope rule.

## Apply and verify

1. Extract into a temporary directory.
2. Run `python preflight.py /home/coder/projects/cs-innovation` from the
   extracted transfer root.
3. Compare each included file with the live checkout, back up the exact target
   files, and merge only the listed paths.
4. Run:

   ```bash
   python -m pytest backend/tests/test_ai_agent_pipeline.py backend/tests/test_graph_chat_service.py -q
   ```

5. Rebuild the shared backend image and recreate both consumers:

   ```bash
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

Never add `-v`, replace `.env`, change certificates, disable TLS verification,
or remove named volumes.

## Preparation verification

- All changed Python source and focused test files passed `py_compile` using
  the available MSYS2 Python runtime.
- Pytest could not be executed locally because the available Python runtimes
  either could not start or did not have pytest installed.
- No live company checkout, model endpoint, container, database, or deployment
  was accessed.
