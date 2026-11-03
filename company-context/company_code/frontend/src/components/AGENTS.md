# Frontend component map

`GraphWorkspace.tsx` and `GraphPanel.tsx` render the graph screen;
`ImportWorkspace.tsx` hosts imports; `MemoryReviewWorkspace.tsx` handles
review. `graph/` contains graph-specific UI, `chat/` chat UI and `import/`
CSV/evidence import UI. `DashboardShell.tsx` provides the page shell.

For state changes, follow the matching hook in `../hooks/`; for requests, use
`../api/`. Keep component behavior accessible during loading and errors, and
preserve import preview before apply. Component tests live beside the UI.
