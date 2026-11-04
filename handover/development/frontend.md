# Find and change frontend code

[Back to handbook](../README.md)

First-time developers should complete the [setup guide](../setup-instructions/README.md). The [local development chapter](../setup-instructions/08-local-development.md) shows database dependencies, browser API settings, and the Vite development server.

## Find the React entry point and application pages

The frontend uses React, TypeScript, Vite, React Router, and Cytoscape. [App.tsx](../../frontend/src/App.tsx) wires page hooks into a persistent dashboard shell. The graph is an interactive application with state shared between ordinary controls and chat-driven actions; it is not just a rendered image.

| Route | Workspace | Purpose |
| --- | --- | --- |
| `/graph` | `GraphWorkspace` | Graph exploration and AI chat |
| `/import` | `ImportWorkspace` | CSV import and evidence upload/review flow |
| `/memory-review` | `MemoryReviewWorkspace` | Review proposed durable memories |
| `/` and unknown routes | Redirect | Return to graph workspace |

## Choose the component, hook, API client, or graph module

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

## Keep chat actions and graph selection in sync

Normal graph controls and AI answers must operate on the same stable IDs. [chatGraphAction.ts](../../frontend/src/graph/chatGraphAction.ts) maps successful graph tools into actions such as impact analysis, root-cause analysis, system selection, and type filtering. `useGraphWorkspace` applies those actions and drives graph refresh/highlighting.

After a chat response, `useGraphChat` retains `sessionId`, updates result state, maintains compact history, refreshes available sessions, and forwards graph actions. A prose answer naming a node is insufficient if the structured IDs needed for selection or highlighting are missing.

Keep these states coherent: selected node, inspected object, highlighted nodes/edges, query mode, and fit target. An API change that returns a new result shape can break the graph while leaving text chat apparently functional.

## Understand the graph dock and saved-chat chooser

The workspace uses a graph area with a dock containing Chat and Inspector tabs.
`components/graph/GraphChatDock.tsx` owns the tab controls; `GraphWorkspace.tsx`
composes the graph, chat and inspection content. Deterministic hub-aware layout
and collision handling live in `graph/layout.ts`. A resizable-layout helper
exists in source but the current `GraphWorkspace` does not mount it; do not
promise a draggable divider solely from that helper's presence.

The saved-chat chooser renders saved conversations as HTML buttons in
`components/chat/ChatSessionSelect.tsx`, replacing native option popups. Its controls include
selected/loading states and Arrow/Home/End navigation; use the
[continuity checklist](../quality/testing-and-search-evaluation.md#test-document-review-search-ranking-chat-history-and-graph-traversal)
when changing it. `useGraphChat` retains the active session
and bounded browser history, loads a selected session from the backend, and
clears the active browser conversation on New chat. New chat is not durable
memory deletion.

## How backend answer fields appear in the UI

The staged AI response keeps these meanings:

- `answer`: narrative answer. Simple questions can render directly; detailed browser replies use an Overview presentation.
- `data`: authoritative structured results, shown as systems or affected relationships when available.
- `aiExplanation`: grounded recommendations for detailed investigations.
- `references`, `memoryReferences`, and `toolTrace`: provenance and supported graph actions.
- `verification`: backend metadata, hidden from normal browser presentation by the current policy.

Do not put all content into a single text field or expose internal verifier metadata just to debug a response. Diagnose it using sanitized backend traces and the actual HTTP payload.

## Preserve CSV preview and document confirmation

CSV preview must surface row-level problems and ambiguity before apply. An explicit apply is the write boundary. On success, refresh graph data so imported nodes and relationships are visible.

CSV preview pagination bounds displayed rows and provides page navigation while
preserving backend preview/apply semantics. Keep `ImportPreview`, its pagination
helper, and styles compatible. Document refresh is a CLI maintenance operation.

Evidence import has a separate lifecycle: preview and selection, explicit confirmation, asynchronous job status, optional summary draft, and explicit promotion. A generated summary is not automatically reusable memory. In the company multi-source flow, reviewers may select several detected child sources and exclude unrelated ones; selected source references and system associations must survive promotion.

## Edit the document review and proposal flow

`components/import/DocumentReview.tsx`, `useEvidenceImport.ts` and
`api/evidenceApi.ts` implement document review. Select a document subtype, optionally
generate proposals, edit their text, explicitly accept/reject items and save.
Mixed documents require section-specific review; selected child sources inherit
review data during confirmation. Model failure leaves ordinary indexing usable.

The existing-document review flow accepts a source ID. Saving updates metadata;
company stored-document refresh updates active indexed representations separately. Check
that stale reviews and invalid quotations surface errors, selected systems and
sections survive confirmation, and citations return original evidence text.

## Configure browser API URLs for local or company use

Browser code must call backend APIs. It must never contain model keys, database credentials, or direct AI-gateway/database calls. `VITE_*` values are compiled into the browser bundle and must be treated as public.

The company application uses API-relative build values; older raw notes contain Coder proxy-relative values. Determine the actual browser URL and proxy routing before changing them. A successful local request to port 8000 does not prove a browser behind the Coder proxy can reach the same API. Company source and local source can differ; compare the relevant component, hook, and API client as a set.

## Run the frontend and check UI changes

From `frontend/` in the local development checkout:

```sh
npm ci
npm run dev
```

Use the company-approved Nexus path and existing manifest/lockfile when working in Coder. Do not replace company build configuration with local registry defaults.

Use the [development checks](../quality/testing-and-search-evaluation.md#run-backend-and-frontend-source-checks)
and [functional acceptance matrix](../quality/testing-and-search-evaluation.md#verify-the-deployed-application-before-completing-handover)
for the affected workspace. Static type checking cannot prove UI interactions.
Diagnose blank answers using the [first-use response checks](../setup-instructions/06-testing-and-first-use.md#6-test-ai-answers-memory-review-and-saved-conversations).
