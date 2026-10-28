# Frontend state hook map

`useGraphWorkspace.ts` coordinates the graph page; `useGraphData.ts` loads
graph state; `useGraphChat.ts` handles chat; `useCsvImport.ts` owns dependency
preview/apply; `useEvidenceImport.ts` owns evidence upload/review state.

Start at the screen in `../components/`, then follow its hook to `../api/` and
`../graph/`. Keep loading, error and selected-item behavior visible to users.
