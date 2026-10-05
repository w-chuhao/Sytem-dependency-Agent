# Automatic graph-impact and evidence retrieval

This provider-neutral source overlay makes system-down impact questions search
relevant uploaded evidence automatically. Users do not need to name a report.

For example, `What will happen if APS is down?` remains a graph-impact
question, but the backend expands its approved evidence-tool query with the
system reference and operational terms such as mitigation actions,
recommendations, action items, and maintenance procedures. The agent prompt
requires graph impact first and disallows a bare referral to a plan/report.

## Apply

Merge the relevant changes from these files into the company repository:

- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/constants.py`

The company code must preserve its existing provider-neutral AI clients and
model configuration. Do not copy any local Gemini-specific imports/logging if
they differ in the company branch.

Rebuild the shared backend image and replace backend plus worker:

```bash
cd /home/coder/projects/cs-innovation
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
```

No volumes, migrations, credentials, or embedding settings are included.
