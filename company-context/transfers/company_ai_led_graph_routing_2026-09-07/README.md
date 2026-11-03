# Company AI-led graph routing overlay — 2026-09-07

This source-only overlay changes graph-chat routing from deterministic keyword
overrides to AI-led route selection and safe, model-selected read-only tools.
It was prepared from the `company_code/` reference snapshot dated 2026-09-01;
that snapshot is not proof of the deployed company checkout.

## Included behavior

- The AI classifier is the route authority for investigation, generic chat,
  clarification, and memory curation.
- The LangGraph agent selects the smallest registered, read-only retrieval or
  graph-tool sequence. Backend validation remains the execution boundary.
- Destructive/write/remediation requests are rejected before a model call.
- Invalid model output or transient model errors receive one initial attempt
  plus up to three retries (four attempts total). Exhaustion returns the
  compatible `unsupported` status with a transparent service-unavailable
  message; it does not fall back to a direct graph query or generic answer.
- Log-safe routing and planner retry diagnostics are returned in the tool
  trace metadata.

## Apply on the company machine

1. On `/home/coder/projects/cs-innovation`, compare each included target file
   with the live checkout and resolve any local changes before copying. Keep
   the existing matching `langgraph_workflow/edges.py`; it is intentionally not
   included because the 2026-09-01 corrective overlay already matches the
   company snapshot.
2. Copy the contents of this archive into the company repository, preserving
   the listed paths. Do not copy or replace unrelated files.
3. Run the focused test in the company test environment when available:

   ```bash
   docker compose exec backend python -m pytest tests/test_graph_chat_service.py -q
   ```

4. Rebuild the shared image and recreate both code consumers:

   ```bash
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

5. Verify the four representative questions: maintenance-plan preparer,
   system objective, dated outage root cause, and downstream impact when a
   system is down.

The repository’s local bundled Python runtime did not include `pytest`, so
this package was syntax-checked and whitespace-checked locally but requires
the focused test above in the company environment.

## Safety and exclusions

This overlay excludes `.env` files, credentials, certificates, provider
configuration, dependencies, migrations, database data, evidence uploads, and
all named volumes. Keep TLS verification and the deployed provider-neutral AI
configuration intact. Never add `-v` to the deployment command.
