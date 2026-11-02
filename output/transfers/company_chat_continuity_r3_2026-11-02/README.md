# Company chat continuity R3 — AI-selected short-term context

Prepared November 2, 2026. Narrow additive backend overlay, not cumulative.
Requires chat-continuity R1 plus the company AI-agent R1–R6 baseline or verified
equivalent. R2 is superseded and optional: R3 replaces all four R2 production
files and its phrase-based fallback. R1 browser restoration and nested assistant
history remain prerequisites. Earlier R1/R2 folders and the R2 ZIP are unchanged.

## Behavior

```text
Current message + whether prior chat context is available
  -> AI returns {"requiresContext": true/false}
  -> true: backend reads bounded current-session transcript and state
     false: backend opens the session without loading earlier context
  -> routing AI sees the selected context and chooses the route
  -> existing investigation, conversational answer or memory-curation workflow
  -> persist the new turn and merge session state
```

The selector uses a semantic prompt, not regexes, phrase lists, system names or
an APS-specific branch. It runs before retrieval and receives no prior transcript.
An implicit follow-up can request short-term memory; an independent new topic can
skip it. After retrieval, the normal routing model decides what to do. The
backend does not force graph_query based on the wording or the selector result.

The selector's only accepted decision field is a strict boolean. Model-supplied
session IDs or other fields cannot redirect retrieval: the backend uses the
existing request's session identity and ownership checks. Memory stays bounded
to the current chat. Long-term recall remains a separate approved agent tool.

When no prior chat is available, selection is skipped. With prior context, this
adds one model round trip using the existing company AITextClient/main model.
Malformed output or selection failure conservatively retrieves bounded context
and records fallback status; it still does not force a route. A standalone turn
reads existing state only after answering, for persistence merging, so its save
cannot erase earlier working memory. This persistence read is never supplied to
the routing or answering model for that standalone turn.

routeDecision.sessionContext records required plus status model, unavailable or
fallback. This patch does not establish live model accuracy, restore deleted
records, change the existing 12-hour inactive-session expiry or repair search.

## Exact production files

FILES_TO_COPY.txt lists only these five backend paths:

- backend/app/services/graph_chat/chat_service/service.py
- backend/app/services/graph_chat/follow_up.py
- backend/app/services/memory/coordinator.py
- backend/app/services/graph_chat/constants.py
- backend/app/services/ai_agent/constants.py

follow_up.py now contains ShortTermContextSelector; the R2 regex and
preserve_investigation_follow_up function are removed. The service and coordinator
must change together to select before reading memory and preserve lazy-state
saves. Their R1 behavior is retained because those same files are modified.
The prompt files retain the reviewed R6 flexible source-selection baseline and
replace R2's phrase-specific wording with general semantic-context instructions.
R5 intent_routing.py and R6 routing.py remain required and are not replaced.

No frontend, SQL, database, dependency, provider setting/client, credentials or
tests are included. All other company evidence, Docling, graph and serialization
overlays remain in place. Transfer README, preflight and hash files stay in staging.
The ZIP is only transport for this loose folder; copy individual listed files.

## Stage, compare and deploy files

Extract outside the live checkout. Back up originals and inspect the live code,
running services and configuration before applying this candidate.

```bash
TRANSFER_DIR=/home/coder/transfer-staging/company_chat_continuity_r3_2026-11-02
TARGET_REPO=/home/coder/projects/cs-innovation
python3 "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"

while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'New file: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Baseline hashes accept the documented R1/R2/R6 versions where applicable, including
an absent follow_up.py when R2 was never installed. They are not proof of live
source freshness. Preflight also checks R1's unchanged hook/session-history files
and the R5 routing method. Manually merge newer/conflicting files; do not run the
copy loop unchanged over those edits. For reviewed matching files:

```bash
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python3 "$TRANSFER_DIR/preflight.py" "$TARGET_REPO" --installed
```

Installed checks expect transferred hashes after CRLF/LF normalization; intentional
manual merges require separate review. All production members use LF.

## Rebuild and live acceptance

Finish active jobs, then run each command only after the previous one succeeds
from the verified company checkout. Preserve private environment, certificates,
runtime records and named volumes.

```bash
cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
curl --fail http://127.0.0.1:8000/health
```

No frontend rebuild is needed for R3 alone. Install R1's frontend changes too if
not already merged, following its instructions. In the same chat, ask what happens
if APS is down, then ask what to do next. Check sessionContext.required true and
that the answer continues APS using available evidence. Try a differently worded
follow-up, then an explicit unrelated new question; the selector should request
context for the continuation and skip it for an independent topic. The normal
model still owns routing after retrieval. Ask to save the prior discussion and
confirm validation/queue status instead of assuming the memory is already active.
Use `podman logs --tail 150 backend` and API response metadata for live failures.

## Offline verification

112 focused backend tests pass on the company snapshot with its documented R5
intent_routing.py and R6 routing.py prerequisites. The context-selector tests
script model outputs; they verify boolean validation, arbitrary/multilingual
wording, both decisions for the same question, no available context, failure
fallback and selection-before-retrieval ordering. Integration tests verify the
APS discussion reaches routing/investigation only after a model request and that
model-supplied session IDs cannot redirect retrieval. A coordinator regression
checks no history/state read on open and a later state merge preserving memory.
Existing routing/tool tests isolate context selection to verify their own stage.
Session, memory-curation and UUID/date serialization regressions remain covered.

Tests remain under company_code/backend/tests and are excluded from the transfer.
No live company model, database or deployment was accessed. Model selection
quality and the final answer must still be checked in the deployed environment.
