# Frontend development handover

[Back to handbook](../README.md)

First-time developers should complete the [setup guide](../setup-instructions/README.md). The [local development chapter](../setup-instructions/08-local-development.md) shows database dependencies, browser API settings, and the Vite development server.

## Stack and entry points

The frontend uses React, TypeScript, Vite, React Router, and Cytoscape. [App.tsx](../../frontend/src/App.tsx) wires page hooks into a persistent dashboard shell. The graph is an interactive application with state shared between ordinary controls and chat-driven actions; it is not just a rendered image.

| Route | Workspace | Purpose |
| --- | --- | --- |
| `/graph` | `GraphWorkspace` | Graph exploration and AI chat |
| `/import` | `ImportWorkspace` | CSV import and evidence upload/review flow |
| `/memory-review` | `MemoryReviewWorkspace` | Review proposed durable memories |
| `/` and unknown routes | Redirect | Return to graph workspace |

## Where to make changes

| Location | Responsibility |
| --- | --- |
| `frontend/src/components/` | Workspace composition and reusable UI |
| `frontend/src/hooks/useGraphWorkspace.ts` | Selection, inspection, analysis mode, fit, graph actions |
| `frontend/src/hooks/useGraphData.ts` | Graph data loading |
| `frontend/src/hooks/useGraphChat.ts` | Chat requests, sessions, history, result state |
| `frontend/src/hooks/useCsvImport.ts` | CSV preview/apply and refresh |
| `frontend/src/hooks/useEvidenceImport.ts` | Evidence preview, review, confirmation and job interaction |
| `frontend/src/api/` | HTTP clients and response handling |
| `frontend/src/graph/` | Elements, layout, inspection, styles, status and action mapping |

Start with [frontend flow](../../docs/app/frontend-flow.md), then read the actual hook and component together. Some older diagrams omit evidence import; the current `App.tsx` mounts `useEvidenceImport` and passes evidence props to the import workspace.

## Graph and chat interaction

Normal graph controls and AI answers must operate on the same stable IDs. [chatGraphAction.ts](../../frontend/src/graph/chatGraphAction.ts) maps successful graph tools into actions such as impact analysis, root-cause analysis, system selection, and type filtering. `useGraphWorkspace` applies those actions and drives graph refresh/highlighting.

After a chat response, `useGraphChat` retains `sessionId`, updates result state, maintains compact history, refreshes available sessions, and forwards graph actions. A prose answer naming a node is insufficient if the structured IDs needed for selection or highlighting are missing.

Keep these states coherent: selected node, inspected object, highlighted nodes/edges, query mode, and fit target. An API change that returns a new result shape can break the graph while leaving text chat apparently functional.

## Presentation contract

The staged AI response keeps these meanings:

- `answer`: narrative answer. Simple questions can render directly; detailed browser replies use an Overview presentation.
- `data`: authoritative structured results, shown as systems or affected relationships when available.
- `aiExplanation`: grounded recommendations for detailed investigations.
- `references`, `memoryReferences`, and `toolTrace`: provenance and supported graph actions.
- `verification`: backend metadata, hidden from normal browser presentation by the current policy.

Do not put all content into a single text field or expose internal verifier metadata just to debug a response. Diagnose it using sanitized backend traces and the actual HTTP payload.

## Import behavior to preserve

CSV preview must surface row-level problems and ambiguity before apply. An explicit apply is the write boundary. On success, refresh graph data so imported nodes and relationships are visible.

The independent October 20 CSV preview-pagination transfer bounds displayed rows
and changes page navigation without changing backend preview/apply semantics.
Verify the current `ImportPreview`/pagination helper/styles as a set; its transfer
revision is unrelated to evidence R30. R30 refresh is a CLI operation, not an
additional upload button or an implicit browser-side write.

Evidence import has a separate lifecycle: preview and selection, explicit confirmation, asynchronous job status, optional summary draft, and explicit promotion. A generated summary is not automatically reusable memory. In the company multi-source flow, reviewers may select several detected child sources and exclude unrelated ones; selected source references and system associations must survive promotion.

## Configuration and company differences

Browser code must call backend APIs. It must never contain model keys, database credentials, or direct AI-gateway/database calls. `VITE_*` values are compiled into the browser bundle and must be treated as public.

The company candidate uses API-relative build values; older raw notes contain Coder proxy-relative values. Determine the actual browser URL and proxy routing before changing them. A successful local request to port 8000 does not prove a browser behind the Coder proxy can reach the same API. Company source and local source can differ; compare the relevant component, hook, and API client as a set.

## Development and verification

From `frontend/` in the local development checkout:

```sh
npm ci
npm run dev
npm run typecheck
npm run test
npm run build
```

Use the company-approved Nexus path and existing manifest/lockfile when working in Coder. Do not replace company build configuration with local registry defaults.

For graph changes, manually check graph load, impact/upstream views, selection/inspection, fit, chat-driven highlight, loading/error states, and CSV preview/apply. For evidence UI changes, check review selection, job completion/failure, citations, draft editing and promotion. Static type checking cannot prove these interactions.

The reported blank-answer symptom needs one captured browser request: status, response body shape, rendered state, and browser console error, correlated with backend trace and source/image version. Do not attribute it to extraction quality without that evidence.
