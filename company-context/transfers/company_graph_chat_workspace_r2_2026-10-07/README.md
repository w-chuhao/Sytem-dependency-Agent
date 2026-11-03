# Graph chat workspace — R2

Prepared 2026-10-07. Narrow additive overlay, **not cumulative**.
Requires `company_graph_chat_workspace_r1_2026-10-06` already merged, or verified
equivalent behavior. R1's AI-agent R1–R5, evidence-first/classification R5 and
graph failure-highlighting R1 prerequisites still apply. This package incorporates
R1 behavior in its two replacement files; other earlier files are not supplied.

## Changes

The graph is full width above chat. The chat panel, conversation and input also
fill the available width, with a bounded 560px panel height. History scrolls
inside the panel, keeping the input at its bottom. Chat/Inspector tabs, saved
sessions, tool details, selection chips and graph actions retain R1 behavior.
Inspect properties now scrolls to the Inspector below the graph. The unused
horizontal resizing divider is removed from the active layout.

## Exact contents

Production paths, also listed in FILES_TO_COPY.txt:

- `frontend/src/components/GraphWorkspace.tsx`
- `frontend/src/styles/graph-workspace.css`

Transfer-only artifacts: README.md, FILES_TO_COPY.txt, preflight.py, MANIFEST.sha256.
No tests, backend code, secrets, .env, settings, Dockerfiles, Compose, dependencies,
build output, migrations or data are included. The earlier evidence-review UI
is separate; this package does not replace its company multi-source behavior.

R1's `GraphChatDock.tsx` must be at `frontend/src/components/graph/GraphChatDock.tsx`,
not `frontend/src/graph/GraphChatDock.tsx`. The preflight checks that exact path.
R1's ResizableGraphLayout.tsx may remain unused on the company machine; no deletion
is required to apply R2. It has been removed from active local source.

## Stage outside the checkout, compare, then copy

The ZIP only transports the folder. Transfer it to staging, then:

```sh
mkdir -p /home/coder/transfers
unzip /home/coder/transfers/company_graph_chat_workspace_r2_2026-10-07.zip -d /home/coder/transfers
TRANSFER_DIR=/home/coder/transfers/company_graph_chat_workspace_r2_2026-10-07
TARGET_REPO=/home/coder/projects/cs-innovation
python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"

while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Back up or commit existing edits. If a diff shows newer or conflicting company
work, merge that file manually instead of running the unchanged copy loop.
After reviewing both replacements:

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO" --installed
```

The installed check expects exact package bytes; if you merged newer edits,
omit --installed and validate the merge through build and browser checks.
Keep README, manifest and helpers in staging; do not extract into the repository.

## Rebuild only frontend

```sh
cd "$TARGET_REPO"
docker compose build --no-cache frontend
docker compose up -d --force-recreate --no-deps frontend
docker compose logs --tail=80 frontend
```

Keep the existing company Nexus, proxy/build settings, TLS/CA and named volumes.
The read-only preflight verifies hashes, R1 frontend markers and provider-neutral
active source; resolve reported matches before rebuilding. No backend or worker
rebuild is needed. Markers cannot prove prior deployment or live model behavior.

## Verification

Local frontend typecheck/build and all 11 existing tests passed. The isolated
company frontend candidate also passed build and 11 tests. Local browser checks
with mocked APIs cover full-width stacking, bounded chat height, pinned input,
physical node/down selection, node/edge inspection, draft/scroll persistence,
sessions, loading/errors, graph actions, navigation remounts and mobile overflow.
The existing Vite large-bundle warning remains. No live company checkout, model,
database or deployment was accessed. Tests are excluded from the ZIP.

After rebuilding, hard-refresh the forwarded frontend port 8080 and verify:

1. Graph and chat span the same width with chat below; history scrolls inside chat.
2. Node clicks mark the investigated system down; Inspect properties opens and
   scrolls to Inspector, including after visiting Import and returning.
3. Saved sessions, tab switching, drafts, Show on graph and selected-system focus work.
4. Edge properties, mobile layout, error states and existing evidence/CSV import work.
