# Graph chat workspace R4 — HTML saved-chat chooser

Prepared November 2, 2026. Narrow two-file frontend overlay, not cumulative.
Requires workspace R1 and R2 or equivalent merged behavior. Workspace R3 is
superseded and optional. This family is separate from chat-continuity R1–R3;
no memory/backend change is included or required.

## Why another revision

The supplied screenshot shows a native popup with blank-looking rows while
selecting a row still opens the correct conversation. R3's CSS color correction
did not resolve the reported display. The screenshot alone does not establish
the browser/OS cause or whether the R3 CSS was loaded.

R4 replaces the native select/option popup with an HTML disclosure and actual
chat-title buttons. Titles are ordinary page text with app-controlled colors,
independent of native popup text painting. Empty/whitespace titles show Untitled
chat. The active session title, loading/current-conversation labels and New Chat
action remain. Selection passes the original session ID through the existing
callback; no API or stored session data changes.

The chooser supports Tab, arrow keys, Home/End, Enter and Escape, closes on outside
click/focus leaving, and disables while loading/busy. Its scrollable menu uses
the selector width and stays above chat content. It uses the existing React
dependency and has no additional packages.

## Exact production files

FILES_TO_COPY.txt contains only:

- frontend/src/components/chat/ChatSessionSelect.tsx
- frontend/src/styles/graph-workspace.css

The two files must be copied together. The stylesheet retains R2's graph/chat
layout and replaces R3's native-select rules with the HTML chooser styles. Earlier
R1/R2 contents are retained only in these tightly coupled replacement files;
other earlier revision files remain prerequisites, not part of this package.
Prior transfers are unchanged. Tests, screenshots, browser harness, dependencies,
backend files, credentials and private data are excluded. README, preflight and
hash files stay in staging. The ZIP transports the loose folder only.

## Compare and copy both files

Extract outside the live checkout. Compare the actual live source and back up
the originals first. Preflight accepts the component/workspace CSS from earlier
R1/R2/R3 revisions where relevant, normalizing CRLF/LF. Hash matches are not proof
that all earlier prerequisites are deployed. Merge newer live changes rather
than overwriting conflicts.

```bash
TRANSFER_DIR=/home/coder/transfer-staging/company_graph_chat_workspace_r4_2026-11-02
TARGET_REPO=/home/coder/projects/cs-innovation
python3 "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"

while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

After reviewing matching files:

```bash
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python3 "$TRANSFER_DIR/preflight.py" "$TARGET_REPO" --installed
```

Installed checks expect supplied hashes after newline normalization. Intentional
manual merges require separate review. Keep private settings/certificates and
named volumes intact. Rebuild only frontend, running commands in order from the
verified company checkout:

```bash
cd "$TARGET_REPO"
docker compose build frontend
docker compose up -d --force-recreate --no-deps frontend
```

Hard-refresh the company browser. The new control opens a styled list of text
buttons; it no longer opens the system's native select menu. If the old native
popup remains, verify copied paths, the rebuilt/recreated frontend and browser
assets before changing data. Open the list, confirm labels, choose an earlier
conversation and check its transcript. Also test keyboard navigation and a narrow
window. No backend rebuild or database operation is needed.

## Verification and limits

Frontend production build/typecheck and all 25 frontend tests passed, including
three component regressions for labels, whitespace-title fallback, current chat,
empty state and disabled controls. Headless Chrome with a dark desktop preference
verified visible labels, keyboard and pointer session-ID selection, Escape/focus,
outside-click closing, busy states and a 380px viewport. Desktop/narrow screenshots
were visually inspected. The browser harness uses fixture sessions with the real
component and CSS, not a live backend; company browser/OS behavior and deployment
remain unverified. Company component/CSS match the tested local frontend files.
