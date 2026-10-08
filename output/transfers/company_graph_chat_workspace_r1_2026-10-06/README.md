# Graph chat workspace — R1

Prepared 2026-10-06. First revision in the graph chat workspace family.
This is a narrow, additive frontend overlay, not a cumulative/full package.
No earlier revisions exist in this family. Live company deployment is unverified.

## What changes

- Graph and chat share the desktop viewport, with a draggable, keyboard-accessible divider.
- Chat input stays visible while the conversation scrolls independently; its textarea grows within a limit.
- Chat/Inspector tabs retain the draft and scroll position, and saved sessions use a compact dropdown.
- Selected systems can be cleared, focused, inspected, or explicitly inserted into a drafted question.
- Answers offer Show on graph and collapsed tool details. Verifier metadata remains hidden.
- Mobile stacks the graph and chat without horizontal page overflow.
- Cytoscape listeners reconnect when returning from Import/Memory, preserving node clicks,
  down-system selection, edge inspection, and graph-driven answer actions.

Backend APIs, model assignments, database queries and read-only tool boundaries are unchanged.
The previous compact evidence-review and lower memory-promotion UI is a separate package:
`company_evidence_compact_review_ui_r3_2026-10-06.zip`. This ZIP does not install that feature,
and does not overwrite its company-specific multi-source import panel, hooks or controls.css.

## Required earlier revisions

The live checkout must already contain these revisions or verified equivalent merged behavior:

- AI-agent orchestration R1: `company_ai_agent_tool_orchestration_r1_2026-09-14`.
- AI-agent R2 and R3: `company_ai_agent_tool_orchestration_r2_2026-09-15`
  and `company_ai_agent_tool_orchestration_r3_2026-09-15`.
- AI-agent R4: `company_ai_agent_tool_orchestration_r4_2026-09-30`.
- AI-agent R5: `company_ai_agent_tool_orchestration_r5_2026-10-05`.
  R5's existing evidence-first/classification R5 prerequisite still applies:
  `company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08`.
- Graph failure highlighting R1: `company_graph_failure_highlighting_r1_2026-09-28`.

All AI-agent R1–R5 READMEs and relevant frontend files were compared with the
company snapshot. The replacements retain R5's ChatPanel and chat.css behavior;
R5's ChatResultData.tsx and ChatToolExplanation.tsx are prerequisites, not included.
Graph status, stylesheet and theme files remain the graph-highlighting R1 versions.
This package does not carry any earlier backend changes. Compare the live checkout;
the snapshot is a preparation candidate, not proof earlier transfers were deployed.

## Exact production files

The only files to copy are listed in FILES_TO_COPY.txt:

- `frontend/src/components/DashboardShell.tsx`
- `frontend/src/components/GraphPanel.tsx`
- `frontend/src/components/GraphWorkspace.tsx`
- `frontend/src/components/chat/ChatPanel.tsx`
- `frontend/src/components/chat/ChatSessionSelect.tsx`
- `frontend/src/components/graph/GraphChatDock.tsx`
- `frontend/src/components/graph/ResizableGraphLayout.tsx`
- `frontend/src/hooks/useGraphWorkspace.ts`
- `frontend/src/styles/chat.css`
- `frontend/src/styles/graph-workspace.css`
- `frontend/src/styles/index.css`
- `frontend/src/styles/layout.css`

README.md, FILES_TO_COPY.txt, preflight.py and MANIFEST.sha256 are staging artifacts.
No tests, secrets, .env, certificates, backend code, private cases, reports, migrations,
lockfiles, dependency folders, compiled bundles or deployment configuration are included.
The old ChatSessionList.tsx can remain unused in the live checkout; no deletion is required.

## Stage, compare, then copy individual files

Transfer the ZIP to a staging directory outside the repository. The ZIP is transport only.

```sh
mkdir -p /home/coder/transfers
unzip /home/coder/transfers/company_graph_chat_workspace_r1_2026-10-06.zip -d /home/coder/transfers
TRANSFER_DIR=/home/coder/transfers/company_graph_chat_workspace_r1_2026-10-06
TARGET_REPO=/home/coder/projects/cs-innovation
python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"

while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Back up or commit existing live changes. If comparisons show newer or conflicting
live edits, merge those files manually instead of running the copy loop unchanged.
After all replacements are reviewed:

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO" --installed
```

The installed check compares exact package bytes. If you merged newer edits, omit
--installed and verify those merges through the build and browser smoke tests.
Do not extract the ZIP over the checkout or copy the staging helpers into it.

## Rebuild only frontend

```sh
cd "$TARGET_REPO"
docker compose build --no-cache frontend
docker compose up -d --force-recreate --no-deps frontend
docker compose logs --tail=80 frontend
curl -fsS http://127.0.0.1:8080/ > /dev/null
```

Use the existing company Nexus, CA/TLS and frontend proxy/build settings.
No backend/worker recreation, data migration, or volume operation is needed.
The preflight scans active company backend source/dependencies for prohibited
provider references; resolve any match before rebuilding.

## Verification

Preparation: the isolated company frontend candidate passed typecheck/production
build and its existing 11 tests. The matching local UI passed browser checks using
mocked API responses: desktop viewport, physical node clicks, down-state highlighting,
node/edge Inspector, route remounts, resize, sessions, draft/scroll persistence,
request payload, graph actions, pending/error recovery and mobile width. No live
company checkout, gateway, database or deployment was accessed. Vite's existing
large-bundle warning remains. Tests are available in the company source snapshot
but intentionally excluded from this ZIP.

After rebuilding, open the Coder-forwarded frontend port 8080 and hard-refresh:

1. Drag the divider; verify graph pan/zoom and input remain usable without page scrolling.
2. Click a known node; verify red down selection and properties in Inspector.
3. Visit Import and return; repeat node clicks and inspect a relationship's properties.
4. Ask about the selected system, send a query and verify graph highlighting.
5. Switch saved sessions and tabs; verify draft/scroll state and pinned composer.
6. Check a long reply, collapsed tool details, loading/error states and a narrow viewport.
7. Confirm existing CSV/evidence review and memory promotion still work.
