# Company AI-agent safe diagnostics fix — 2026-09-07

This self-contained source overlay fixes graph-chat planning responses that are
rejected after the configured four attempts (one initial attempt plus three
retries).

## What changes

- Parses the first complete JSON object when a model adds prose or a Markdown
  code fence around a valid tool call or final answer.
- Emits safe retry diagnostics for each rejected agent or router response:
  `invalid_json`, `invalid_action_shape`, or `model_request_failed`.
- Records only a response character count and exception class where relevant;
  it never records model text, prompts, credentials, or executable queries.
- Keeps the existing read-only tool allowlist, structured-argument validation,
  destructive-request blocking, and four-attempt retry limit unchanged.

## Apply and diagnose

1. On `/home/coder/projects/cs-innovation`, compare these files with the live
   checkout and copy them to their matching `backend/` paths.
2. Run the focused test when it is available:

   ```bash
   docker compose exec backend python -m pytest tests/test_graph_chat_service.py -q
   ```

3. Rebuild and recreate both consumers of the shared backend image:

   ```bash
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

4. Retry the question and inspect `agentDiagnostics` in the API response or
   backend log category:
   - `invalid_json`: the model/gateway sent no complete JSON object.
   - `invalid_action_shape`: JSON arrived but omitted an allowed action type.
   - `model_request_failed`: inspect the provider health, timeout, or gateway
     status using the recorded exception type; do not log raw prompts.

This overlay does not include `.env`, credentials, certificates, provider
configuration, migrations, data, evidence uploads, or volumes. Never add `-v`
to the deployment command.
