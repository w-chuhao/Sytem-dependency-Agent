# Company AI-agent safe diagnostics fix r3 — 2026-09-07

This self-contained overlay includes the JSON-parser and safe-diagnostics fix,
plus a corrected offline unit-test setup.

## Unit-test scope

`backend/tests/test_graph_chat_service.py` uses `StubGraphService`, fake
resolvers, and fake model clients. It proves route handling, tool-loop
orchestration, tool argument safety, response formatting, and retry behavior.
It deliberately does **not** contact Neo4j, the real AI gateway, or the HTTP
API. The test now prevents accidental default AI client calls, so it is
deterministic and does not consume model capacity.

## Apply and verify

1. On `/home/coder/projects/cs-innovation`, compare and copy the listed files
   to their matching `backend/` paths.
2. From the checkout root, run the offline unit test:

   ```bash
   python -m pytest backend/tests/test_graph_chat_service.py -q
   ```

3. Rebuild the backend image and recreate both consumers:

   ```bash
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

4. Test the live application with a known real system ID. A successful answer
   whose tool trace contains `resolveSystemReference` and
   `listAffectedSystems` confirms the end-to-end API, model, and Neo4j path.
   If it fails after retries, inspect only the safe `agentDiagnostics` category:
   `invalid_json`, `invalid_action_shape`, or `model_request_failed`.

This overlay excludes `.env` files, credentials, certificates, provider
configuration, migrations, data, evidence uploads, and volumes. Never add `-v`
to the deployment command.
