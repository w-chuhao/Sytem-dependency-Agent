# Backend and frontend: system design and application workflows

[Interview index](README.md)

This is a teaching guide for explaining the system in an interview. It starts with the product problem, frontend/backend choices, and data ownership, then follows user workflows into implementation details, code examples, and interview answers.

The product starts as a dependency-graph application and grows into an evidence-based investigation platform. Its purpose is to help an operator answer questions such as:

- What could be affected if this service fails?
- Which upstream systems are plausible causes?
- What does the available operational evidence say?
- Does this resemble a previous incident, and what was learned then?
- Which claim is supported by graph facts, current evidence, or historical memory?

## Contents

- [The product idea and mental model](#the-product-idea-and-mental-model)
  - [The problem](#the-problem)
  - [The product in one minute](#the-product-in-one-minute)
  - [Information versus authority](#information-versus-authority)
- [Frontend and backend choices](#frontend-and-backend-choices)
  - [Frontend: React, TypeScript, Vite, and Cytoscape](#frontend-react-typescript-vite-and-cytoscape)
  - [Backend: FastAPI as the application boundary](#backend-fastapi-as-the-application-boundary)
- [Application design](#application-design)
- [Why two authoritative databases and a search projection](#why-two-authoritative-databases-and-a-search-projection)
  - [Neo4j: dependency truth](#neo4j-dependency-truth)
  - [Postgres: application state, evidence, and memory](#postgres-application-state-evidence-and-memory)
- [Search and observability responsibilities](#search-and-observability-responsibilities)
- [The storage boundary in one sentence](#the-storage-boundary-in-one-sentence)
- [How an investigation flows through the application](#how-an-investigation-flows-through-the-application)
  - [Workflow A: explore a dependency graph](#workflow-a-explore-a-dependency-graph)
  - [Workflow B: import dependency data safely](#workflow-b-import-dependency-data-safely)
  - [Workflow C: ask an investigation question](#workflow-c-ask-an-investigation-question)
  - [Workflow D: upload operational evidence and turn it into reusable knowledge](#workflow-d-upload-operational-evidence-and-turn-it-into-reusable-knowledge)
- [Current implementation details worth explaining](#current-implementation-details-worth-explaining)
- [Repository code walkthrough: frontend requests and backend boundaries](#repository-code-walkthrough-frontend-requests-and-backend-boundaries)
- [System-design interview format](#system-design-interview-format)
  - [Interviewer: “Walk me through the system you designed.”](#interviewer-walk-me-through-the-system-you-designed)
  - [Interviewer: “Why is this a modular monolith rather than microservices?”](#interviewer-why-is-this-a-modular-monolith-rather-than-microservices)
  - [Interviewer: “What are the most important non-functional requirements?”](#interviewer-what-are-the-most-important-non-functional-requirements)
  - [Interviewer: “What trade-offs did you accept?”](#interviewer-what-trade-offs-did-you-accept)
- [Interview-ready explanations and project narrative](#interview-ready-explanations-and-project-narrative)
  - [Why did you use a graph database?](#why-did-you-use-a-graph-database)
  - [Final project narrative](#final-project-narrative)
  - [How to use this guide in an interview](#how-to-use-this-guide-in-an-interview)
- [Source material for this study guide](#source-material-for-this-study-guide)
- [Continue reading](#continue-reading)

## The product idea and mental model

### The problem

When a service degrades, useful information is normally fragmented. One engineer knows the dependency map. Another knows a runbook. A previous incident report may contain the real fix. Logs and metrics may show the current symptom, but they do not automatically explain which systems are affected or what previous incidents teach us.

This platform brings those forms of knowledge together without pretending they are the same kind of truth.

```text
Dependency graph     -> current structural truth
Operational evidence -> documents, incident reports, runbooks, and signals
Long-term memory     -> reviewed lessons from earlier investigations
AI workflow          -> controlled way to gather, compare, explain, and verify
```

The key design principle is that each source has a different job.

| Source | What it answers best | What it must not be used to prove |
| --- | --- | --- |
| Neo4j dependency graph | Current topology, blast radius, upstream candidates | Historical cause or live operational health by itself |
| Current logs and metrics | What is happening now in a bounded time window | The whole dependency impact without graph context |
| Documents and RAG evidence | Runbook procedure, incident facts, deployment context, system documentation | A current outage unless current evidence supports it |
| Long-term memory | Reusable lessons, failure patterns, prior resolutions | Current state or current dependency topology |
| AI model | Tool selection, synthesis, ranking, explanation | Database truth or unrestricted query execution |

That separation is the difference between a useful operational assistant and a chatbot that sounds confident but mixes unrelated evidence.

### The product in one minute

> I built a dependency-intelligence platform for investigating service problems. The user sees a live dependency graph, can import and inspect systems, and can ask a governed AI assistant questions about impact, root-cause candidates, uploaded evidence, and previously reviewed incident knowledge. Neo4j owns dependency facts, Postgres owns sessions, evidence, memory, and audit state, and LangGraph coordinates a bounded tool-using workflow. The implemented evidence layer combines asynchronous Docling preparation, parent/child chunks, OpenSearch hybrid retrieval and document-retrieval evaluation. Live Prometheus/Loki/Kubernetes integration is the next platform direction, not a completed integration.

### Information versus authority

The system treats the graph, documents, memories, and models as evidence with different levels of authority.

For example, a previous incident memory can say, “Payment API timeouts were previously caused by a connection-pool exhaustion after a deployment.” That may be extremely useful. It should guide the investigation, suggest a check, and explain a possible pattern. It cannot prove that the current Payment API timeout has the same cause. The system still needs current graph, log, metric, deployment, or incident evidence.

This is why the platform is designed around grounded answers and citations instead of asking one model to “know everything.”

## Frontend and backend choices

### Frontend: React, TypeScript, Vite, and Cytoscape

The frontend is an interactive workspace rather than a static dashboard.

React was chosen because the product has several connected but independently changing views: graph exploration, selected-node inspection, CSV import, AI chat, evidence upload, and memory review. React lets each feature remain a focused component while state changes can update the rest of the interface predictably.

TypeScript provides static type checking, which is especially important for graph data. It helps ensure that nodes, edges, system IDs, evidence references, and chat responses match the expected frontend contracts, reducing errors caused by missing or incorrectly shaped data.

Vite keeps development and production builds fast. It is a practical choice for a React application that benefits from rapid feedback while the graph and AI workflow evolve.

Cytoscape is used because service dependencies are naturally a graph problem. A graph library gives the user abilities that a table cannot provide: follow directed edges, select a system, highlight an impact path, inspect relationships, and see the shape of a dependency cluster.

The frontend is deliberately thin in its authority. It renders data and sends user intent to the API. It does not contain database credentials, construct Cypher, generate embeddings, or call model providers directly.

### Backend: FastAPI as the application boundary

FastAPI is a good fit because this product needs typed HTTP contracts, validation,
dependency injection, and clear API documentation. Asynchronous evidence jobs run
in workers; most current domain request handlers use synchronous service calls. It also works naturally with Pydantic models, which helps make payloads predictable.

The backend is organized conceptually into three layers:

```text
Route layer
  Receives HTTP requests and returns HTTP responses.

Service layer
  Applies product rules and coordinates workflows.

Repository layer
  Owns database-specific reads and writes.
```

This separation is useful because an API route should not contain graph traversal logic, and an AI prompt should not contain database queries. It also makes the system easier to test: a service can be tested with controlled repositories and model clients, while a repository can be tested with known database results.

## Application design

The implemented product has graph exploration, preview/apply CSV import,
bounded LangGraph chat, document preparation/review, cited evidence search and
governed memory. OpenSearch is the configured primary document search engine
and supports a separate active-memory projection through shared search;
Postgres remains authoritative and supplies fallback/direct memory recall.
The local provider path and company OpenAI-compatible clients differ.

Company Docling runs on the Coder host under `/tmp`; local development uses a
separate converter container. Original uploads and normalized `.conversion.json`
artifacts live in persistent shared storage. The API, evidence-worker and
memory-worker share the backend image, but conversion and indexing are separate
jobs with explicit confirmation between them.

Content processing improves grouped prose, sentence/overlap boundaries, heading/noise filtering
and duplicate suppression. Stored-document refresh is a company command that refreshes
stored documents selectively and repairs their search projection. Code deployment
still needs the image rebuild/recreation; routine refresh does not restart
containers or require manual re-upload. See [evidence content quality](../app/evidence-content-quality.md)
and the [evaluator guide](rag-evaluator.md).

Prometheus/Loki/Kubernetes, trained prediction, and supervisor/specialist
investigations are future extensions described later in this guide.

## Why two authoritative databases and a search projection

The project deliberately uses different stores for different data shapes.

### Neo4j: dependency truth

A dependency network is a graph. A `System` node represents an application or infrastructure component. A directed `AFFECTS` relationship describes failure-impact direction: if the source degrades, the target may be affected.

Neo4j is useful because graph traversal is its natural workload. It can efficiently answer questions like “what is downstream of this system?” and “which upstream systems could contribute to this failure?”

### Postgres: application state, evidence, and memory

Postgres stores durable application information:

- chat sessions and session state;
- user and audit information;
- reviewed long-term memory;
- evidence source metadata and ingestion jobs;
- extracted chunks, full-text indexes, and embeddings;
- review status, lifecycle, and ownership rules.

Postgres is a strong fit because those records need transactions, explicit lifecycle states, relational links, filtering, and auditability. With pgvector and full-text search, it also supports durable-memory retrieval and the evidence-search fallback. OpenSearch holds a rebuildable Gold evidence projection for large-scale lexical/vector retrieval; it does not own source validity or memory lifecycle.

## Search and observability responsibilities

OpenSearch is the scalable search engine for rebuildable Gold evidence projections. The current uploaded-evidence path combines BM25 and vector candidates with metadata filters and reciprocal rank fusion. Postgres still owns source identity, access scope, lifecycle, ingestion jobs, citation text, and reviewed memories. An optional bounded HTTP reranker adapter is implemented and defaults off;
no installed cross-encoder model or measured gain is established by that adapter.

In the extended observability design, Prometheus owns raw metrics and the selected log backend (Loki or OpenSearch) owns raw logs. Backend tools will query bounded windows; Kubernetes discovery will supply workload identity. These integrations remain roadmap work. Uploaded event/metric queries do not implement them, and a text mention must not automatically become a graph dependency.

The frontend displays the graph, document citations, telemetry findings, job progress, and reviewed memory together. It accesses all of them through backend APIs, never through browser-held database or provider credentials.

## The storage boundary in one sentence

> Neo4j answers how systems relate. Postgres records what the application knows, what evidence it has processed, and what humans have approved. AI models can reason over bounded results but do not become the source of truth.

## How an investigation flows through the application

This section teaches the workflow as an operator experiences it.

### Workflow A: explore a dependency graph

1. The user opens the graph workspace.
2. The frontend asks the backend for systems and directed dependency relationships.
3. The backend reads the graph from Neo4j and returns stable nodes and edges.
4. Cytoscape renders the topology.
5. The user selects a system, sees its properties, and can focus on downstream impact or upstream root-cause candidates.

The point is not merely visualization. The graph creates a shared operational model. It makes dependency direction explicit and prevents the assistant from treating a list of service names as if it were an impact analysis.

### Workflow B: import dependency data safely

Dependency data changes can alter investigations, so import is intentionally a preview-first workflow.

```text
CSV file
-> parse and validate each row
-> show systems, relationships, and row-level issues
-> user explicitly applies the valid result
-> graph is updated
```

This design avoids a common operational mistake: allowing an uploaded spreadsheet to silently rewrite the system of record. The user sees what will happen before the graph changes.

### Workflow C: ask an investigation question

Consider the question: “If Payment API is failing, what could be affected, and do we have any relevant previous evidence?”

The system handles it as a structured investigation:

```text
question
-> resolve “Payment API” to a real system ID
-> retrieve relevant dependency facts
-> retrieve relevant uploaded evidence or reviewed memory
-> build an evidence brief
-> write a readable answer
-> verify the answer against the evidence brief
-> return answer, citations, graph actions, and limitations
```

The answer can drive UI behavior: highlight the returned systems, fit the relevant graph region, and display evidence references. This is better than an answer that exists only as text.

### Workflow D: upload operational evidence and turn it into reusable knowledge

Uploaded documents are handled as evidence first, not as automatic truth.

```text
upload document
-> preview and classify it
-> review possible system associations
-> confirm the intended associations
-> process it into searchable evidence
-> retrieve it with citations when relevant
-> optionally draft a reusable memory
-> human reviews the memory before it becomes trusted long-term context
```

The review step matters. An uploaded report can be incomplete, outdated, or wrong. A model-generated summary can also omit important caveats. The product therefore keeps the original source and asks for human confirmation before promoting a lesson into durable memory.

## Current implementation details worth explaining

The browser mounts `/graph`, `/import` and `/memory-review` in [App.tsx](../../frontend/src/App.tsx).
[GraphWorkspace](../../frontend/src/components/GraphWorkspace.tsx) keeps Chat and
Inspector in a dock next to the graph; the saved-chat chooser uses HTML controls,
not a native select popup. [CSV preview pagination](../../frontend/src/components/import/importPreviewPagination.ts)
bounds displayed rows without changing backend preview/apply validation.
[DocumentReview](../../frontend/src/components/import/DocumentReview.tsx) provides
subtype selection and optional source-backed proposals before confirmation.
A resizable helper in source is not proof that a draggable split is mounted.

Stable IDs connect ordinary graph controls, the inspector and
[chat-driven graph actions](../../frontend/src/graph/chatGraphAction.ts).
`answer`, `data`, `aiExplanation` and references serve different UI purposes.
New agent coverage/query metadata is returned by the backend runner, but the
current [frontend result type](../../frontend/src/graph/types.ts) does not establish
an interactive coverage inspector. Describe only what the mounted UI renders.

[FastAPI](../../backend/app/main.py) mounts six router families: graph, CSV import,
AI/session/memory, evidence, shared knowledge search and Telegram. Most domain
handlers and database/model clients are synchronous. FastAPI supports async
handlers, but this application is not an end-to-end nonblocking database pipeline.
Its [Postgres helper](../../backend/app/core/postgres.py) opens short-lived psycopg
connections; a production connection pool is not shown there.

The [local Compose file](../../compose.yaml) starts frontend, backend, two workers
and Docling. It does not provision local Neo4j, Postgres or OpenSearch servers.
The company stack has its own seven-service configuration and host Docling.
These are deployment variants of the application, not evidence of a microservice
per backend domain. Telegram is a [thin channel adapter](../../backend/app/api/telegram_routes.py)
over the same services, not a separate investigation engine.

For graph/CSV details, inspect [the actual header catalogue](../../backend/app/services/csv_import/csv_import_fields.py)
and [queries](../../backend/app/repositories/graph_queries.py). The local source
currently retains `source_system_id` and `protocol`, even though an older parser
docstring still says five columns. Direct neighbors are included even with
`propagate=false`; longer impact paths require all hops to propagate. The company
[bounded traversal helper](../../company-context/company_code/backend/app/repositories/graph_reachability.py)
is distinct from local variable-length Cypher.

Conversation-aware retrieval and [structured evidence coverage](agent-design.md#how-follow-up-retrieval-and-evidence-coverage-work-today)
now run inside the local agent nodes. They keep the original question, bound
follow-up lookups, and expose remaining gaps; they do not turn the project into
a supervisor/specialist system or prove real-model quality.

## Repository code walkthrough: frontend requests and backend boundaries

These excerpts illustrate the current local application. They make the broader interview design below concrete without implying that every integration in the completed-architecture scenario is implemented. Read this path as: **React hook -> API client -> FastAPI route -> service -> repository**.

### 1. Keep the HTTP route thin and delegate graph behavior

Source: [backend/app/api/graph_routes.py](../../backend/app/api/graph_routes.py). Excerpt from the surrounding class or function.

```python
@router.get("/affected/{system_id}")
def list_affected_systems(
    system_id: str,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, list[str]]:
    """Return systems affected by propagation from the requested failed system."""

    return {"affected": service.list_affected_systems(system_id)}
```

Source: [backend/app/services/graph/dependency_graph_service.py](../../backend/app/services/graph/dependency_graph_service.py). Excerpt from the surrounding class or function.

```python
def list_affected_systems(self, system_id: str) -> list[str]:
    """Return affected systems."""
    return self._repository.list_affected_systems(system_id)
```

The route binds the path parameter, receives a `GraphService` through FastAPI `Depends`, and returns the contract `{"affected": [...]}`. Dependency injection separates route code from service construction and allows a replacement service in tests. This service method delegates directly to its repository because it needs no extra orchestration; other service operations perform domain validation and coordination.

The repository owns Neo4j queries and traversal semantics, including propagation. The route does not build Cypher. Returned values are stable system IDs that the UI can match to graph nodes.

### 2. Centralize frontend requests in a typed API client

Source: [frontend/src/api/graphApi.ts](../../frontend/src/api/graphApi.ts). Excerpt from the surrounding class or function.

```typescript
getAffectedSystems(systemId: string): Promise<{ affected?: string[] }> {
  return this.requestJson<{ affected?: string[] }>(
    `${this.graphBaseUrl}/affected/${encodeURIComponent(systemId)}`
  );
}
```

The method encodes the system ID safely into the URL and declares the response shape with TypeScript. Its injected `requestJson` helper handles the HTTP request. Keeping calls in `frontend/src/api` gives hooks and components one place to use the backend contract and allows request helpers to be replaced in tests.

TypeScript checks how application code uses the response; the generic type does not validate arbitrary JSON at runtime. Database credentials and model-provider calls stay in the backend.

### 3. Let a React hook own asynchronous loading and error state

Source: [frontend/src/hooks/useGraphData.ts](../../frontend/src/hooks/useGraphData.ts). Excerpt from the surrounding class or function.

```typescript
async function loadQueryResult(loadResult, setResult) {
  setLoading(true);
  setError("");
  setResult([]);

  try {
    setResult(await loadResult());
  } catch (error) {
    setError(error.message);
  } finally {
    setLoading(false);
  }
}

async function loadAffectedSystemsForSelectedNode() {
  await loadQueryResult(
    () => graphDataLoader.loadAffectedSystems(selected),
    setAffected
  );
}
```

`loadQueryResult` sets loading state, clears stale errors and results, awaits the request, and resets loading in `finally` whether the call succeeds or fails. `loadAffectedSystemsForSelectedNode` supplies the selected ID and the appropriate state setter, so the same loading behavior can support several graph query types.

The hook uses `GraphDataLoader`, which delegates to the API client and normalizes an absent `affected` field to an empty list. React setters trigger rendering; graph action and highlighting code can then use those IDs. Fetching, rendering, and graph interaction have separate responsibilities.

### 4. Explain the full request with one concrete example

For a selected system `PAYMENT_API`, the hook asks its loader for affected systems. The API client sends `GET /api/graph/affected/PAYMENT_API`; FastAPI calls the service, which delegates to the Neo4j repository. The returned `affected` IDs become hook state that the graph workspace can use to highlight matching nodes. A failed query becomes error state, and the loading indicator is cleared.

**How to explain it in an interview:** "The frontend sends user intent through typed API clients, and hooks manage asynchronous state. FastAPI handles the HTTP boundary, services own application behavior, and repositories own database access. Stable IDs connect the backend result to selection and highlighting in the graph UI."

## System-design interview format

### Interviewer: “Walk me through the system you designed.”

**Short answer:**

> I designed a dependency-intelligence platform with a React and Cytoscape workspace, a FastAPI application boundary, Neo4j for dependency topology, and Postgres for transactional application state and searchable evidence. A LangGraph workflow lets an AI routing agent call only approved typed tools. The workflow gathers graph, document, and historical-memory evidence, a reasoning model writes the answer, and a verifier checks that the claims match the evidence. I split the system by data responsibility rather than forcing graph relationships, transactions, documents, and vectors into one store.

**Deeper whiteboard answer:**

```text
Browser
  React + TypeScript + Cytoscape
        |
        | JSON REST or multipart upload
        v
FastAPI route layer
  request schema, HTTP validation, dependency injection, error mapping
        |
        v
Service layer
  graph rules, import preview/apply, chat orchestration, evidence lifecycle
        |
        +----------------------+-----------------------+
        |                      |                       |
        v                      v                       v
Neo4j repositories      Postgres repositories   Model clients
dependency topology     sessions/evidence/RAG   routing/reasoning/
and traversal           memory/audit/jobs       verification/embedding
        ^                      ^                       ^
        +----------------------+-----------------------+
                               |
                         LangGraph state
                   typed tools + bounded control flow
```

The request path follows a deliberate layering rule:

```text
transport concern -> domain concern -> persistence concern
FastAPI route      -> service        -> repository
```

- The **route** understands HTTP: request models, path/query parameters, status codes, and error translation.
- The **service** understands product rules: valid system types, import safety, retrieval limits, and workflow coordination.
- The **repository** understands one storage technology: Cypher and Neo4j result mapping, or SQL and Postgres row mapping.
- The **frontend** understands presentation and user interaction, not database access or model credentials.

This style is a pragmatic layered architecture. It was chosen because the application has several changing integrations, but it is not large enough to justify a heavy microservice estate. The boundaries make each part replaceable and testable without adding a network hop for every domain.

### Interviewer: “Why is this a modular monolith rather than microservices?”

> The graph, chat, memory, and evidence domains are separated in code, but they ship behind one FastAPI application. That gives us one deployment and simple in-process coordination across the domain services. Repository and service boundaries keep domain logic modular, while document conversion and ingestion workers run as independently scalable background workloads. Splitting too early would add distributed transactions, service discovery, versioned inter-service contracts, and operational overhead before the traffic pattern proves the need.

The asynchronous memory/evidence worker is the first natural independent workload because extraction and embedding are slower and more resource-intensive than normal API reads. The design already returns job state instead of keeping a browser request open for the entire pipeline.

### Interviewer: “What are the most important non-functional requirements?”

| Requirement | Design response |
| --- | --- |
| Correctness | Stable `systemId` values, directed `AFFECTS` semantics, parameterized queries, and claim verification |
| Safety | Preview-before-apply imports, read-only graph chat, typed tools, allowlisted fields/operators, and human memory review |
| Auditability | Session events, tool traces, evidence provenance, citation labels, job state, and review status |
| Reliability | Short-lived DB contexts, bounded model/tool loops, concurrency controls, partial-evidence answers, and explicit failure states |
| Performance | Shared Neo4j driver, bounded traversal/query limits, indexed Postgres retrieval, candidate limits, and background ingestion |
| Evolvability | Routes, services, repositories, model clients, and retrieval contracts are separated |
| Security | Secrets stay in backend configuration; the browser never receives DB/model credentials; model output is not executable query text |

### Interviewer: “What trade-offs did you accept?”

- A modular monolith is simpler to operate, but one API deployment still contains several domains.
- Two databases match the data shapes well, but require clear ownership rules and operational knowledge for both.
- A verifier adds latency and model cost, but is valuable for operational claims where fluent unsupported text is dangerous.
- OpenSearch provides scalable hybrid evidence retrieval, while Postgres retains authoritative source, lifecycle, memory, and audit records. Rebuildable search projections add synchronization and operational work, so Postgres full-text/pgvector retrieval remains a fallback.
- Docling handles supported OCR/layout/table conversion, while native PDF/DOCX parsers remain an explicitly selected lightweight alternative, not an automatic downgrade after failed OCR. Rich conversion improves evidence coverage but adds model-artifact, CPU/GPU, timeout, and deployment requirements.

## Interview-ready explanations and project narrative

### Why did you use a graph database?

> Service dependencies are relationships, not just rows. A graph database makes downstream impact and upstream root-cause traversal direct and explainable. It also gives the AI workflow stable graph facts instead of asking a model to infer topology from text.

### Final project narrative

> My project is an evidence-based dependency investigation platform. It starts with a graph model of services because topology is the foundation for impact analysis. I use a React graph workspace for operators and a FastAPI backend to keep UI, services, and data access separate. Neo4j owns dependency truth, while Postgres owns session state, evidence, memory, and audit lifecycle. A LangGraph workflow turns a user question into a bounded investigation: resolve entities, call approved graph or evidence tools, synthesize an answer, and verify that the answer is supported. The RAG pipeline uses Docling conversion and an explicitly selected native-parser alternative, traceable Silver elements, parent-child Gold chunks, backend-owned embeddings, OpenSearch hybrid evidence retrieval, Postgres/pgvector memory retrieval, citations, evaluation, and reviewed memory promotion. Prometheus metrics, a selected log backend and Kubernetes discovery are planned sources for bounded live observability evidence. The consistent principle is that models can plan, summarize, and rank, but deterministic backend services own identity, query execution, lifecycle, and trust.

### How to use this guide in an interview

Do not recite the entire architecture. Use progressive depth:

1. **Start with the problem and outcome (20–30 seconds).** Explain that fragmented dependency and operational knowledge makes incident investigation slow and that the platform combines graph facts, cited evidence, and reviewed historical learning.
2. **Give the architecture and ownership split (about 60 seconds).** React/Cytoscape, FastAPI, Neo4j, Postgres/pgvector, and LangGraph—with one sentence about what each owns.
3. **Trace one request.** The affected-systems endpoint is the cleanest API example. Walk from TypeScript client to route, service, repository, parameterized Cypher, stable IDs, and UI highlighting.
4. **Explain one difficult design decision.** Good choices are two authoritative stores plus a rebuildable search projection, typed tools instead of generated queries, verifier latency versus grounding, or Postgres fallback behind OpenSearch.
5. **Explain how the complete architecture works together.** Trace Docling/OCR into Silver elements, parent-child Gold chunks into hybrid retrieval, and graph-scoped Prometheus/Loki/Kubernetes evidence into the LangGraph tool loop. Explain why Postgres remains authoritative and OpenSearch is rebuildable.
6. **Finish with evidence.** Mention focused tests for routes, graph mapping, chat routing, tool traces, retrieval, memory, and ingestion rather than saying only that the design is scalable or safe.

A concise resume bullet can be expanded like this:

> Built a React/FastAPI dependency-intelligence platform using Neo4j graph traversal, authoritative Postgres/pgvector evidence and memory with OpenSearch hybrid search, and a bounded LangGraph agent workflow with typed tools, citations, durable memory, and answer verification.

If asked “what did you personally design?”, explain the boundaries, trade-offs, tests, and failure behavior you can defend. Use one complete investigation to show how graph topology, document lineage, search, live telemetry, and governed memory cooperate rather than simply listing technologies.

## Source material for this study guide

This guide draws on the root application's code examples, the platform architecture and RAG documentation, and the explanatory patterns in `C:\Users\86159\Documents\HTX\IPOS Final Sharing.pptx`. The IPOS deck informed the discussion of ingestion, chunking, retrieval, asynchronous enrichment, and evaluation. Its patent-specific components are treated as reference concepts rather than claims about this application.

## Continue reading

For the actual HTTP, Neo4j, Postgres, and model call chains, read [API design and request flows](api-design-and-request-flows.md). The [agent guide](agent-design.md), [RAG guide](rag-design.md), and [reliability/day-2 guide](reliability-and-day-2-operations.md) cover those topics in depth.
