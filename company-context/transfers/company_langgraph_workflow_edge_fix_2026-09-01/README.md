# Company LangGraph workflow edge fix — 2026-09-01

This corrective overlay resolves:

```text
'LangGraphInvestigationAgentRunner' object has no attribute '_should_start_with_evidence'
```

The historical `company_provider_neutral_ai_cleanup_2026-09-01.zip` supplied
`langgraph_workflow/workflow.py`, which imports and uses
`LangGraphWorkflowEdgeMixin`, but omitted its companion `edges.py`. Applying
that workflow file over a checkout with an older edge mixin can therefore
break every graph-chat request during runner construction.

Copy only this overlay's
`backend/app/services/ai_agent/langgraph_workflow/edges.py` to the matching
path in the company repository. Do not copy an older `workflow.py` from the
historical cleanup archive.
Do not change provider settings, `.env`, certificates, migrations, or volumes.

After copying the file, rebuild the shared backend image and recreate both
backend consumers:

```bash
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
```

Verify the deployed class before retrying graph chat:

```bash
docker compose exec backend python -c "from app.services.ai_agent import LangGraphInvestigationAgentRunner; print(hasattr(LangGraphInvestigationAgentRunner, '_should_start_with_evidence'))"
```

It must print `True`. Then run the focused graph-chat test if it is available:

```bash
docker compose exec backend python -m pytest tests/test_graph_chat_service.py -q
```
