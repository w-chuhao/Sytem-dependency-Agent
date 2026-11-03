# System architecture and boundaries

[Back to handbook](../README.md)

## Why the application uses several stores

The stores solve different problems. Neo4j answers relationship and path questions. Postgres records durable application state and its lifecycle. OpenSearch finds candidate text passages efficiently. The AI gateway generates text and embeddings. None of these can substitute for the others without changing the product's guarantees.

| Component | Owns | Does not establish |
| --- | --- | --- |
| Neo4j | Systems, stable IDs, directed dependencies, traversal | Whether a service is currently healthy |
| Postgres | Sessions, events, state, ownership/scope, evidence, review, jobs, memory validity, authoritative citations | A replacement for graph paths or raw telemetry stores |
| pgvector | Stored vectors and Postgres similarity retrieval | Model execution or embedding generation inside the database |
| OpenSearch | Rebuildable evidence and active-memory candidate indexes | Authoritative access, source approval, memory validity, graph truth |
| Upload volume | Original files and preparation artifacts | A complete recoverable evidence catalogue without Postgres |
| Docling | Document conversion into application-owned extraction output | Search ranking, source authorization, memory approval |
| AI models | Tool selection, drafting, explanation, verification | Permission to execute arbitrary database queries or writes |

## Runtime components

The company candidate has frontend, backend, Postgres, Neo4j, memory-worker, evidence-worker, and, with R22, OpenSearch services. Backend and both workers share one backend image. They have different entrypoints and environments; rebuilding one image without replacing its consumers can leave old Python code running.

Docling is a company host process at `127.0.0.1:5001`, prepared through company scripts. Locally it is a separate container. Company host networking lets the application reach host loopback services, but it also makes port conflicts relevant. Do not copy local `host.docker.internal` or container-DNS assumptions into company settings.

## Code layers

```text
React page -> hook -> frontend API client -> FastAPI route
    -> domain service -> repository/query module -> database
                      -> model client / converter / search client
```

Routes validate request shape and map expected errors into HTTP responses. Services validate domain semantics and coordinate work. Repositories construct and execute database queries. Frontend hooks manage loading, errors, selection, and request state. Graph transformation and action logic live under `frontend/src/graph`.

This layering is a maintenance rule. For example, adding a graph filter should update the typed contract, service validation, repository query, mapping, and UI as required. It should not introduce Cypher into a route, browser component, or model prompt.

## Three representative flows

### A graph query

`GET /api/graph/affected/{system_id}` reaches `GraphService`, then the Neo4j repository and query module. Results include stable system references and propagation semantics. The frontend translates the returned graph data into display elements and analysis highlights. No model is required for this request.

### Evidence ingestion

Upload preview captures a source and exposes preparation/review information. Explicit confirmation selects sections and system associations. An asynchronous evidence job converts/extracts content, normalizes it, chunks and embeds it, persists authoritative rows, and projects active children into OpenSearch. An indexing failure can leave valid Postgres data with an incomplete search projection. Repair the projection before considering reingestion.

### A knowledge question

Chat routing selects an investigation path. Approved tools gather documents, active memory, graph context, or uploaded operational metadata according to the request. Search candidates are checked against Postgres before use. The writer and verifier receive structured evidence and references. Final output preserves IDs and citations for inspection. Search results are bounded: no result does not prove the knowledge base contains no answer.

## Safety and ownership boundaries

- Graph chat is read-only. System creation and CSV apply are separate explicit application writes.
- Tool parameters are validated in backend code. Models never supply executable SQL, Cypher, OpenSearch DSL, PromQL, or log-store queries.
- Search visibility and lifecycle must be checked against Postgres, even if an index returned a hit.
- A browser user ID is attribution/session continuity. It is not proof of identity or a production authorization boundary.
- Recalled history can support a specifically historical claim; it cannot establish current outage state or overwrite current graph results.
- Missing, unavailable, empty, and unsupported evidence are different outcomes and should remain distinguishable.

## Reliability implications

R29/R30 introduce another lifecycle boundary: deployed processing code and stored
document generations are different versions. R30 updates source chunks in one
Postgres transaction, then reconciles the search projection from a pending
checkpoint. There is no transaction across Postgres/OpenSearch; retries must
repair the projection without repeating already completed processing. Old review
artifacts remain intact and referenced changed chunks can require manual review.
See [refresh operations](../company/operations.md#stored-document-refresh-r30).

The API's `/health` reports that its process can answer. It does not probe all databases, workers, model routes, Docling, or search indexes. Similarly, container `Up`, a green cluster, HTTP 200 chat, and a zero-exit evaluator are each partial evidence. Acceptance needs functional checks across the component boundary being handed over.

The present company environment has constrained storage and one-node search. High availability, automated backups, restore drills, production identity, stronger readiness, complete latency/cost telemetry, and formal operating SLOs need explicit ownership. Record these as work items rather than inferring them from a containerized deployment.

Sources: [application factory](../../backend/app/main.py), [company Compose snapshot](../../company-context/company_code/compose.yaml), [database ownership](../../docs/database/overview.md), [current source flow](../../structure.md).
