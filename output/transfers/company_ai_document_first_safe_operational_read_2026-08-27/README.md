# Document-first AI routing and safe operational-read fallback

This is an additive source overlay for the company/Linux repository. Apply it
after the authoritative evidence/memory base transfer and the optional
automatic graph-impact/evidence overlay.

## What it adds

- Operational-document questions (maintenance plans, reports, runbooks,
  procedures, recommendations, and mitigations) search uploaded evidence
  before the agent decides that information is unavailable.
- Evidence answers are document-first. Neo4j is used only when dependency or
  impact context is explicitly requested or necessary to interpret the answer.
- `queryOperationalData` is a final, read-only reporting fallback when the
  existing evidence, memory, and exact graph tools do not fit.

## Strict safety contract

The fallback is **not** model-generated SQL. The model may select only a
declared dataset, declared equality filters, and a bounded limit. Backend code
selects one fixed parameterized query template and always binds the current
team scope.

Allowed datasets:

- `evidence_sources`: filters `systemId`, `status`
- `ingestion_jobs`: filters `sourceId`, `status`
- `events`: filters `sourceId`, `systemId`, `eventType`
- `metrics`: filters `sourceId`, `systemId`, `metricName`

The query returns a maximum of 100 rows and exposes no storage paths,
checksums, user IDs, embeddings, or arbitrary metadata. It has no write,
delete, DDL, raw-SQL, or schema-access path.

## Apply on the company machine

Merge the included files at their matching relative paths. Do not overwrite
the company AI-client module or model configuration.

The company naming and provider rules remain mandatory:

- Use the existing provider-neutral `AITextClient` and `AIEmbeddingClient`.
- Keep provider metadata labelled `ai`.
- Preserve the company environment's text-model routing and its native
  1024-dimension `mxbai-embed` embeddings. Do not add an embedding-dimension
  request parameter.
- Do not add provider-specific imports, labels, configuration keys, UI copy,
  logs, or tests while merging the workflow registration change.

The local `workflow.py` is included only to show the three integration points:
register `OperationalDataToolProvider`, import it, and add it after evidence
search in the default tool-provider list. Preserve the company branch's
existing provider-neutral model-client imports and logging.

The local `constants.py` and `nodes.py` are likewise merge references; retain
the company branch's existing surrounding behavior where it differs.

Rebuild application services without deleting volumes:

```bash
cd /home/coder/projects/cs-innovation
docker compose up -d --build --force-recreate
docker compose ps
docker compose logs -f --tail=100 backend memory-worker frontend
```

Do not add `-v`, reset the container runtime, prune volumes, or modify the
company `.env` as part of this overlay.

## Included paths

- `backend/app/services/ai_agent/tools/operational_data.py`
- `backend/app/services/ai_agent/tools/operational_data_schemas.py`
- `backend/app/services/ai_agent/tools/tool_metadata.py`
- `backend/app/repositories/evidence_repository.py`
- `backend/app/services/evidence/service.py`
- `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/constants.py`
- `backend/app/services/graph_chat/chat_service/service.py`

