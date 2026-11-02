# Company chat continuity R1

Prepared November 2, 2026. Independent new family, first revision; additive,
not cumulative. No earlier chat-continuity revision exists or is required.
Company deployment and live database state have not been inspected.

## Problem and correction

Six generated session notes previously displaced every recent transcript turn
when the combined history was capped at six. Notes and conversation now have
independent bounds, with conversation last so downstream recent-turn consumers
receive actual discussion. General-chat replies now save their transcript and
return session identity. New sessions with no stored context retain the submitted
browser history. Assistant history reads the existing nested response envelope,
preserving answer, intent and system parameters. Browser reload/remount restores
the cached conversation and session instead of deleting them automatically.
The explicit New Chat action still clears the active chat.

These changes preserve the context supplied to a subsequent memory-curation
request. Long-term memory still uses existing validation, queue and review rules.
This patch does not restore deleted rows or repair an unavailable search index.
The existing automatic 12-hour inactive-session expiry remains in place; it can
delete transcript/state independently of these bugs. Check live session age and
backend logs if context vanished after inactivity. Do not clear databases to
diagnose missing context.

## Baseline and exact files

Requires the existing company provider-neutral application, AI-agent R1–R6
(particularly R5 intent_routing.py and its has_read_only_information_request
method), and the existing session API/frontend hook, or verified equivalent
merged source. Retain session-JSON-serialization R1 where installed. Retain all
evidence R22–R31, Docling and graph-workspace overlays already installed; this
transfer does not carry or replace their files. No earlier family revisions are
incorporated. Reviewed AI-agent R1–R6 and graph-workspace R1/R2 READMEs and
overlapping files, the session-serialization R1 transfer and company snapshot.

Only these four production files are in FILES_TO_COPY.txt:

- backend/app/services/memory/coordinator.py
- backend/app/services/memory/short_term/session_memory.py
- backend/app/services/graph_chat/chat_service/service.py
- frontend/src/hooks/useGraphChat.ts

The company service retains model-led routing, routing-failure handling and
provider-neutral interfaces. No provider clients, settings, dependencies,
repository SQL, schemas, migrations, private data or tests are transferred.
README.md, preflight.py, FILES_TO_COPY.txt and hash files stay in staging.
Hash comparisons normalize CRLF/LF; transferred production source is LF.

## Stage, compare and copy

Carry this loose folder to a staging directory outside the live checkout.
Deployment uses only individual production paths in FILES_TO_COPY.txt.

```bash
TRANSFER_DIR=/home/coder/transfer-staging/company_chat_continuity_r1_2026-11-02
TARGET_REPO=/home/coder/projects/cs-innovation
python3 "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"

while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Back up the four live originals. Baseline hashes describe the reference snapshot,
not a verified live checkout. Resolve any preflight mismatch by comparing/merging
newer live edits; do not run the following copy loop unchanged over conflicts.
The snapshot itself lacks the R5 policy method, so preflight correctly refuses it
until its documented prerequisite is merged. That policy is not part of this fix.

For reviewed matching files:

```bash
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python3 "$TRANSFER_DIR/preflight.py" "$TARGET_REPO" --installed
```

Installed preflight expects exact transferred bytes after line-ending normalization;
intentional manual merges require separate review.

## Rebuild and verify

From the verified company checkout, finish active imports, then run each command
only after its predecessor succeeds. Podman Compose consumers are recreated
individually; preserve named volumes and private environment/certificates.

```bash
cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose build frontend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
docker compose up -d --force-recreate --no-deps frontend
curl --fail http://127.0.0.1:8000/health
```

In a new chat, provide a specific incident and recovery action. Ask a follow-up
without repeating the incident, then request a long-term memory proposal from
that discussion. Confirm the queue/review result rather than assuming a proposal
is active. Reload during the same session and confirm the conversation remains.
Inspect `podman logs --tail 150 backend` for session ID continuity, nonzero stored
history counts, memory proposals and persistence errors. A live memory-recall
failure still needs its retrieval trace and Postgres/search status checked.

## Offline verification

94 focused company backend tests passed on a temporary company-source overlay
with the documented AI-agent R5 intent_routing.py prerequisite. This includes
generic-turn persistence, transcript survival with six memory notes, nested
assistant history, a saved turn reaching the next memory-curation call, existing
long-term proposal queueing and UUID/date serialization regressions. Tests remain
under company_code/backend/tests and are excluded from this transfer.

The unmerged snapshot has three routing-test failures from the missing R5 method;
those pass with the prerequisite. The local Windows full graph-chat test file
also has unrelated workflow/search expectation failures; it is not the company
validation baseline. Frontend typecheck/build and all 22 frontend tests passed,
including three new restoration/cache tests. The company hook and its test match
those tested local frontend files. No live company deployment or data recovery
is claimed.
