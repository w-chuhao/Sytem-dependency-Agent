# Find and change backend code

[Back to handbook](../README.md)

For installation and tests from an empty development environment, follow [setup instructions](../setup-instructions/README.md). [Local development](../setup-instructions/08-local-development.md) covers the virtual environment, host/container database addresses, worker startup and host-reachable Docling.

## Find the FastAPI entry point and start the backend

FastAPI lives under `backend/app`. [main.py](../../backend/app/main.py) constructs the application, configures middleware and error envelopes, registers routers, and closes the Neo4j driver at shutdown. Local development commonly starts with `python -m uvicorn app.main:app` from `backend/`.

The application deliberately separates HTTP validation, domain rules, orchestration, persistence, and external integrations. Keep routes thin. Add related services to a focused domain package rather than introducing an unrelated loose file under the services root.

## Find the API route for a feature

| Family | Main source | Representative responsibilities |
| --- | --- | --- |
| `/health` | `main.py` | Process liveness only |
| `/api/graph` | `api/graph_routes.py` | Create systems, full graph, affected/downstream/upstream queries, filters |
| `/api/import` | `api/import_routes.py` | CSV preview and explicit apply |
| `/api/ai` | `api/graph_ai_routes.py` | Query graph, explanation, sessions/history, memory review/jobs |
| `/api/evidence` | `api/evidence_routes.py` | Categories/formats, upload preview, confirmation, document review/proposals, jobs, search, draft and promotion |
| `/api/knowledge` | `api/knowledge_routes.py` | Shared document/active-memory search; shared scoped retrieval |
| Telegram | `api/telegram_routes.py` | Thin channel entry point over backend services |

Use live `/docs` or the actual route models for exact fields. Useful contracts include `POST /api/ai/query-graph`, `POST /api/import/csv`, `POST /api/evidence/search`, and `POST /api/knowledge/search`. Source existence in the local tree does not prove a route is registered in an older company image.

## Find the service package that owns the behavior

- `services/graph/`: graph semantics, system resolution, summaries, verification support, schema migration.
- `services/csv_import/`: field parsing, row validation, target resolution and batch application.
- `services/graph_chat/`: chat service, routing, direct-tool fallback, response construction and verification policy; company `follow_up.py` selects prior-session context.
- `services/ai_agent/`: workflow state, LangGraph nodes/edges, approved tools, execution guards and run context.
- `services/ai_model/`: text/agent/embedding clients. Company implementation is OpenAI-compatible and provider-neutral.
- `services/evidence/`: conversion/preparation, document processing/review, chunk hierarchy, retrieval intent, optional reranking, context expansion, indexing and backfills.
- Company stored-document refresh `services/evidence/refresh/` and `app/rag_refresh.py`: opt-in stored-source refresh CLI; `repositories/evidence_refresh_repository.py` owns source locks, reference checks, transactional replacement and metadata checkpoints. These are company-only application files, absent from the top-level local backend. Inspect `--help` in the matched image before use; this is not a public write API.
- `services/knowledge/`: shared search across original evidence and active memory, with authoritative rechecks.
- `services/memory/`: session coordination, durable memory, review, retrieval, ingestion and projection.
- `services/telegram/`: channel client, adapter and polling support.

Some historical docs call `chat_service.py` a file. The current source uses the `graph_chat/chat_service/` package with coordinator and helpers. Resolve actual paths before editing or copying code.

## Work with database repositories and external clients

Neo4j access belongs in `repositories/neo4j_graph_repository.py` and
`repositories/graph_queries.py`; the company repository delegates impact/upstream
reachability to `repositories/graph_reachability.py`. Postgres repositories own session, evidence, memory, and pipeline data access. Service code should coordinate operations rather than constructing ad hoc SQL. Shared `core/config.py` settings and their consumer clients form a coupled interface: adding an environment variable cannot fix a Python client reading a nonexistent settings attribute.

Keep frontend-facing contracts stable. Expected validation errors should have predictable HTTP mappings. Tool runtime errors must remain structured failures rather than invented successful evidence. Be careful with logs: include request/stage identity, tool status, duration and error class without dumping secrets, full sensitive prompts, or private documents.

## Understand API, memory-worker, and evidence-worker responsibilities

The three consumers share one backend image:

```text
API:             app.main:app
Memory worker:   python -m app.memory_worker --loop --memory-only
Evidence worker: python -m app.evidence_worker --loop
```

Memory jobs process accepted proposals and durable memory pipeline work. Evidence jobs handle document preparation/indexing. A queued upload may be an evidence-worker issue while the API remains healthy. The upload volume must be visible at the expected path to the producer and consumer.

Search requires OpenSearch settings and CA mounts in every consumer that projects records, including the memory worker. Inspect effective non-secret settings and actual mounts, not only the checked-in Compose text.

## Document review, ranking, and session-context interfaces

- `GET` and `PUT /api/evidence/sources/{source_id}/document-review` load/save
  source-scoped reviews. `POST .../document-review/proposals` requests bounded
  model proposals. `services/evidence/document_review.py` validates subtype,
  source checksum, passage digest, supported fields and exact source quotations.
- `retrieval_intent.py` provides deterministic ranking hints; inferred terms do
  not become access/lifecycle filters. `reranking.py` accepts a configured HTTP
  endpoint and validates a complete finite score for every supplied passage.
- Company `graph_chat/follow_up.py`, chat service and memory coordinator are a
  coupled session-context implementation; copying only the selector does not implement continuity.

Use the [company source map](../company/source-code-and-update-process.md) to choose the
implementation. Current local text/embedding clients use Google GenAI, while
company clients use the approved OpenAI-compatible gateway. Route parity does
not mean provider, session-context, graph traversal or operator CLI parity.

## Add a backend capability safely

For ingestion changes, distinguish code deployment from stored-document refresh;
use the [refresh lifecycle and safeguards](../company/operations.md#understand-stored-document-refresh-and-handle-failures).
New external processing stages or schema changes need an explicit refresh/version/
migration design; do not assume every pipeline change is automatically detected.

The document evaluator is report v22 (document-retrieval evaluation), separate from live chat or memory
search. See [evaluation](../quality/testing-and-search-evaluation.md) for query/label,
judge-cache, exit-code and report-artifact contracts.

For a new read capability: define a typed contract; validate semantics in a domain service; add repository-owned parameterized access; map results into stable IDs/references; add an approved typed tool if AI needs the capability; then integrate UI behavior and focused tests. Capability discovery should derive from the same field/operator catalogue used by validation.

Do not add a model-generated query execution endpoint. Do not let Telegram adapters own graph traversal or memory rules. Do not use a model call for deterministic validation or record counting.

Run focused tests from the repository root, for example `python -m pytest backend/tests/test_graph_service.py -q`. Company containers expose `app`, while repository tests often import `backend.app`. Ensure the test layout/import path exists before interpreting a container test failure as a product failure. See [verification](../quality/testing-and-search-evaluation.md).
