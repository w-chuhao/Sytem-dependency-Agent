# Graph chat workspace R3 — visible saved-chat choices

Prepared November 2, 2026. Narrow frontend-only overlay, not cumulative. Requires
graph-workspace R1 and R2 or equivalent merged behavior, retaining their existing
prerequisites. This is the graph-workspace revision family, separate from chat
continuity R1–R3; those memory changes are not required or replaced.

## Change

The saved-chat dropdown options previously relied on native browser/desktop
colors. Existing chats could remain selectable while their labels were unreadable.
The selector now sets color-scheme light and explicit theme text/background
colors; option entries receive matching colors. Fallback colors are dark text
on white. The global select arrow, selected value, disabled behavior, loading
and session-selection logic remain intact.

The only production file, also listed in FILES_TO_COPY.txt, is:

`frontend/src/styles/graph-workspace.css`

Its R2 full-width layout is preserved byte-for-byte apart from these scoped color
rules. The entire stylesheet is supplied because it owns those rules; no other
R1/R2 files are carried forward. No backend, database, settings, dependencies,
components, tests or private data are included. README, preflight and hash files
stay in staging. The ZIP transports the loose folder only.

## Compare and copy the stylesheet

Extract outside the live company checkout. Compare live source and back up the
original. Merge newer live CSS changes rather than overwriting conflicts.

```bash
TRANSFER_DIR=/home/coder/transfer-staging/company_graph_chat_workspace_r3_2026-11-02
TARGET_REPO=/home/coder/projects/cs-innovation
python3 "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"
diff -u "$TARGET_REPO/frontend/src/styles/graph-workspace.css" "$TRANSFER_DIR/frontend/src/styles/graph-workspace.css" || true
```

For a reviewed matching R2 baseline:

```bash
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python3 "$TRANSFER_DIR/preflight.py" "$TARGET_REPO" --installed
```

Preflight normalizes CRLF/LF for comparison. Installed hashes expect the exact
supplied stylesheet; intentional manual merges need separate review.

## Rebuild only the frontend

Run each command from the verified checkout only after the previous succeeds:

```bash
cd "$TARGET_REPO"
docker compose build frontend
docker compose up -d --force-recreate --no-deps frontend
```

Hard-refresh the browser, open the saved-chat dropdown and verify that both the
selected label and all past-chat choices are readable. Select an earlier chat
and confirm its history loads. Check the affected company browser/desktop theme.

## Verification

Frontend typecheck (as part of build), production build and all 22 existing
frontend tests passed. Company and tested local CSS match. A byte comparison
confirms only the selector color rules differ from workspace R2. No artificial
CSS assertion tests were added. Native popup behavior on the company browser
has not been inspected; live deployment and visual acceptance remain pending.
