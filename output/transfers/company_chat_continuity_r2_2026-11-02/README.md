# Company chat continuity R2 — APS next-step follow-up

Prepared November 2, 2026. Narrow additive revision, not cumulative. Requires
[chat continuity R1](../company_chat_continuity_r1_2026-11-02/README.md) already
merged, plus company AI-agent R1–R6 or equivalent. R1 is the only earlier
revision in this family; its history/browser fixes remain prerequisites.
No live company checkout, model request or deployment was performed.

## Trigger and behavior

User: `what will happen if aps is down`
Assistant: answers the APS dependency-impact question.
User: `what to do next`

The last message should continue the APS investigation. It need not repeat APS
or require long-term memory. The routing prompt now explicitly covers this
continuation, and the investigation prompt permits the recent subject to be
reused for next-step questions. A bounded backend fallback recovers generic or
unsupported routes only for an entire short next-step question, when the most
recent assistant turn is an investigation answer and session state has grounded
system IDs. It leaves routing failures, clarification, memory curation, missing
context, intervening generic answers and independent/topic-changing questions
alone. The original user question and context reach the agent unchanged.

This preserves read-only investigation and model-owned tool selection. The
agent must ground recommendations in available evidence and must not treat a
hypothetical APS outage as proof of a current outage or a confirmed cause.
Long-term memory deletion or retrieval failure remains unverified and separate.

## Exact production files

Only the four paths in FILES_TO_COPY.txt are deployed:

- backend/app/services/graph_chat/chat_service/service.py
- backend/app/services/graph_chat/follow_up.py (new)
- backend/app/services/graph_chat/constants.py
- backend/app/services/ai_agent/constants.py

The service retains R1 changes because the follow-up hook must run inside that
same file. The two prompt files use the newer AI-agent R6 transfer baseline,
preserving flexible tools, source selection and presentation; copying the older
snapshot prompts would regress R6. These earlier contents are tightly coupled
to the changed files, not a cumulative application bundle. R6 routing.py and
R5 intent_routing.py remain existing prerequisites and are not replaced.

R1's other three files, browser code, provider clients, settings, databases,
dependencies, tests and private data are not included. README, file lists,
hashes and preflight remain in staging. The matching ZIP is transport only;
extract it outside the live checkout and deploy individual listed files.

## Stage, compare and copy

Transfer this loose folder outside the checkout, after reviewing/installing R1.
Compare live source and back up originals before changing files.

```bash
TRANSFER_DIR=/home/coder/transfer-staging/company_chat_continuity_r2_2026-11-02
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

Resolve conflicts by merging; do not overwrite newer live edits with the copy
loop unchanged. Baseline hashes describe R1 service plus R6 prompt files, not
an inspected live checkout. Preflight also checks R1 context/browser prerequisites
and the R5 routing method. For reviewed matching files:

```bash
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python3 "$TRANSFER_DIR/preflight.py" "$TARGET_REPO" --installed
```

Installed hashes expect exact package contents after CRLF/LF normalization;
intentional manual merges require separate review. Preserve private settings,
certificates, named volumes and other company overlays.

## Rebuild and acceptance

R2 changes only backend source. From the verified checkout, finish active jobs
and run each command only after its predecessor succeeds:

```bash
cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
curl --fail http://127.0.0.1:8000/health
```

If R1 is being installed at the same time, also follow its frontend rebuild
instructions. In one chat, repeat the exact APS sequence above. The next-step
answer should stay scoped to APS; if the fallback was needed, the API response
routeDecision has route graph_query and contextualFollowUp true. A model-selected
graph_query can succeed without that marker. Confirm the same session ID and
inspect `podman logs --tail 150 backend` if the answer remains generic. Live
source/response/log evidence is still needed to identify the deployed failure.

## Verification

118 focused backend tests pass on a temporary company snapshot with its
documented R5 intent_routing.py and R6 routing.py prerequisites. Includes 24
new next-step cases/integration coverage, plus the 94 R1 session, curation and
serialization tests. The scripted integration verifies original APS context
reaches the investigation path; live model answer quality is not established.
Two obsolete prompt assertions were aligned with R6's existing source-choice
rules. Tests stay in company_code/backend/tests, outside this transfer.
No frontend code changes in R2; R1's frontend verification remains applicable.
