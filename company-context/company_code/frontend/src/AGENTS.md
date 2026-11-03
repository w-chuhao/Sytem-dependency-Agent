# Frontend source map

`main.tsx` mounts `App.tsx`, which selects graph, import and memory-review
screens. `api/` holds backend clients; `hooks/` coordinates data and state;
`graph/` transforms graph data and actions; `components/` renders UI;
`styles/` holds CSS. `constants/` and `utils/` hold small shared values/helpers.

Choose the screen or user action first, then follow its component to a hook,
graph helper and API client. `../../docs/app/frontend-flow.md` explains the
larger flow. Parent `../AGENTS.md` holds frontend-wide checks.
