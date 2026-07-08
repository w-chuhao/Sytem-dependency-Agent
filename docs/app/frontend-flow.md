# Frontend Flow

## Frontend Routing

Entry file:

```text
frontend/src/App.tsx
```

`App()` creates the page-level hooks:

```ts
useGraphWorkspace()
useGraphChat({ onGraphAction: applyChatGraphAction })
useCsvImport({ refreshAll })
```

Routes:

```text
/       -> redirects to /graph
/graph  -> GraphWorkspace
/import -> ImportWorkspace
/memory-review -> MemoryReviewWorkspace
*       -> redirects to /graph
```

`DashboardShell` renders the persistent navigation and dashboard frame.


## Graph Workspace Flow

Main files:

```text
frontend/src/components/GraphWorkspace.tsx
frontend/src/hooks/useGraphWorkspace.ts
frontend/src/hooks/useGraphData.ts
frontend/src/api/graphApi.ts
```

`useGraphWorkspace()` owns graph UI state such as selected system, query mode,
inspection target, graph fit behavior, and AI explanation requests.

`useGraphData()` loads graph data from:

```http
GET /api/graph/full
GET /api/graph/affected/{system_id}
GET /api/graph/root-causes/{system_id}
GET /api/graph/edges/protocol/{protocol}
GET /api/graph/systems/type/{system_type}
```

The graph UI uses stable node and edge IDs so chat responses and normal graph
queries can select, inspect, fit, and highlight the same elements.


## Frontend Chat Result Handling

After `queryGraph()` returns, `useGraphChat()`:

- stores the returned `sessionId`
- updates `chatResult`
- appends user and assistant turns to local compact history
- refreshes the chat-session list
- calls `onGraphAction?.(data)`

`onGraphAction` points to `useGraphWorkspace().applyChatGraphAction()`, which
uses:

```text
frontend/src/graph/chatGraphAction.ts
```

The graph action mapper converts successful tools into UI actions:

```text
listAffectedSystems -> impact-analysis
getDownstreamGraph  -> impact-analysis
listRootCauses      -> root-cause-analysis
getSystemById       -> select-system
getSystemsByType    -> systems-by-type
getEdgesByProtocol  -> edges-by-protocol
```

The graph then reloads or highlights matching nodes/edges through normal graph
state hooks.


## Memory Review Flow

Main files:

```text
frontend/src/components/MemoryReviewWorkspace.tsx
frontend/src/api/aiApi.ts
```

The memory review workspace lists pending long-term memories for the current
anonymous browser user and calls backend approve/reject actions. Approved
memories become eligible for future long-term recall; rejected memories remain
out of trusted recall.
