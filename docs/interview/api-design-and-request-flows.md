# API design and request flows

[Interview index](README.md)

This is a teaching guide for explaining the system in an interview. It connects the resume-level story to the real implementation: system design, API design, Neo4j and Postgres access, agent orchestration, and the RAG lifecycle. Code excerpts are shortened only for readability and name the repository file they come from.

## Application design

The current public families include graph, import, AI/session/memory, evidence
and shared `/api/knowledge/search`. The four walkthroughs group user journeys;
they are not a complete enumeration of routers. `/api/v1` adapters and runtime
gateway switching in the reliability scenarios are proposed controls, not the
registered API contract shown by this source.

For Docling documents, upload queues preparation before the review response is
ready. The evidence worker converts and saves the normalized artifact; explicit
confirmation queues indexing that reuses it. The memory worker runs with
`--memory-only` in the company setup. Both workers and API share an image.
New ingestion also builds parents and projects children to OpenSearch; projection
failure can leave successful Postgres ingestion needing repair.

Document search uses BM25 plus filtered vectors and backend RRF, followed by
Postgres validation and content filters. Optional exact-term boosts and HTTP
reranking are configurable; normalized identifier indexing is a future extension. Shared search
adds active memory; parent expansion is an explicit separate operation.

The company stored-document refresh maintenance entrypoint is `python -m app.rag_refresh`, not a
public HTTP or chat write API. See [refresh behavior](../../handover/company/operations.md#understand-stored-document-refresh-and-handle-failures)
and [the separate document evaluator](rag-evaluator.md). The code excerpts below distinguish local SDK calls from
the company's OpenAI-compatible provider boundary.

## Current route additions and source-specific differences

The four paths below group interview journeys. [Application assembly](../../backend/app/main.py)
actually mounts graph, import, AI/session/memory, evidence, shared knowledge and
Telegram routers, plus `/health`. These routes are unversioned. Production
version adapters later in the study material are proposals.

| Route or operation | What the current implementation does |
| --- | --- |
| `GET /api/evidence/sources/{source_id}/document-review` | Load source/section passages and review anchors |
| `POST .../document-review/proposals` | Propose bounded subtype-specific items; this does not accept them or index them |
| `PUT .../document-review` | Validate checksum, passage digest, supported subtype and exact quotations, then save source metadata |
| `POST /api/knowledge/search` | Merge document and active-memory results with independent backend diagnostics and Postgres rechecks |
| `POST /api/ai/query-graph` | Run session/routing and bounded tool orchestration; the runner includes retrieval context and coverage metadata |
| `python -m app.rag_refresh` | Company-only operator CLI, not an HTTP write endpoint or a graph-chat tool |

Source: [document review routes](../../backend/app/api/evidence_routes.py),
[shared search](../../backend/app/services/knowledge/service.py),
[workflow runner response](../../backend/app/services/ai_agent/langgraph_workflow/workflow.py).
Review save and memory approval are distinct writes. A saved active review does
not replace indexed passages; the company refresh command does that explicitly.
The local tree does not contain that CLI automatically.

Document search has an ordinary result limit up to 20; report-v22 evaluation
clamps its own K to ten. `searchKnowledge` also bounds its merged results to 20.
The typed agent `searchKnowledge` tool separately caps its limit at ten. These
are different contracts, not a single global top-K constant.
Search query hints do not grant access: the tools obtain team scope from run
context, while the present browser identity and caller-supplied API scope still
need trusted authentication/authorization for production isolation.

## Contents

- [Application design](#application-design)
- [Current route additions and source-specific differences](#current-route-additions-and-source-specific-differences)

- [Browser routing, Nginx, API requests, and middleware](#browser-routing-nginx-api-requests-and-middleware)
  - [Company Coder incident: why local API requests worked but remote requests failed](#company-coder-incident-why-local-api-requests-worked-but-remote-requests-failed)
- [API design: stable contracts over clever endpoints](#api-design-stable-contracts-over-clever-endpoints)
- [API design interview questions](#api-design-interview-questions)
- [How the API calls Neo4j](#how-the-api-calls-neo4j)
- [How the API calls Postgres](#how-the-api-calls-postgres)
- [The four main API paths and their CRUD scenarios](#the-four-main-api-paths-and-their-crud-scenarios)
  - [HTTP methods through a simple notes scenario](#http-methods-through-a-simple-notes-scenario)
  - [PUT versus PATCH: replacement versus partial update](#put-versus-patch-replacement-versus-partial-update)
  - [Idempotency: what happens when a request is repeated?](#idempotency-what-happens-when-a-request-is-repeated)
  - [Why an AI message uses POST rather than GET or PUT](#why-an-ai-message-uses-post-rather-than-get-or-put)
- [Path 1: direct graph API](#path-1-direct-graph-api)
  - [API design example: trace one real graph endpoint](#api-design-example-trace-one-real-graph-endpoint)
- [Path 2: Graph Chat, session, and memory API](#path-2-graph-chat-session-and-memory-api)
- [Path 3: dependency CSV import API](#path-3-dependency-csv-import-api)
- [Path 4: evidence upload, ingestion, and retrieval API](#path-4-evidence-upload-ingestion-and-retrieval-api)
- [One scenario that uses all four paths](#one-scenario-that-uses-all-four-paths)
- [Compatibility, versioning, and reliability](#compatibility-versioning-and-reliability)
- [Continue reading](#continue-reading)

## Browser routing, Nginx, API requests, and middleware

### Where each part runs

The current app uses `BrowserRouter`. React runs in the browser, Nginx serves
the compiled frontend and proxies API requests, and Uvicorn runs FastAPI.

```text
Browser: http://localhost:8080
  -> Docker host port 8080 -> frontend container, Nginx port 80
       -> static HTML, JavaScript, CSS -> browser executes React
       -> /api/... -> backend container, Uvicorn/FastAPI port 8000
                       -> route -> service -> repository -> database
```

In [frontend/Dockerfile](../../frontend/Dockerfile), the Node build stage runs
`npm ci` and `npm run build`. The runtime stage copies `dist` to
`/usr/share/nginx/html` in an Nginx image. Node builds the application; it is
not the deployed frontend server.
[compose.yaml](../../compose.yaml) maps `8080:80` for the frontend and also
publishes the backend on port `8000`. The browser normally uses Nginx on
`8080`; containers can reach the backend using the Compose service name
`backend`. The browser does not need to resolve that internal hostname.

### BrowserRouter: choosing a screen without a document reload

[App.tsx](../../frontend/src/App.tsx) defines these frontend routes:

| Path | Rendered screen |
| --- | --- |
| `/graph` | `GraphWorkspace` |
| `/import` | `ImportWorkspace` |
| `/memory-review` | `MemoryReviewWorkspace` |
| `/` or an unmatched path | Client-side navigation to `/graph` with history replacement |

`BrowserRouter` uses the browser History API. When a user normally clicks a
`NavLink` in [DashboardShell.tsx](../../frontend/src/components/DashboardShell.tsx),
React Router updates the address bar and renders the matching component without
requesting a new HTML document. Back and Forward navigation also work. Screens
can still make API requests when loading; avoiding a document reload does not
eliminate network activity.

`<Navigate to="/graph" replace />` is client-side navigation after React loads,
not an Nginx HTTP redirect. React decides which component to render; it does
not configure a server endpoint for every screen.

See the [BrowserRouter reference](https://reactrouter.com/api/declarative-routers/BrowserRouter).

### Why refreshing /memory-review needs an Nginx fallback

Opening a direct link or refreshing sends `GET /memory-review` to Nginx before
React can choose a screen. There is no physical `memory-review` page in `dist`.
Without server support, that request would normally return a file-not-found
response even if navigation inside the already-loaded app worked.

[frontend/nginx.conf](../../frontend/nginx.conf) supplies that support:

```nginx
root /usr/share/nginx/html;
index index.html;

location / {
    try_files $uri $uri/ /index.html;
}
```

For a normal page GET, Nginx checks for a file at the requested path, then a
directory, and otherwise internally falls back to `/index.html`. Existing
JavaScript and CSS files are served directly. For `/memory-review`, the browser
receives the application HTML while its address remains `/memory-review`.
After the JavaScript loads, BrowserRouter reads that path and renders memory
review. This is client-side rendering, not server-side React rendering.

See the [Nginx try_files reference](https://nginx.org/en/docs/http/ngx_http_core_module.html#try_files).

### HashRouter compared with BrowserRouter

| Question | BrowserRouter, used here | HashRouter, alternative |
| --- | --- | --- |
| Example URL | `http://localhost:8080/memory-review` | `http://localhost:8080/#/memory-review` |
| Path sent to server on refresh | `/memory-review` | `/` |
| Where React reads the screen route | URL path | URL fragment after `#` |
| Server support for screen deep links | SPA fallback required | Fragment route does not require a fallback |

Browsers do not send the URL fragment to the server. HashRouter is useful on
static hosts where fallback rules cannot be configured. The current Nginx
configuration already supports BrowserRouter's clean paths. Switching the
frontend router would not change `/api/...` endpoint routing.

See the [HashRouter reference](https://reactrouter.com/api/declarative-routers/HashRouter).

### Screen URLs and API URLs have different responsibilities

`/graph` selects the graph screen. `GET /api/graph/full` retrieves its data.
The frontend API client explicitly makes the data request; BrowserRouter does
not route `fetch()` calls.

[graphOptions.ts](../../frontend/src/constants/graphOptions.ts) defines:

```ts
export const API_ROOT = import.meta.env.VITE_API_ROOT || "http://localhost:8000/api";
export const API_BASE = import.meta.env.VITE_GRAPH_API_BASE || `${API_ROOT}/graph`;
```

The Docker build and Compose build arguments set `VITE_API_ROOT=/api`. With no
graph-base override, `GraphApiClient.getFullGraph()` in
[graphApi.ts](../../frontend/src/api/graphApi.ts) requests `/api/graph/full`.
The leading slash makes this relative to the current origin, so from
`http://localhost:8080/graph` the browser calls
`http://localhost:8080/api/graph/full`.

Vite embeds these values in JavaScript at build time. Changing only the runtime
environment of the Nginx container does not update an existing frontend bundle.
In local development, the default instead targets `http://localhost:8000/api`.
The current [vite.config.ts](../../frontend/vite.config.ts) has no API proxy.

### Nginx reverse proxy and the complete API round trip

The current API location is:

```nginx
location /api/ {
    proxy_pass http://backend:8000;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

For `/api/graph/full`, `/api/` is a more specific prefix match than `/`.
Nginx forwards the HTTP request to `backend:8000` instead of serving React HTML.
This is reverse proxying: the browser calls Nginx, which makes a separate
upstream connection and relays the response. It is not an HTTP redirect telling
the browser to visit the internal backend hostname.

```text
GraphApiClient.getFullGraph()
-> fetchJson -> browser GET /api/graph/full
-> Nginx /api/ proxy -> backend:8000/api/graph/full
-> Uvicorn -> FastAPI middleware/routing
-> graph_routes.get_full_graph -> injected GraphService
-> DependencyGraphService -> Neo4jGraphRepository -> Neo4j
-> Python dictionaries/lists -> FastAPI JSON response
-> Nginx -> browser fetchJson -> frontend state and graph rendering
```

[graph_routes.py](../../backend/app/api/graph_routes.py) combines the router
prefix `/api/graph` with the handler path `/full`. Routes handle HTTP contracts,
services own domain behavior, and repositories own database access. For writes,
the same proxy forwards the method and body: for example, a JSON
`POST /api/graph/systems` is validated by FastAPI and the service before writing.
Nginx does not perform that semantic validation or execute database queries.

[fetchJson.ts](../../frontend/src/api/fetchJson.ts) parses successful JSON and
throws errors for unsuccessful responses. It also rejects successful responses
with a non-JSON content type, which helps reveal accidental HTML fallback for
an API request.

The absence of a URI suffix in `proxy_pass http://backend:8000;` preserves
`/api/graph/full`. Changing it to `proxy_pass http://backend:8000/;` would replace
the matched `/api/` prefix and send `/graph/full`, which does not match the
current FastAPI graph route. Query parameters are also forwarded in this
configuration.

See the [Nginx proxy_pass reference](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass).

### Company Coder incident: why local API requests worked but remote requests failed

**First separate the browser from the frontend server.** React executes in
the user's browser. The frontend server supplies HTML, JavaScript and CSS to
that browser. A proxy rule gives the server an additional job: receive an API
request, pass it to the backend, and relay the backend's response.
Think of the frontend server as a receptionist: it supplies the application
files itself and passes data requests to the backend counter.

#### Why it worked on the local machine

The local development default in
[graphOptions.ts](../../frontend/src/constants/graphOptions.ts) is:

```ts
export const API_ROOT = import.meta.env.VITE_API_ROOT || "http://localhost:8000/api";
```

With the browser and backend on the same computer, a browser request to
`localhost:8000` reaches that computer's backend directly. The frontend dev
server does not need to forward it; the different ports still require the
backend's CORS handling described below.

```text
Local development, all on your computer:
  Browser loads React from Vite:5173
  Browser fetches data directly from localhost:8000/api/...

Local Compose:
  Browser -> localhost:8080/api/... -> Nginx -> backend:8000/api/...
```

The local Compose path already has a forwarding rule in
[nginx.conf](../../frontend/nginx.conf):

```nginx
location /api/ {
    proxy_pass http://backend:8000;
    # Other proxy headers omitted.
}
```

#### Why the Coder address needed different routing

In Coder, the browser runs on the user's computer while the frontend and
backend run remotely. The browser reaches the frontend through a Coder-forwarded
URL. A browser request to `localhost:8000` would still target the user's
computer, not the remote backend. Here, localhost means the host visible to
the process making the connection; those hosts differ.

The failing company build instead used:

```text
VITE_API_ROOT=../8000/api
VITE_AI_API_BASE=../8000/api/ai
```

The browser interprets `../8000/api` as a relative URL path: move up a path
level, then use a path segment named `8000`. It does not switch network ports.
These simplified addresses show the distinction; the actual Coder URL may
include a forwarding prefix or a separate hostname:

```text
http://example.test:8080/8000/api   -> port 8080, path /8000/api
http://example.test:8000/api        -> port 8000, path /api
```

The recorded request stayed on the frontend side and received the SPA's HTML
fallback instead of FastAPI's JSON. The client reported:

```text
Expected JSON from ../8000/api/evidence/uploads/preview, but received text/html
```

An HTML response here is a routing clue: the request received webpage content
where API data was expected. It does not by itself show a backend JSON bug.

#### Local versus company: the same endpoint side by side

The example below uses `POST /api/evidence/uploads/preview`. The hostname
`coder-frontend.example.test` is illustrative, not a real company address.
The failed URL assumes the frontend document is served at `/`; a forwarding
prefix can change the resolved path, but `../8000` still cannot select a port.

| Detail | Local development, direct API | Company before, failed | Company after, proxy fix |
| --- | --- | --- | --- |
| Browser runs on | User's laptop | User's laptop | User's laptop |
| Backend runs in | Same laptop | Remote Coder environment | Remote Coder environment |
| API root | Default `http://localhost:8000/api` | `../8000/api` | `/api` |
| Full browser request URL | `http://localhost:8000/api/evidence/uploads/preview` | `https://coder-frontend.example.test/8000/api/evidence/uploads/preview` | `https://coder-frontend.example.test/api/evidence/uploads/preview` |
| Who connects to FastAPI? | Browser directly | Request stays on frontend; does not reach FastAPI | Vite forwards to `http://127.0.0.1:8000/api/evidence/uploads/preview` |
| Result | Backend response, with CORS configured | Frontend HTML instead of expected JSON | Backend response relayed through Vite |

These are different configurations. The literal `../8000/api` setting would
not normally work locally either. Local success is explained by the direct
localhost default or the separate local Compose/Nginx path above; the source
default does not establish every historical local environment override.
In `localhost:8000`, the colon selects a port. In `/8000/api`, `8000` is only
a path segment.

#### The recorded fix and where its code belongs

The correction used these frontend build values:

```text
VITE_API_ROOT=/api
VITE_AI_API_BASE=/api/ai
```

The browser then requests `/api/...` on the same public origin as the frontend.
The historical company `frontend/vite.config.ts` added a shared forwarding rule:

```ts
const backendProxy = {
  "/api": {
    target: "http://127.0.0.1:8000",
    changeOrigin: true,
  },
};

// Relevant settings only; merge with the existing company configuration.
export default defineConfig({
  server: { proxy: backendProxy },
  preview: { proxy: backendProxy },
});
```

`/api` selects which requests to forward; `target` selects their destination.
With no path rewrite, `/api/evidence/uploads/preview` reaches the same backend
path. `changeOrigin` adjusts the upstream Host header; the proxy target is
what chooses port 8000. This is server-side forwarding, not a browser redirect.

#### Why the fixed request has two different full URLs

The public HTTPS URL and internal HTTP URL are two connections in the same
API round trip. The browser makes the first connection; Vite makes the second.

| Step | Browser to frontend | Vite to backend |
| --- | --- | --- |
| Caller | Browser on the user's laptop | Vite process inside Coder |
| Full destination URL | `https://coder-frontend.example.test/api/evidence/uploads/preview` | `http://127.0.0.1:8000/api/evidence/uploads/preview` |
| How the destination is chosen | React requests `/api/...`; the browser adds the current frontend origin | Vite matches `/api` and uses the configured proxy target |
| Request data | Browser sends the POST and multipart upload | Vite forwards the POST, body and path |
| Response | Browser receives the response from the frontend origin | FastAPI responds to Vite, which relays it to the browser |

The browser does not connect to the internal URL or navigate to another page.
Its network request remains addressed to the public frontend URL. The HTTPS
entry connection and internal HTTP connection are separate; the internal URL
does not instruct the browser to make an HTTP request.

`127.0.0.1` means the network environment of the caller: in browser code it
would mean the user's laptop, while in this proxy target it means the network
environment visible to Vite. The recorded host-networking setup let Vite reach
the backend there. This does not imply that loopback reaches a different
container under ordinary isolated container networking.

```text
User's laptop                      Remote Coder environment
Browser -- HTTPS /api/... --------> Vite Preview
                                      |
                                      | HTTP /api/... to 127.0.0.1:8000
                                      v
                                   FastAPI
                                      |
Browser <---- response ------------ Vite <---- backend response
```

The proxy's connection originates inside Coder. Company host networking made
`127.0.0.1:8000` reachable from that Vite process. In a normal isolated Compose
network, an upstream may instead be the service hostname `backend:8000`, as in
the local Nginx configuration.

The historical company settings also retained `base: "./"`, listening on
`0.0.0.0`, port 8080, strict-port mode and the Coder allowed-host entry.
`base` controls frontend asset URLs; it does not replace the API proxy.
The public `/api` path must also be routed to the frontend by the outer Coder
gateway; verify the actual browser URL before reusing this historical fix.

#### Why both npm run dev and npm run preview can work

| Command in this Vite project | Purpose | Proxy configuration |
| --- | --- | --- |
| `npm run dev` | Serve source for development with automatic updates | `server.proxy` |
| `npm run build` | Compile the frontend into `dist`; does not start a server | None |
| `npm run preview` | Serve the compiled `dist` for preview | `preview.proxy` |

`npm run` alone lists package scripts. Coder does not inherently require Preview;
the historical container happened to use it. A dev server can also work when
its proxy, listening address, allowed host and forwarded port are configured.
Serving with Preview requires a fresh build to include source or build-time
`VITE_*` changes. Production web serving is a separate deployment choice;
the local container uses Nginx.

The [original incident record](../../company-context/archive/raw/other_machine_environment.md#frontend-proxy-correction-for-coder-deployment-2026-08-21)
documents the fix. The current stored company snapshot's
[Vite configuration](../../company-context/company_code/frontend/vite.config.ts)
does not contain that proxy, and its Dockerfile is a generic Nginx build.
Do not present the historical snippet as verified current source or deployment.

**Interview answer:** "Locally, my browser could reach the backend through
localhost, or through the local Nginx proxy. In remote Coder, the browser and
backend were on different machines. A relative API value containing 8000 was
interpreted as a URL path, so requests received frontend HTML instead of JSON.
The recorded fix used /api and a Vite proxy to forward requests to the remote
backend. Both dev and preview can support that flow, but each has its own
proxy configuration."

### Forwarded headers and the health endpoint

| Directive | Role |
| --- | --- |
| `proxy_http_version 1.1` | Selects HTTP/1.1 for the upstream connection |
| `Host $host` | Passes the requested hostname |
| `X-Real-IP $remote_addr` | Passes the peer IP Nginx sees |
| `X-Forwarded-For $proxy_add_x_forwarded_for` | Appends that IP to the existing forwarding chain |
| `X-Forwarded-Proto $scheme` | Passes the scheme Nginx sees |

These headers carry request context. Backend use depends on proxy-header trust
configuration; forwarding a header does not by itself make every supplied
value trustworthy. This server block listens on HTTP port `80` and does not
configure TLS termination.

The separate exact-match location `location = /health` proxies to
`http://backend:8000/health`. FastAPI returns `{"ok": true}`. This confirms the
API process responds; the handler does not check database or model readiness.

### Middleware: shared behavior around backend requests

Middleware wraps application request handling. It can inspect a request, pass it
on, answer early, or modify a response. Typical uses include request logging,
timing, authentication, and CORS; these examples are not a claim that all are
installed here.

```text
Request  -> middleware -> route/dependencies -> service
Response <- middleware <- route/dependencies <- service
```

[backend/app/main.py](../../backend/app/main.py) explicitly installs
`CORSMiddleware`. Nginx is a separate reverse proxy process in front of the
application; FastAPI middleware runs inside the Python application. Middleware
also differs from `Depends(get_graph_service)`, which supplies a dependency to
a route, and from an exception handler, which converts an exception into a
response. The current app has custom HTTPException and generic-exception
handlers; request-validation errors follow their separate FastAPI handling.

See the [FastAPI middleware guide](https://fastapi.tiangolo.com/tutorial/middleware/).

### CORS: local development compared with the Nginx deployment

An origin is the combination of scheme, hostname, and port.

| Scenario | Page origin | Browser API destination | Cross-origin? |
| --- | --- | --- | --- |
| Typical Vite development | `http://localhost:5173` | `http://localhost:8000/api/...` | Yes, ports differ |
| Compose through Nginx | `http://localhost:8080` | `http://localhost:8080/api/...` | No |

CORS is a browser-enforced policy controlling script access to cross-origin
responses. For requests requiring a preflight, such as a cross-origin JSON POST,
the browser first sends an `OPTIONS` request containing the origin, requested
method, and requested headers. CORSMiddleware can answer that preflight before
the endpoint executes and add CORS headers to the actual response. Not every
cross-origin request needs a preflight; browser rules determine that.

Through Nginx, the internal hop to `backend:8000` does not change the origin
the browser sees, so normal same-origin API calls do not need CORS permission.
CORS is not authentication or authorization, and it does not prevent a
non-browser client from calling the API.

The current configuration is:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

This is a permissive configuration, not a complete setup for credentialed
cross-origin login. That use case requires explicit trusted origins and
appropriate method/header settings rather than relying on wildcards.

See the [FastAPI CORS guide](https://fastapi.tiangolo.com/tutorial/cors/).

### Troubleshooting by layer

| Symptom | First thing to check |
| --- | --- |
| Screen works through navigation but refresh returns 404 | SPA fallback and deployed Nginx configuration |
| API client receives HTML instead of JSON | API base URL and whether the request reached the `/api/` location |
| Backend gets `/graph/full` instead of `/api/graph/full` | URI suffix/trailing slash in `proxy_pass` |
| Nginx returns 502 | Backend availability, service hostname, network, and listening port |
| Browser reports a CORS error in development | Actual frontend origin, backend CORS response, and preflight result |
| API still uses the old host after an environment change | Frontend build-time Vite values; rebuild and redeploy the bundle |

The frontend wildcard route sends unknown screen paths to `/graph` after React
loads. Unknown `/api/...` paths stay in the backend proxy path and normally
produce an API 404; they should not be converted to successful React pages.

### Interview-ready explanation

> We deploy a React single-page application behind Nginx. BrowserRouter selects
> the screen using the URL and browser history. Nginx serves the built assets
> and falls back to index.html for frontend routes, so direct visits and
> refreshes work. Requests under /api are reverse-proxied to FastAPI with the
> path preserved. FastAPI routes delegate to services and repositories, then
> return structured JSON. Backend middleware applies shared behavior such as
> CORS, which matters during local development when the frontend and backend
> use different origins. In the container deployment, the relative /api URL
> keeps browser requests on the same origin.

## API design: stable contracts over clever endpoints

The API uses normal REST and multipart upload patterns because the frontend needs familiar operations:

- retrieve graph data;
- preview a CSV import before applying it;
- create or resume an investigation session;
- submit a chat question;
- upload and review evidence;
- poll a long-running ingestion job;
- review or approve durable memory.

The important API idea is not the URL shape. It is that responses return stable identifiers. A graph answer can identify nodes and edges for the UI to select or highlight. An evidence result can identify a source and a precise chunk. A memory result can identify the reviewed record that influenced an answer.

Stable IDs make an AI answer inspectable and actionable. “Payments may be affected” is weaker than “these three systems and these two dependency edges were returned by the graph traversal.”

## API design interview questions

### Interviewer: “How do you design write APIs?”

`POST /api/graph/systems` demonstrates the write pattern. Its Pydantic request model contains the system plus optional dependency edges. The service trims values, requires a stable ID and name, restricts `systemType` to `Internal` or `External`, and rejects incomplete edges before the repository executes `MERGE` queries. The route converts expected `ValueError` exceptions into `400 Bad Request` and returns `201 Created` on success.

For bulk CSV changes, the stronger design is preview then explicit apply:

```text
POST preview payload -> validate every row -> return proposed changes and issues
POST apply payload   -> write only after explicit user confirmation
```

That is a domain safety rule, not merely a UI convenience. Dependency writes alter later blast-radius and root-cause answers.

### Interviewer: “How is the AI API different from a normal CRUD endpoint?”

`POST /api/ai/query-graph` accepts `userId`, `sessionId`, `question`, and compact `history`. The route validates that the question is present and executes the chat service through a concurrency controller.

```python
@router.post("/query-graph")
def query_graph(request: GraphChatRequest, service=Depends(...), concurrency=Depends(...)):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="question is required.")
    return concurrency.run(
        request.userId,
        request.sessionId,
        lambda: service.answer_graph_query(
            request.question,
            request.history,
            user_id=request.userId,
            session_id=request.sessionId,
        ),
    )
```

The concurrency boundary prevents two requests for the same chat session from racing over shared state. The route maps a session-lock timeout to `409 Conflict`, global saturation to `429 Too Many Requests`, and invalid domain input to `400`. The response is structured rather than plain model text: it can contain the answer, session ID, tool trace, graph action, result data, verification state, and evidence references.

### Interviewer: “How do you make these APIs safe at production scale?”

- Authentication and authorization bind the request to a trusted principal and scope; a browser `userId` is attribution data, not proof of identity.
- Cursor pagination bounds large session, evidence, and graph-result lists.
- Request/correlation IDs and structured latency/error metrics connect route, service, repository, and model calls.
- Idempotency keys protect retryable create/apply operations, and content hashes identify repeated uploads.
- Versioned public contracts isolate breaking changes; additive changes remain compatible.
- Machine-readable error codes complement the human-readable `{ "error": "..." }` envelope.
- Asynchronous job APIs handle extraction, OCR, embedding, and enrichment without keeping browser requests open.

## How the API calls Neo4j

### Interviewer: “What actually happens between FastAPI and Neo4j?”

The call path is:

```text
React API client
-> FastAPI route
-> DependencyGraphService
-> Neo4jGraphRepository
-> shared Neo4j driver
-> short-lived session
-> parameterized Cypher
-> mapped Python dictionary/list
-> JSON response
```

`backend/app/core/neo4j.py` lazily creates and reuses one process-level driver:

```python
_driver = None

def get_driver(settings: Settings | None = None):
    global _driver
    if _driver is None:
        resolved = settings or get_settings()
        _driver = GraphDatabase.driver(
            resolved.neo4j_uri,
            auth=(resolved.neo4j_user, resolved.neo4j_password),
        )
    return _driver

def get_session():
    return get_driver().session()
```

The driver is the expensive, thread-safe connection-pool owner; it should be reused. A session is a lightweight unit of work and is opened with a context manager in the repository:

```python
def _run_records(self, query: str, params: dict | None = None):
    with self._session_factory() as session:
        result = session.run(query, params or {})
        return list(result)
```

Application shutdown calls `close_driver()` from FastAPI’s lifespan hook. This gives the connection pool a defined lifecycle.

The important safety choice is **parameterized, backend-owned Cypher**. Even the generic graph tool does not accept arbitrary query text. The service allowlists direction, fields, operators, return shapes, maximum depth, and result limit; the repository builds Cypher only from those validated structural choices and passes values as parameters.

## How the API calls Postgres

### Interviewer: “How does SQL persistence work in the same request?”

For graph chat, the storage path is longer because the application persists conversation context around the AI workflow:

```text
POST /api/ai/query-graph
-> GraphChatService
-> MemoryCoordinator.prepare(...)
   -> PostgresSessionService
   -> PostgresSessionRepository
   -> load/create session, state, and recent events
-> LangGraph agent and tools execute
-> MemoryCoordinator.finalize(...)
   -> append user, tool, and assistant events
   -> upsert quick-access session state
-> structured response
```

`backend/app/core/postgres.py` supplies a short-lived psycopg connection with dictionary-shaped rows:

```python
@contextmanager
def postgres_connection():
    dsn = get_settings().postgres_dsn.strip()
    with psycopg.connect(dsn, row_factory=dict_row) as connection:
        yield connection
```

Repositories receive that connection factory, which makes them easy to test with a fake factory. SQL stays in the repository and uses parameters:

```python
def get_session(self, session_id: UUID, user_id: str):
    with self.connection_factory() as connection:
        row = connection.execute(
            """
            SELECT id, user_id, title, status, created_at, updated_at, ended_at
            FROM agent_sessions
            WHERE id = %s AND user_id = %s
            """,
            (session_id, user_id),
        ).fetchone()
    return dict(row) if row else None
```

`%s` placeholders are bound by psycopg; values are not concatenated into SQL. The connection context commits successful writes and rolls back on an exception. Each repository method therefore has a clear transaction boundary.

Session persistence uses two complementary shapes:

- `session_events` is the append-oriented history: user messages, assistant messages, and tool events. It is useful for replay and audit.
- `session_state` is a current JSON snapshot for fast access. An upsert increments its version whenever the latest state changes.

This is an event-plus-snapshot pattern. Events explain how the conversation evolved; the snapshot avoids rebuilding all working context from the full event history on every request.

### Interviewer: “Why not put graph and session data in the same database?”

The choice follows access patterns. Neo4j is optimized for variable-length relationship traversal. Postgres is better for ownership, transactions, lifecycle states, unique constraints, appendable events, filters, joins, and vector/full-text indexes. A single database could technically store both, but it would make one of the two dominant workloads less natural and would blur which store is authoritative for which fact.

## The four main API paths and their CRUD scenarios

The application has four main frontend-facing API groups. They share the same
FastAPI application, but each group represents a different domain workflow:

```text
/api/graph/*     -> direct dependency-graph operations
/api/ai/*        -> Graph Chat, sessions, and memory review
/api/import/*    -> dependency CSV preview and apply
/api/evidence/*  -> evidence upload, ingestion, retrieval, and promotion
```

All four appear to the browser under `/api`. In the container deployment,
Nginx forwards those requests to the FastAPI backend. FastAPI then selects the
router, service, and repository required for that operation.

### CRUD does not mean every API must expose all four operations

CRUD means:

| Operation | Typical HTTP method | Meaning |
| --- | --- | --- |
| Create | `POST` | Create a new resource or start a workflow |
| Read | `GET` | Retrieve a resource without changing it |
| Update | `PUT` or `PATCH` | Replace or partially modify an existing resource |
| Delete | `DELETE` | Remove a resource |

This project also has **command-style endpoints**. A command endpoint expresses
a domain action such as `approve`, `confirm`, `promote`, or `apply`. These
usually use `POST` because they trigger a validated state transition rather
than directly replacing a resource representation.

The API intentionally avoids unrestricted public delete operations. Graph
topology, evidence, sessions, and reviewed memory affect later investigations,
so removal belongs to controlled lifecycle workflows with authorization,
audit history, citation-impact checks, retention policy, and confirmation.
Completeness of the architecture does not mean exposing a destructive endpoint
for every resource.

### HTTP methods through a simple notes scenario

The following notes endpoints are teaching examples, not implemented project
routes. CRUD describes data operations; HTTP methods describe the request's
meaning. Neither automatically determines which SQL or Cypher is executed.

| Action | Example request | Intended behavior |
| --- | --- | --- |
| Create | `POST /notes` | Submit a new note; the server assigns an ID such as 42 |
| Read | `GET /notes/42` | Retrieve the saved note |
| Replace | `PUT /notes/42` | Set all of note 42's editable contents |
| Partially update | `PATCH /notes/42` | Change selected fields or apply specified edits |
| Delete | `DELETE /notes/42` | Remove the note |

POST means "process this submission" and also fits actions beyond creating
records. PUT means "make the resource at this address match this representation."
PUT can create a resource at that address if the API permits it. Both can write
to a database; their difference is the contract, not whether a write occurs.

### PUT versus PATCH: replacement versus partial update

Suppose note 42 currently contains:

```json
{"title": "Shopping", "text": "Buy milk"}
```

A partial update can change only its title:

```http
PATCH /notes/42
Content-Type: application/json

{"title": "Groceries"}
```

For this example's partial-field contract, the resulting note is
`{"title": "Groceries", "text": "Buy milk"}`. The omitted text stays unchanged.
PATCH formats vary: an API can instead accept an explicit list of edit operations.

A replacement supplies the complete editable representation:

```http
PUT /notes/42
Content-Type: application/json

{"title": "Groceries", "text": "Buy milk and eggs"}
```

If `text` is omitted from a PUT, the API may reject the request or remove/reset
that field according to its contract. Do not assume an omitted editable field
retains its previous value. Server-managed fields such as IDs and creation
timestamps need not be supplied as editable fields.

Interview answer: "PUT submits a complete replacement of a resource's editable
representation; PATCH applies a partial change. I use PATCH for changing one
field and PUT when the client owns the complete replacement representation."

### Idempotency: what happens when a request is repeated?

Idempotent means repeating an identical request has the same intended effect
on the server as sending it once. Responses, timestamps in logs, and incidental
request bookkeeping can differ.

| Method | Idempotent by HTTP semantics? | Example |
| --- | --- | --- |
| GET, HEAD, OPTIONS | Yes | Read data, retrieve headers, or inspect communication options |
| PUT | Yes | Repeatedly set note 42 to the same contents |
| DELETE | Yes | Repeatedly remove note 42; it remains absent |
| POST | Not guaranteed | Repeated submissions might create multiple notes |
| PATCH | Not guaranteed | Setting a value can be idempotent; incrementing it is not |

The first DELETE might return `204` and a later one `404`; the intended effect
is still the same. GET, HEAD, and OPTIONS are also safe: their requested behavior
does not change application data. PUT and DELETE deliberately change data while
remaining idempotent. POST can support safe retries through an explicit
idempotency-key contract; the method alone does not provide that guarantee.

### Why an AI message uses POST rather than GET or PUT

The project's `POST /api/ai/query-graph` submits a message for processing. The
backend can call models and tools and persist conversation events. Repeating a
submission can perform the work again and add another conversation turn.

- GET fits retrieving saved conversation history, rather than submitting a
  message that generates and saves a new answer.
- PUT fits replacing a known resource with a client-specified representation.
  An AI message does not specify the chat's complete final representation.
- POST fits submitting the message and asking the backend to process it.

POST does not inherently start a new chat. Multiple message submissions can
continue the same conversation using its session ID. A persistent chat session
is also separate from the short-lived database session or connection used to
execute repository commands. "Read-only graph chat" limits the AI's graph
permissions; it does not mean chat processing cannot save conversation history.

## Path 1: direct graph API

Prefix:

```text
/api/graph
```

This path is used when the frontend already knows which graph operation it
wants. It does not need an AI model to choose the action.

### Graph read scenarios

```http
GET /api/graph/full
GET /api/graph/systems
GET /api/graph/system-records
GET /api/graph/downstream/PAYMENT-API
GET /api/graph/affected/PAYMENT-API
GET /api/graph/root-causes/CHECKOUT-SVC
GET /api/graph/edges/protocol/HTTP
GET /api/graph/systems/type/Internal
```

Example scenario: an operator selects `PAYMENT-API` and asks the UI to show
its possible blast radius.

```text
React graph action
-> GET /api/graph/affected/PAYMENT-API
-> FastAPI graph route
-> DependencyGraphService
-> Neo4jGraphRepository
-> parameterized Cypher over the Neo4j driver
-> affected system IDs
-> JSON response
-> Cytoscape highlights the returned nodes
```

These are reads because they inspect graph state without changing nodes or
relationships.

The graph read above uses the route/service/repository code shown in the
detailed affected-systems walkthrough below. Its final database call is
`session.run(GET_AFFECTED_QUERY, {"id": system_id})`, followed by record mapping
and a JSON response. No model call is required for that deterministic read.

### API design example: trace one real graph endpoint

#### Interviewer: “Give me an API example from your project and explain every layer.”

Use `GET /api/graph/affected/{system_id}` because it is small enough to explain clearly while showing the complete architecture.

**Contract**

```http
GET /api/graph/affected/PAYMENT-API

200 OK
Content-Type: application/json

{
  "affected": ["CHECKOUT-SVC", "ORDER-SVC"]
}
```

The endpoint is a read, so `GET` is appropriate. The system identifier is part of the resource path. The response uses a stable envelope—`affected`—so another field such as traversal metadata can be added later without changing a top-level array into an object.

**1. Frontend API client** — `frontend/src/api/graphApi.ts`

```ts
getAffectedSystems(systemId: string): Promise<{ affected?: string[] }> {
  return this.requestJson<{ affected?: string[] }>(
    `${this.graphBaseUrl}/affected/${encodeURIComponent(systemId)}`
  );
}
```

**How this becomes `GET /api/graph/affected/{system_id}`**

Think of the method as a small URL builder and HTTP wrapper:

```text
getAffectedSystems("PAYMENT-API")
-> graphBaseUrl = http://localhost:8000/api/graph
-> append /affected/PAYMENT-API
-> fetchJson calls the browser's fetch function
-> no method is supplied, so fetch uses GET
-> GET http://localhost:8000/api/graph/affected/PAYMENT-API
```

On the backend, FastAPI combines the graph router prefix with the endpoint
path:

```text
router prefix:  /api/graph
route path:     /affected/{system_id}
final pattern:  /api/graph/affected/{system_id}
```

`{system_id}` is a placeholder, not literal URL text. When the browser requests
`/api/graph/affected/PAYMENT-API`, FastAPI matches the pattern and passes
`"PAYMENT-API"` to the Python function as `system_id`. The frontend calls the
value `systemId` because TypeScript normally uses camel case; the backend calls
it `system_id` because Python normally uses snake case.

The return type `Promise<{ affected?: string[] }>` means the request completes
asynchronously and returns JSON such as:

```json
{
  "affected": ["CHECKOUT-SVC", "ORDER-SVC"]
}
```

`encodeURIComponent(systemId)` safely encodes spaces and other reserved URL
characters before the identifier is inserted into the path. `requestJson` is
the shared wrapper around `fetch`; it parses successful JSON responses and
throws an error for unsuccessful HTTP responses.

Important design details:

- `encodeURIComponent` prevents path corruption when an ID contains reserved characters.
- A typed return value catches frontend contract mistakes during development.
- All graph HTTP calls live in the API client instead of being scattered through React components.

**2. FastAPI route** — `backend/app/api/graph_routes.py`

```python
@router.get("/affected/{system_id}")
def list_affected_systems(
    system_id: str,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, list[str]]:
    return {"affected": service.list_affected_systems(system_id)}
```

The route has one job: translate HTTP input into a service call and wrap the domain result in the response contract. `Depends(...)` makes the service boundary replaceable in route tests. The route does not contain Cypher.

**3. Service** — `backend/app/services/graph/dependency_graph_service.py`

```python
def list_affected_systems(self, system_id: str) -> list[str]:
    return self._repository.list_affected_systems(system_id)
```

This particular method is intentionally thin because no extra business rule is needed. The service layer still matters: related operations validate payloads, bound generic query depth and result limits, and allow only known fields and operators. Keeping this boundary now prevents routes from becoming coupled directly to Neo4j as rules grow.

**4. Repository** — `backend/app/repositories/neo4j_graph_repository.py`

```python
def list_affected_systems(self, system_id: str) -> list[str]:
    return self._run_scalar_list(
        GET_AFFECTED_QUERY,
        "systemId",
        {"id": system_id},
    )
```

The repository owns the storage API and maps Neo4j records into plain Python values. Passing `{"id": system_id}` separately from the Cypher text is important: user input is data, not query syntax.

**5. Backend-owned Cypher** — `backend/app/repositories/graph_queries.py`

```cypher
MATCH (failed:System)-[r:AFFECTS*1..]->(affected:System)
WHERE toLower(failed.systemId) = toLower($id)
  AND (size(r) = 1 OR all(rel IN r
       WHERE coalesce(rel.propagate, true) = true))
RETURN DISTINCT affected.systemId AS systemId
ORDER BY systemId
```

Read it intuitively:

1. Start at the failed `System`.
2. Follow one or more outgoing `AFFECTS` relationships.
3. Match the root ID case-insensitively using the parameter `$id`.
4. A direct neighbor is affected by definition. For a multi-hop path, every relationship must allow propagation.
5. Return each stable system ID once and sort the result for deterministic UI behavior and tests.

**6. Response back to the UI**

Neo4j records become `list[str]`, the service returns that domain value, FastAPI serializes the envelope, and the React hook/component uses the IDs to highlight graph nodes. The API therefore returns both information and an actionable UI identity.

### Graph create scenario

The create/upsert endpoint is:

```http
POST /api/graph/systems
Content-Type: application/json
```

Example body:

```json
{
  "systemId": "PAYMENT-API",
  "name": "Payment API",
  "systemType": "Internal",
  "edges": [
    {
      "targetSystemId": "CHECKOUT-SVC",
      "protocol": "HTTP",
      "propagate": true
    }
  ]
}
```

The route validates the Pydantic request shape. The graph service trims and
validates the system and edge fields. The repository then uses backend-owned
Neo4j `MERGE` queries to create the system and dependency if they do not exist.

**Actual create/update code trace.** The following excerpts come from
`frontend/src/api/graphApi.ts`, `backend/app/api/graph_routes.py`, and
`backend/app/repositories/neo4j_graph_repository.py`. Excerpts throughout this
section omit surrounding validation, error handling, and mapping where noted;
they illustrate the existing source rather than new endpoints to implement.

```ts
// GraphApiClient.postJson: pass the system payload as JSON.
return this.requestJson<T>(url, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(payload)
});
```

```python
# create_system route: request is a CreateSystemRequest.
return service.create_system_with_dependencies(request.model_dump())

# DependencyGraphService.create_system_with_dependencies:
# after trimming and validating the payload
return self._repository.create_system_with_dependencies(normalized)
```

Inside `Neo4jGraphRepository.create_system_with_dependencies`, the actual
driver calls are:

```python
with self._session_factory() as session:
    session.run(MERGE_SYSTEM_QUERY, {
        "systemId": system_id,
        "name": str(payload.get("name") or system_id).strip(),
        "normalizedName": _normalize_name(payload.get("name") or system_id),
        "systemType": system_type,
    })
    for edge in edges:
        session.run(MERGE_EDGE_QUERY, {
            "systemId": system_id,
            "targetSystemId": edge["targetSystemId"],
            "protocol": edge.get("protocol", ""),
            "propagate": edge["propagate"],
        })
    result = session.run(GET_SYSTEM_BY_ID_QUERY, {"systemId": system_id})
```

`graph_queries.py` owns the Cypher. Its node write begins with:

```cypher
MERGE (source:System {systemId: $systemId})
SET source.name = $name,
    source.normalizedName = $normalizedName,
    source.systemType = $systemType
```

`MERGE` finds an existing node or creates it; `SET` assigns its properties.
The edge query similarly merges the target and `AFFECTS` relationship. The
driver sends these statements and parameter dictionaries over Bolt. The
repository then maps the fetched node and returns `system` and `edgeCount`;
FastAPI sends that result as JSON with the route's configured `201` status.
These are successive `session.run` calls, so this excerpt must not be
described as one explicitly managed atomic transaction across all writes.

### Graph update scenario

The illustrated graph-write contract uses `POST /systems` for an upsert rather
than a separate `PUT` or `PATCH` operation. The repository uses `MERGE` and sets
the submitted properties.

For example, sending the same `systemId` with a new name can update the existing
node instead of creating a second node:

```json
{
  "systemId": "PAYMENT-API",
  "name": "Payment Processing API",
  "systemType": "Internal",
  "edges": []
}
```

Interview explanation:

> The graph write contract combines create and update as a validated upsert.
> Neo4j `MERGE` matches that operation naturally. Explicit identity, validated
> fields, audit records, and idempotency policy keep the behavior predictable.
> A separate partial-update contract is a contract-design choice, not a
> requirement for supporting update behavior.

### Graph delete scenario

Unrestricted public graph deletion is not exposed. This is deliberate: deleting a
system or dependency can invalidate impact analysis, stored evidence links,
and historical explanations. The controlled removal lifecycle requires authorization,
dependency checks, audit records, confirmation, and soft-delete or
deactivation semantics before physical deletion.

## Path 2: Graph Chat, session, and memory API

Prefix:

```text
/api/ai
```

The main Graph Chat endpoint is:

```http
POST /api/ai/query-graph
```

Example body:

```json
{
  "userId": "browser-user-123",
  "sessionId": "",
  "question": "What could be affected if Payment API fails?",
  "history": []
}
```

### Graph Chat create scenario

`POST /query-graph` is not a graph create operation. It creates or resumes
conversation activity in Postgres and appends user, tool, and assistant events
around a read-only investigation.

```text
question
-> validate request and acquire session concurrency guard
-> create or resume Postgres session
-> append/load session events and state
-> run bounded LangGraph workflow
-> agent selects approved read-only tools
-> tools retrieve graph, evidence, or reviewed memory
-> reasoning model writes answer
-> verifier checks claims
-> persist final session events/state
-> return answer, graph actions, tool trace, and references
```

Graph Chat may read Neo4j, but it does not create, update, or delete Neo4j data.
The model selects typed tools; backend services construct and execute the real
queries.

**Actual chat request and model/database trace.** In
`frontend/src/api/aiApi.ts`, `queryGraph` sends:

```ts
return fetchJson<GraphChatResult>(`${AI_API_BASE}/query-graph`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(payload)
});
```

The route's concurrency wrapper calls
`GraphChatService.answer_graph_query(...)`. In
`backend/app/services/graph_chat/chat_service/service.py`, a normal graph
investigation follows these source calls (with conditional routing omitted):

```python
memory_context = self.memory_coordinator.prepare(
    user_id, session_id, normalized_question
)
agent_result = self._run_graph_tool_agent(
    normalized_question,
    normalized_history,
    memory_context,
    route_decision.get("incidentFrame"),
)
response = self._verify_graph_agent_result(normalized_question, agent_result)
return self.memory_coordinator.finalize(
    memory_context, normalized_question, response
)
```

`_run_graph_tool_agent` calls `self.agent_runner.run(...)`.
`LangGraphInvestigationAgentRunner.run` invokes the compiled workflow using
`self.graph.invoke(...)`. This is an in-process workflow call. The external
model call occurs inside its nodes, in
`backend/app/services/ai_agent/langgraph_workflow/nodes.py`:

```python
# _ai_agent_node: request the next structured action.
text = self.ai_agent_client.generate_text(
    self._build_step_prompt(state),
    f"AI agent orchestration step {step}",
)

# _tools_node: execute the registered, validated tool locally.
result = tool.invoke(args)

# _reasoning_node: turn the collected evidence into an answer.
text = self.reasoning_client.generate_text(
    self._build_reasoning_prompt(state),
    f"graph answer reasoning pass {review_count}",
)
```

For an affected-systems question, a possible structured action is:

```json
{
  "type": "tool_call",
  "tool": "listAffectedSystems",
  "args": {"systemId": "PAYMENT-API"}
}
```

The tool wrapper in `services/ai_agent/tools/dependency_graph.py` calls:

```python
def list_affected_systems(systemId: str) -> list[str]:
    context = get_context()
    return context.graph_service.list_affected_systems(systemId.strip())
```

This reaches the same Neo4j repository as the direct graph API. The tool does
not send an HTTP request back to `/api/graph/affected/...`; it calls the shared
service in Python. Evidence tools can similarly reach Postgres retrieval.

For example, `searchUploadedEvidence` is registered by
`EvidenceSearchToolProvider` in `services/ai_agent/tools/evidence_search.py`.
Its Python function calls:

```python
results = EvidenceService().search(
    query=query,
    scope_id=str(run_context.session_state.get("scopeId") or "default-team"),
    system_ids=systemIds or [],
    source_id=sourceId,
    filters=filters or {},
    limit=limit,
)
```

This shares the same retrieval contract as `/api/evidence/search`: embed the
question, search the authorized evidence projection, rank passages, and attach
citations. The repository excerpts show the Postgres fallback; the OpenSearch
adapter returns the same cited-result shape. The agent sees
the structured tool result and can request another tool or prepare an answer.

The following model excerpt illustrates the local SDK boundary in
`services/ai_model/ai_clients.py`; it is not the company text-client implementation.
Company `AIAgentClient`, `AITextClient` and `AIEmbeddingClient` use the approved
OpenAI-compatible gateway with `client.chat.completions.create(...)` for text
and `client.embeddings.create(...)` for vectors. Preserve live role assignments.

The local model boundary is:

```python
# AIAgentClient.generate_text: OpenAI-compatible routing API.
response = client.chat.completions.create(
    model=self.model,
    messages=[{"role": "user", "content": prompt}],
    response_format={"type": "json_object"},
)

# AITextClient.generate_text: configured text-model SDK request.
response = client.models.generate_content(**request)
```

Before writing, the agent node validates optional coverage and can schedule up
to two additional read-only lookups under the existing tool budget. Preparation
adds follow-up retrieval hints without changing the original question. See
[the current query/coverage flow](agent-design.md#how-follow-up-retrieval-and-evidence-coverage-work-today).

The verifier node calls `self.verifier.verify(...)` with the original question, answer,
tool trace, graph data, memory references, successful evidence, and coverage assessment. `GraphChatAnswerVerifier` in
`services/graph/graph_chat_support.py` calls its configured
`model_client.generate_text(...)` to judge those claims. Routing, writing, and
verification are separate model roles; the workflow can request more evidence
or use a deterministic fallback when needed.

Meanwhile, `MemoryCoordinator.prepare` reaches
`PostgresSessionService.get_or_create_session` and
`PostgresSessionRepository.get_session/create_session`. The repository executes
parameterized SQL such as:

```python
row = connection.execute(
    """SELECT id, user_id, title, status, created_at, updated_at, ended_at
       FROM agent_sessions WHERE id = %s AND user_id = %s""",
    (session_id, user_id),
).fetchone()
```

Finalization calls the session service's `append_event` and state-update path;
the repository inserts `session_events` and upserts `session_state`. These
Postgres writes store conversation context, while graph tools remain read-only.

### Graph Chat read scenarios

```http
GET /api/ai/chat-sessions?userId=browser-user-123
GET /api/ai/chat-sessions/{session_id}/history?userId=browser-user-123
GET /api/ai/memory-jobs/{job_id}?userId=browser-user-123
GET /api/ai/memories/pending-review?userId=browser-user-123
GET /api/ai/memories/{memory_id}?userId=browser-user-123
```

Example scenario: the user reopens an earlier investigation. The frontend
lists sessions, requests the selected session's history, and reconstructs the
visible conversation from persisted Postgres events.

For the session-list read, the route calls
`PostgresSessionService.list_sessions(userId, limit=limit)`, which calls
`PostgresSessionRepository.list_sessions(...)`. Its SQL filters
`agent_sessions` by `user_id` and `status = 'active'`, orders by activity time,
and limits the rows. History uses `load_frontend_history_for_user(...)` and
stored message events; job reads use `IngestionPipelineService.get_job_for_user(...)`.
These status/history reads return stored data without generating a new model
answer.

### Memory update/state-transition scenarios

```http
POST /api/ai/memories/{memory_id}/approve
POST /api/ai/memories/{memory_id}/reject
```

Example approval body:

```json
{
  "userId": "reviewer-123"
}
```

These are command endpoints. `approve` changes a reviewed memory into a state
where it may be recalled later; `reject` prevents the draft from becoming
trusted long-term context. The action remains auditable and attributed to the
reviewing user.

**Actual memory review call.** The frontend functions
`approvePendingMemory` and `rejectPendingMemory` in `aiApi.ts` post `{ userId }`
to the matching route. The route delegates to
`LongTermMemoryService.approve_pending_memory(...)` or
`reject_pending_memory(...)`. Approval validates the record with the write
guard, then calls:

```python
updated = self.repository.update_review_status(
    UUID(str(memory_id)), normalized_scope_id, "active"
)
```

Rejection uses the same repository method with `"rejected"`. In
`repositories/long_term_memory_repository.py`, it executes:

```python
row = connection.execute(
    """UPDATE long_term_memories
       SET status = %s, updated_at = now()
       WHERE id = %s AND scope_id = %s AND status = 'pending_review'
       RETURNING *""",
    (status, memory_id, scope_id),
).fetchone()
```

The final `pending_review` condition prevents a concurrent review from blindly
overwriting a record that has already changed. The updated row is mapped and
returned to the UI. This human review action does not need a new model call.

### Graph Chat delete scenario

There is no public `DELETE /chat-sessions/{id}` or `DELETE /memories/{id}`
endpoint. The backend can expire inactive sessions through internal lifecycle
logic, but that is not the same as exposing an unrestricted delete API. Durable
memory uses review and lifecycle states because removing historical knowledge
without audit would weaken governance.

## Path 3: dependency CSV import API

Prefix:

```text
/api/import
```

The import endpoint is:

```http
POST /api/import/csv
```

The same request contract supports two explicit modes:

```json
{
  "csvText": "source_system_id,source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate\nPAYMENT-API,Payment API,Internal,Checkout Service,Internal,HTTP,true",
  "filename": "dependencies.csv",
  "apply": false
}
```

### Import read-like preview scenario

With `apply=false`, the request is a command-style preview:

```text
CSV text
-> parse rows
-> normalize fields
-> validate systems, edges, and required values
-> return mapped rows and row-level issues
-> do not write dependency rows to Neo4j
```

Although it uses `POST`, the preview is read-like because it does not mutate
the dependency graph. `POST` is appropriate because the CSV content can be
large and structured; it belongs in a request body rather than a query string.

**Actual preview code path.** The frontend calls
`importDependenciesCsv(...)` from `graphApi.ts`. Its client method posts to
`${this.apiRoot}/import/csv` using `postJson`. The handler in
`backend/app/api/import_routes.py` reads the request and calls:

```python
payload = await _read_import_payload(request)
result = service.import_dependencies(payload.model_dump())
return {**result, "mode": "apply" if payload.apply else "preview"}
```

In `services/csv_import/csv_import_service.py`,
`CsvImportService.import_dependencies` parses the file, loads the system
catalog, resolves identities, and validates rows:

```python
parsed = self.parser.parse(str(payload.get("csvText") or ""))
catalog = self._load_catalog()
# Row mapping, source/target resolution, and duplicate checks occur here.
has_errors = any(row["issues"] for row in rows)
if bool(payload.get("apply")) and not has_errors:
    self._persist(rows)
```

`_load_catalog()` normally calls `self.graph_service.list_system_records()`.
That reaches `Neo4jGraphRepository.list_system_records()` and its fixed
`GET_SYSTEM_RECORDS_QUERY`. Preview therefore reads Neo4j to match existing
systems, but it skips `_persist` and makes no dependency writes. No embedding
or text-generation model is called in this importer.

### Import create/update apply scenario

After the user reviews or edits the preview, the frontend submits the data
again with:

```json
{
  "csvText": "source_system_id,source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate\nPAYMENT-API,Payment API,Internal,Checkout Service,Internal,HTTP,true",
  "filename": "dependencies.csv",
  "apply": true
}
```

The apply flow is:

```text
validated rows
-> upsert source and target System nodes
-> merge AFFECTS relationships
-> create missing graph records
-> update matching graph records where appropriate
-> return imported, skipped, and validation counts
-> frontend refreshes the graph
```

This is both create and update behavior at the persistence layer, even though
the HTTP interface represents it as one controlled import command.

**Actual apply code path.** Once validation succeeds and `apply=true`,
`CsvImportService._persist` writes nodes before relationships:

```python
for node in nodes.values():
    self.graph_service.upsert_system_node(node)
for row in rows:
    mapped = row["mapped"]
    if mapped.get("targetSystemId"):
        row["persisted"] = self.graph_service.upsert_dependency_row({
            "sourceSystemId": mapped["sourceSystemId"],
            "targetSystemId": mapped["targetSystemId"],
            "protocol": mapped["protocol"],
            "propagate": mapped["propagate"],
        })
```

The service delegates both methods to `Neo4jGraphRepository`, which executes
`UPSERT_SYSTEM_NODE_QUERY` and `UPSERT_DEPENDENCY_ROW_QUERY` through its session
helpers. The relationship query in `repositories/graph_queries.py` includes:

```cypher
MATCH (source:System {systemId: $sourceSystemId})
MATCH (target:System {systemId: $targetSystemId})
MERGE (source)-[r:AFFECTS]->(target)
SET r.propagate = $propagate,
    r.protocol = $protocol
```

Neo4j returns mapped rows; the import service computes `importedCount`,
`skippedCount`, and row results. The frontend's `useCsvImport` hook refreshes
the graph when `apply` succeeded and `importedCount > 0`.

The CSV examples use the importer headers, including names and types.
A representative apply body is shown above.

Target identity is resolved by the importer from the catalog and preview
decisions; it should not be assumed from an arbitrary example name.

### Import delete scenario

CSV import does not interpret a missing CSV row as a deletion. That protects
the graph from accidental destructive synchronization. There is no public CSV
delete mode; removing graph data would require a separately designed,
previewable, explicitly confirmed operation.

## Path 4: evidence upload, ingestion, and retrieval API

Prefix:

```text
/api/evidence
```

This path processes documents and operational evidence for RAG. It is separate
from CSV dependency import because evidence should not automatically rewrite
the authoritative Neo4j topology.

### Evidence create scenario: upload preview

```http
POST /api/evidence/uploads/preview
Content-Type: multipart/form-data
```

The multipart request contains fields such as:

```text
userId
scopeId
category
file
```

The backend validates the upload, stores source information, and returns a
preview with a stable source ID. The user can inspect the document and proposed
system associations before confirming ingestion.

**Actual upload preview calls.** In `frontend/src/api/evidenceApi.ts`:

```ts
const form = new FormData();
form.set("userId", userId);
form.set("file", file);
return fetchJson<any>(`${EVIDENCE_BASE}/uploads/preview`, {
  method: "POST", body: form
});
```

The browser supplies the multipart boundary. The helper in this excerpt sends the
file and user ID; omitted scope/category fields use the route defaults.
`preview_upload` in `backend/app/api/evidence_routes.py` reads the file and
delegates to `EvidenceService.preview_upload(...)` with `await file.read()`.

In `services/evidence/service.py`, the source calls include:

```python
existing = self.repository.reusable_source(scope_id, checksum)
# An existing matching source can be returned instead of duplicated.
sections = self._section_proposals(category_slug, filename, content)
category_slug, classification = self._resolve_category(
    category_slug, filename, content, sections
)
storage_path = self._store_upload(source_id, suffix, content)
candidates = self._system_candidates(extracted["text"])
source = self.repository.create_source({...})  # full source fields omitted
```

That excerpt is the synchronous native-conversion branch. With the Docling engine, supported new documents instead call `DocumentPreparationService.enqueue(...)`, return `preparing` with source/job IDs, and let the evidence worker convert and normalize before the review preview becomes available. Checksum reuse occurs before either branch. The saved artifact is reused after explicit confirmation.

This preview crosses several boundaries:

- `_resolve_category` can call `self.text_client.generate_text(...)` for
  upload classification; section classification can also use that client.
- `_store_upload` writes the original bytes to the configured upload folder.
- `_system_candidates` calls `graph_repository.list_system_records()` to
  match explicit IDs or names against Neo4j.
- `create_source` calls `EvidenceRepository._row(...)` with parameterized
  `INSERT INTO evidence_sources (...) VALUES (...) RETURNING *` SQL.

The repository's actual Postgres execution helper is:

```python
def _row(self, sql: str, params: Any = ()) -> dict[str, Any] | None:
    with self.connection_factory() as connection:
        row = connection.execute(sql, params).fetchone()
    return dict(row) if row else None
```

The file lives in shared storage; its path, checksum, scope, metadata, and
source identity live in Postgres. The response returns `sourceId`, preview,
candidate systems, and draft status to the frontend.

### Evidence update/state-transition scenario: confirm ingestion

```http
POST /api/evidence/sources/{source_id}/confirm
Content-Type: application/json
```

Example body:

```json
{
  "scopeId": "default-team",
  "systemIds": ["PAYMENT-API"],
  "sections": []
}
```

Confirmation advances the source from preview into the ingestion workflow:

```text
confirmed source
-> persist selected system/section associations
-> queue ingestion job
-> evidence worker reuses the saved normalized conversion (or explicit native path)
-> create citeable child chunks and bounded parent passages
-> generate embeddings
-> write chunks and indexes to Postgres
-> publish source/job completion in Postgres
-> project active children into OpenSearch; failed projections require repair
```

This is an update to the source lifecycle and a create operation for the job,
chunks, embeddings, and search records behind it.

**Actual confirmation and background processing calls.** The frontend's
`confirmEvidenceSource` sends a JSON `POST` containing `systemIds` and
`sections`. The route calls `service.confirm(...)`. For a normal single
source, `EvidenceService.confirm` executes:

```python
self.repository.replace_systems(UUID(source_id), associations)
job = self.repository.create_job(uuid4(), UUID(source_id))
self.repository.set_source_status(UUID(source_id), "queued")
return {"sourceId": source_id, "jobId": str(job["id"]), "status": "queued"}
```

Here `associations` abbreviates the source's normalized system-association
records. Mixed documents use `_confirm_mixed_source(...)` to create and queue
selected child sources. `EvidenceRepository.create_job` executes:

```python
return self._row(
    "INSERT INTO evidence_ingestion_jobs (id, source_id) VALUES (%s, %s) RETURNING *",
    (job_id, source_id),
)
```

The response returns before full embedding/indexing. In a separate process,
`app.evidence_worker` calls the evidence service
`process_next_jobs(...)`. The company memory-worker runs with `--memory-only`;
older combined-worker examples are not the current service assignment. That service claims queued jobs
and calls `_process_job(job)`:

```python
if (source.get("metadata") or {}).get("conversionReady"):
    extracted = ConversionArtifacts().extract(source)
else:
    content = Path(source["storage_path"]).read_bytes()
    extracted = self._extract(category, suffix, content, filename, selected_sections)
# The following lines execute once per extracted chunk:
embedding = self.embedding_client.embed_text(metadata.get("embeddingText", text), "evidence chunk embedding")
# Chunk records also retain citations, metadata, and embedding model identity.
parents = EvidenceChunkHierarchy().build(UUID(str(source["id"])), chunks)
self.repository.insert_chunk_parents(parents)
self.repository.insert_chunks(chunks)
self.repository.finish_indexing(source["id"], job["id"], len(extracted["rows"]), len(chunks))
try_index_completed_source(self.repository, self.settings, source["id"])
```

`category`, `suffix`, `filename`, and `selected_sections` above abbreviate
values taken from the source record in the real method. The native-parser branch in this excerpt uses
`EvidenceDocumentProcessor` for supported PDFs/DOCX files. The complete pipeline
also uses backend-owned Docling conversion for OCR, layout, and structured
Silver extraction, then builds parent-child Gold chunks and search projections. The external
embedding call shown next is the local SDK example; the company equivalent is
`client.embeddings.create(model=self.model, input=normalized)`, validated against
`AI_EMBEDDING_DIMENSIONS` (the documented target is 2560).

The local `AIEmbeddingClient.embed_text` excerpt is:

```python
response = client.models.embed_content(**kwargs)
embedding = self._extract_embedding(response)
self._validate_embedding_dimensions(embedding)
return embedding
```

`kwargs` supplies the configured model, input contents, and optional embedding
configuration. Postgres persistence uses `insert_chunks` and `_insert_many`:

```sql
INSERT INTO evidence_chunks
  (id, source_id, chunk_index, chunk_text, citation_label, token_count,
   metadata, embedding_provider, embedding_model, embedding)
VALUES
  (%(id)s, %(source_id)s, %(chunk_index)s, %(chunk_text)s, %(citation_label)s,
   %(token_count)s, %(metadata)s, %(embedding_provider)s, %(embedding_model)s,
   %(embedding)s::halfvec)
```

`_insert_many` executes `connection.execute(sql, values)` for each row. The
schema's generated full-text representation and indexes make committed chunks
searchable. The worker records completed counts or a failed job; the browser
polls job state to learn which outcome occurred.

### Evidence read scenarios

```http
GET  /api/evidence/categories
GET  /api/evidence/jobs/{job_id}?scopeId=default-team
POST /api/evidence/search
```

Evidence search uses `POST` even though it does not mutate data because its
request contains a structured query:

```json
{
  "query": "payment timeout recovery procedure",
  "scopeId": "default-team",
  "systemIds": ["PAYMENT-API"],
  "filters": {
    "documentType": "incident_report"
  },
  "limit": 5
}
```

The backend embeds the question, applies scope and metadata filters, retrieves
exact-term, lexical, and vector candidates through the evidence-search adapter,
and returns bounded results with citations. The dedicated exact-term channel is a design extension; the current OpenSearch implementation uses
reciprocal rank fusion followed by Postgres authorization/lifecycle validation;
the Postgres path defaults to normalized weighted scores and optionally uses RRF.
Exact-term boosts and a bounded HTTP reranker adapter are implemented and default
off; selecting an actual reranker endpoint and demonstrating a gain remain separate work.

**Actual status and search calls.** The frontend's `getEvidenceJob` calls
`GET /api/evidence/jobs/{job_id}`. Although the excerpt's TypeScript parameter is
named `sourceId`, the caller must supply the returned **job ID** for this route.
The route calls `EvidenceService.job_status(job_id, scopeId)`, which reads
`EvidenceRepository.job(...)`. Its SQL joins `evidence_ingestion_jobs` to
`evidence_sources` and checks the requested scope. It returns persisted job
state without calling an AI model.

For `POST /api/evidence/search`, the route delegates to
`EvidenceService.search(...)`, which constructs `EvidenceRetrievalService`
and calls its `search(...)` method:

```python
candidates = self.repository.search_hybrid_chunks(
    scope_id=scope_id,
    query=normalized_query,
    embedding=embedding,
    system_ids=list(intent.system_ids),
    source_id=source_id,
    filters=normalized_filters,
    candidate_limit=self._candidate_limit(bounded_limit),
)
use_rrf = getattr(settings, "evidence_ranking_method", "legacy") == "rrf"
if use_rrf:
    candidates = self._fuse_candidates(candidates)
ranked = self._rank(candidates, normalized_query, fusion=use_rrf, minimum_relevance=True)
return self._finish_ranking(ranked, intent, bounded_limit)
```

`intent.system_ids` comes from the validated deterministic retrieval intent.
This excerpt is the Postgres branch after query embedding and OpenSearch selection;
`_finish_ranking` applies exact boosting and optional reranking after content checks. `EvidenceRepository.search_hybrid_chunks` executes SQL through `_rows`:
vector candidates use `embedding <=> %(embedding)s::halfvec`, lexical
candidates use `websearch_to_tsquery` and `ts_rank_cd`, and their IDs are
combined. The Postgres fallback retriever maps ranked rows into cited results returned as
`{"results": ...}`. OpenSearch retrieval uses the same frontend contract while
combining BM25 and filtered vector candidates with RRF, Postgres rechecks and
content filtering. Parent/neighbor expansion is a separate `getEvidenceContext`
operation. The HTTP adapter does not install a cross-encoder model. Search calls
the embedding model and may call the optional reranker; it does not need an answer-writing
text-generation model to return ranked passages.

### Evidence promotion scenario

The evidence workflow can generate a proposed memory draft:

```http
POST /api/evidence/sources/{source_id}/memory-draft
```

After review, selected evidence can be promoted through:

```http
POST /api/evidence/sources/{source_id}/promote
```

Promotion does not make model output authoritative by itself. It creates a
governed memory proposal with evidence references, and the long-term-memory
review flow determines whether it becomes active reusable context.

**Actual draft and promotion calls.** In `evidenceApi.ts`,
`generateEvidenceMemoryDraft(sourceId)` posts to `/memory-draft`; the route
calls `EvidenceService.draft_memory(...)`. It reads the source/file, groups
extracted chunks into batches, and calls `_generate_draft_stage(...)` first
for batch notes and then for a synthesized draft. That helper executes:

```python
response = self.text_client.generate_text(attempt_prompt, purpose)
```

The parsed draft is returned for editing. `draft_memory` describes this result
as an unpersisted draft; receiving it does not insert an approved memory.

`promoteEvidenceSource(sourceId, payload)` then posts the reviewed proposal
and selected references to `/promote`. After validation, `EvidenceService.promote`
calls:

```python
memory_job = self.memory_pipeline.enqueue_proposal(
    user_id, proposal, scope_id=scope_id
)
promotion = self.repository.create_promotion({...})  # audit fields omitted
return {
    "promotionId": str(promotion["id"]),
    "memoryJobId": memory_job["jobId"],
    "status": "queued",
}
```

`IngestionPipelineService.enqueue_proposal` calls its repository's
`enqueue_job(...)` to persist a memory job in Postgres; `create_promotion`
persists evidence-promotion lineage. The worker later calls
`IngestionPipelineService.process_next_batch(...)` to process the proposal,
generate/store embeddings and chunks, evaluate it, and record the resulting
memory status. Human review uses the `/api/ai/memories/...` routes described
above. The promotion request therefore returns job IDs, while the worker and
subsequent review determine the durable memory outcome.

### Evidence delete scenario

Evidence removal is a governed lifecycle operation rather than an unrestricted
public delete. It requires ownership checks, lifecycle status such as archived
or withdrawn, citation-impact analysis, audit history, and file-retention rules.
Derived chunks, embeddings, and search projections are removed or rebuilt
through controlled cleanup jobs without silently invalidating citations.

## One scenario that uses all four paths

Consider an operator preparing and investigating `PAYMENT-API`:

```text
1. CSV import path
   POST /api/import/csv with apply=false
   -> preview dependency rows

2. CSV import path
   POST /api/import/csv with apply=true
   -> create/update PAYMENT-API relationships in Neo4j

3. Evidence path
   POST /api/evidence/uploads/preview
   POST /api/evidence/sources/{source_id}/confirm
   -> ingest a Payment API runbook into Postgres RAG evidence

4. Direct graph path
   GET /api/graph/affected/PAYMENT-API
   -> display and highlight current graph impact

5. Graph Chat path
   POST /api/ai/query-graph
   -> agent gathers current graph impact, cited runbook evidence, and any
      reviewed historical memory
   -> reasoning model explains the result
   -> verifier checks the claims
```

The four APIs are separated because they have different authority and safety
rules:

```text
Graph API     -> direct topology operations
Graph Chat    -> read-only evidence-guided investigation
CSV Import    -> previewed and explicitly applied graph changes
Evidence API  -> governed document ingestion and retrieval
```

Interview-ready summary:

> The backend is one FastAPI application divided into four domain routers. The
> graph router exposes deterministic Neo4j operations. The AI router manages
> Graph Chat, sessions, and reviewed memory without allowing the model to write
> the graph. The import router provides a preview-first command for creating or
> updating dependency data. The evidence router manages the document lifecycle
> from upload preview through asynchronous extraction, embedding, hybrid
> retrieval, and memory promotion. CRUD is applied according to domain safety:
> reads are broad, creates and updates are validated, and destructive deletes
> are controlled through governed lifecycle operations.

## Compatibility, versioning, and reliability

For breaking changes, thin versioned route adapters, compatibility windows, per-feature routing, safe rollback, and contract tests, read [Reliability and day-2 operations](reliability-and-day-2-operations.md#3-does-api-versioning-count). The versioned public contract uses `/api/v1/...`; `/api/v2/...` is used for a breaking contract change with an explicit compatibility window. Unversioned paths in the repository excerpts illustrate the shared domain handlers and can be retained as controlled compatibility aliases. Version adapters reuse these services rather than duplicating the application.

## Continue reading

See [backend and frontend](backend-and-frontend.md) for architecture and storage ownership, [agent design](agent-design.md) for orchestration and model-role choices, and [RAG design](rag-design.md) for ingestion and retrieval concepts.
