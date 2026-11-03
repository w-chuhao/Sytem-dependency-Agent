# Backend development handover

[Back to handbook](../README.md)

For installation and tests from an empty development environment, follow [setup instructions](../setup-instructions/README.md). [Local development](../setup-instructions/08-local-development.md) covers the virtual environment, host/container database addresses, worker startup and host-reachable Docling.

## Structure and startup

FastAPI lives under `backend/app`. [main.py](../../backend/app/main.py) constructs the application, configures middleware and error envelopes, registers routers, and closes the Neo4j driver at shutdown. Local development commonly starts with `python -m uvicorn app.main:app` from `backend/`.

The application deliberately separates HTTP validation, domain rules, orchestration, persistence, and external integrations. Keep routes thin. Add related services to a focused domain package rather than introducing an unrelated loose file under the services root.

## API families

| Family | Main source | Representative responsibilities |
| --- | --- | --- |
| `/health` | `main.py` | Process liveness only |
| `/api/graph` | `api/graph_routes.py` | Create systems, full graph, affected/downstream/upstream queries, filters |
| `/api/import` | `api/import_routes.py` | CSV preview and explicit apply |
| `/api/ai` | `api/graph_ai_routes.py` | Query graph, explanation, sessions/history, memory review/jobs |
| `/api/evidence` | `api/evidence_routes.py` | Categories/formats, upload preview, source confirmation, jobs, search, draft and promotion |
| `/api/knowledge` | `api/knowledge_routes.py` | Shared document/active-memory search; company R23 overlay |
| Telegram | `api/telegram_routes.py` | Thin channel entry point over backend services |

Use live `/docs` or the actual route models for exact fields. Useful contracts include `POST /api/ai/query-graph`, `POST /api/import/csv`, `POST /api/evidence/search`, and `POST /api/knowledge/search`. Source existence in the local tree does not prove a route is registered in an older company image.

## Service domains

- `services/graph/`: graph semantics, system resolution, summaries, verification support, schema migration.
- `services/csv_import/`: field parsing, row validation, target resolution and batch application.
- `services/graph_chat/`: chat service, routing, direct-tool fallback, response construction and verification policy.
- `services/ai_agent/`: workflow state, LangGraph nodes/edges, approved tools, execution guards and run context.
- `services/ai_model/`: text/agent/embedding clients. Company implementation is OpenAI-compatible and provider-neutral.
- `services/evidence/`: conversion, preparation, document processing, retrieval, context expansion, indexing and backfills in current local/overlay source.
- Company R30 `services/evidence/refresh/` and `app/rag_refresh.py`: opt-in stored-source refresh CLI; `repositories/evidence_refresh_repository.py` owns source locks, reference checks, transactional replacement and metadata checkpoints. These are company candidate files, not a new public write API.
- `services/knowledge/`: shared search across original evidence and active memory, with authoritative rechecks.
- `services/memory/`: session coordination, durable memory, review, retrieval, ingestion and projection.
- `services/telegram/`: channel client, adapter and polling support.

Some historical docs call `chat_service.py` a file. The current source uses the `graph_chat/chat_service/` package with coordinator and helpers. Resolve actual paths before editing or copying code.

## Persistence and external clients

Neo4j access belongs in `repositories/neo4j_graph_repository.py` and `repositories/graph_queries.py`. Postgres repositories own session, evidence, memory, and pipeline data access. Service code should coordinate operations rather than constructing ad hoc SQL. Shared `core/config.py` settings and their consumer clients form a coupled interface: adding an environment variable cannot fix a Python client reading a nonexistent settings attribute.

Keep frontend-facing contracts stable. Expected validation errors should have predictable HTTP mappings. Tool runtime errors must remain structured failures rather than invented successful evidence. Be careful with logs: include request/stage identity, tool status, duration and error class without dumping secrets, full sensitive prompts, or private documents.

## Worker responsibilities

The three consumers share one backend image:

```text
API:             app.main:app
Memory worker:   python -m app.memory_worker --loop --memory-only
Evidence worker: python -m app.evidence_worker --loop
```

Memory jobs process accepted proposals and durable memory pipeline work. Evidence jobs handle document preparation/indexing. A queued upload may be an evidence-worker issue while the API remains healthy. The upload volume must be visible at the expected path to the producer and consumer.

Current search overlays also require the appropriate OpenSearch environment and CA mounts in all consumers that project records. R24 specifically fills a missing memory-worker mount/settings gap. Inspect effective non-secret settings and actual mounts, not only the checked-in Compose text.

## How to extend the application

For ingestion changes, distinguish code deployment from stored-document refresh.
R29 changes the normalizer/chunker and retrieval policy; old chunks do not change
by rebuilding. R30 fingerprints the relevant source/options, reuses saved originals
and caches, and reconciles the source projection. New external processing stages
or schema changes need an explicit refresh/version/migration design rather than
assuming every possible pipeline change is automatically detected.

The document evaluator is report v22 (R25-R28), separate from live chat or memory
search. See [evaluation](../quality/verification-and-evaluation.md) for query/label,
judge-cache, exit-code and report-artifact contracts.

For a new read capability: define a typed contract; validate semantics in a domain service; add repository-owned parameterized access; map results into stable IDs/references; add an approved typed tool if AI needs the capability; then integrate UI behavior and focused tests. Capability discovery should derive from the same field/operator catalogue used by validation.

Do not add a model-generated query execution endpoint. Do not let Telegram adapters own graph traversal or memory rules. Do not use a model call for deterministic validation or record counting.

Run focused tests from the repository root, for example `python -m pytest backend/tests/test_graph_service.py -q`. Company containers expose `app`, while repository tests often import `backend.app`. Ensure the test layout/import path exists before interpreting a container test failure as a product failure. See [verification](../quality/verification-and-evaluation.md).
