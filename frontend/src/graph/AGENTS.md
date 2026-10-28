# Frontend graph map

`elements.ts` maps API graph data, `types.ts` defines graph contracts,
`inspection.ts` and `viewState.ts` manage selection/inspection,
`chatGraphAction.ts` applies chat-driven UI actions, and `layout.ts`,
`stylesheet.ts`, `theme.ts` and `status.ts` control presentation.

Check callers in `../hooks/` and `../components/` before editing. Preserve
stable node/edge IDs and consistent highlighting after reload, chat actions
or CSV apply. Focused tests sit beside graph helpers.
