# Company AI agent tool-orchestration R3

This is the third (`R3`) revision in the AI agent tool-orchestration family.
It is a narrow **additive production overlay**, not a cumulative repository and
not proof of deployment. It requires both:

- `company_ai_agent_tool_orchestration_r1_2026-09-14.zip`
- `company_ai_agent_tool_orchestration_r2_2026-09-15.zip`

R3 corrects the presentation contract after R2 made answers detailed but too
different from the established graph-chat UI. The architecture remains:

```text
AI_AGENT selects registered tools and builds a complete evidence brief
-> AI_MODEL_NAME writes in the established graph-chat style
-> AI_VERIFIER_MODEL verifies or revises the result
```

## Compatibility behavior

- `answer` returns to the pre-pipeline role: a detailed narrative that the
  frontend displays beneath its existing **Summary** label. It does not emit a
  second Summary or Results heading.
- Structured `data` remains authoritative and the frontend continues to render
  it separately under **Results**.
- `aiExplanation` keeps the established report layout:
  **Impact Analysis Summary**, **Key Observations**, and
  **Recommended Next Steps**.
- `AI_AGENT` contributes improvements only through better registered-tool
  selection and a complete evidence brief. It does not replace the established
  answer voice, layout, response fields, or frontend rendering behavior.
- Relevant uploaded-report claims and named long-term memories enrich the
  summary and explanation. Report claims retain citations; memories remain
  explicitly historical and include useful metadata when available.
- The verifier now evaluates `answer` and `aiExplanation` together and may
  revise either independently. Existing verifier outputs that revise only
  `correctedAnswer` remain compatible.

R3 does not change tool budgets, model assignments, routing, database queries,
read-only guards, frontend code, environment settings, or fallback behavior.

## Exact included files

- `backend/app/services/ai_agent/constants.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/graph/graph_chat_support.py`
- `backend/app/services/shared/constants.py`
- `README.md`
- `MANIFEST.sha256`
- `preflight.py`

The focused tests remain in
`company_code/backend/tests/test_ai_agent_pipeline.py` and are intentionally
excluded under the transfer package-scope rule.

## Environment

This revision introduces no settings, so it intentionally does not repeat
R1's `.env.example`. Preserve the live `.env` and its existing `AI_AGENT*`,
main-model, verifier, embedding, gateway, and TLS configuration.

## Apply and verify

1. Extract into a temporary directory.
2. Run `python preflight.py /home/coder/projects/cs-innovation` from the
   extracted transfer root.
3. Compare and merge only the four listed production paths.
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

- The changed Python source and focused test files passed `py_compile` with
  the available MSYS2 Python runtime.
- Pytest remains unavailable in the local Python runtimes.
- No live company checkout, model endpoint, database, container, or deployment
  was accessed.

