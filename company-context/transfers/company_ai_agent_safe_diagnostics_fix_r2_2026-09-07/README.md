# Company AI-agent safe diagnostics fix r2 — 2026-09-07

This self-contained source overlay fixes graph-chat planning responses that are
rejected after one initial call plus three retries, and corrects the focused
test’s import path in the company container.

## What changes

- Parses the first complete JSON object when a model adds prose or a Markdown
  code fence around a valid tool call or final answer.
- Emits safe retry diagnostics: `invalid_json`, `invalid_action_shape`, or
  `model_request_failed`, without recording model text or prompts.
- Supports the existing `backend.app` test imports from either the repository
  root or the production image’s `/app` runtime layout.
- Keeps the read-only tool allowlist, argument validation, destructive-request
  blocking, and four-attempt retry limit unchanged.

## Apply and test

1. On `/home/coder/projects/cs-innovation`, compare and copy the included
   files to the matching `backend/` paths.
2. Preferred test command, from that checkout root:

   ```bash
   python -m pytest backend/tests/test_graph_chat_service.py -q
   ```

3. If the transferred test has been copied to `/app/tests`, this also works
   in the running backend container:

   ```bash
   docker compose exec backend python -m pytest tests/test_graph_chat_service.py -q
   ```

4. Rebuild and recreate both consumers of the shared backend image:

   ```bash
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

If a retry exhausts, inspect the safe `agentDiagnostics` category in the API
response or backend log. `invalid_json` means the model/gateway sent no
complete JSON object; `invalid_action_shape` means it sent JSON without an
allowed action type; `model_request_failed` means inspect provider health,
timeout, or gateway status using the exception type only.

This overlay excludes `.env` files, credentials, certificates, provider
configuration, migrations, data, evidence uploads, and volumes. Never add `-v`
to the deployment command.
