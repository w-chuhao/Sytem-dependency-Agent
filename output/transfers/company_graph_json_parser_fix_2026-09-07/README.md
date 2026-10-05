# Company graph-chat JSON parser fix — 2026-09-07

This focused source overlay fixes graph-chat model responses that contain
valid JSON after surrounding prose or inside a Markdown code fence.

`extract_json` now scans for and decodes the first complete JSON object. The
existing classifier, LangGraph action, tool allowlist, structured-argument,
and destructive-request validation still decide whether that parsed object can
be used. This does not execute model-provided queries or commands.

## Apply on the company machine

1. In `/home/coder/projects/cs-innovation`, compare the two included files
   against the live checkout and resolve any local changes before copying.
2. Copy the archive contents into the matching `backend/` paths.
3. Run the focused test when available:

   ```bash
   docker compose exec backend python -m pytest tests/test_graph_chat_service.py -q
   ```

4. Rebuild and recreate the shared backend consumers:

   ```bash
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

5. Retry the impact question. After `resolveSystemReference` and
   `listAffectedSystems` succeed, the model may now provide its final JSON
   response with ordinary surrounding text without being rejected.

This overlay excludes `.env` files, credentials, certificates, provider
configuration, migrations, evidence data, and named volumes. Do not add `-v`
to the deployment command.
