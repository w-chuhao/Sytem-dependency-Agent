# Frontend agent guide

This folder is the React, TypeScript and Vite UI for exploring dependency
graphs, inspecting impact, chatting with approved backend tools, reviewing
memory, and importing systems, dependencies and evidence.

## Start here

- Follow `src/AGENTS.md` to the screen, hook, graph helper or API client that
  owns the change.
- Read the repository `../README.md` and root `../AGENTS.md`. Use
  `../docs/app/frontend-flow.md` for the current UI flow and
  `../handover/development/frontend.md` for a colleague-facing code tour.
- `src/api/` owns backend requests; `src/graph/` owns graph data and actions;
  `src/hooks/` owns loading and state coordination; `src/components/` owns UI;
  `src/styles/` owns styling. `src/main.tsx` mounts the root `App.tsx` component.
- The company Coder frontend may differ from this local source. Compare the
  live checkout and `../company_code/frontend/` before company deployment.

## Working rules

- Browser code talks to the backend API. Do not put model or database secrets
  in frontend code or call providers directly from the browser.
- Preserve stable node/edge IDs, selection, highlighting, inspection and chat
  graph actions. CSV dependency import must preview row issues before an
  explicit apply action.
- For a UI change, run `npm run typecheck`, focused `npm run test` coverage and
  `npm run build` from this folder; inspect affected graph and import flows.
