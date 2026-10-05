# Company AI agent tool orchestration R5

Prepared 2026-10-05. This is a narrow additive overlay, not cumulative.
Requires AI-agent R1 (2026-09-14), R2 and R3 (2026-09-15), and R4
(2026-09-30) already merged, plus the existing R5 evidence-first company
baseline required by R2. It supersedes only the included paths. It does not
carry the earlier client, configuration, workflow, or service files.

## Changes and company compatibility

- Simple answers favor one line or a phrase, without forced headings or a
  duplicate count panel.
- Detailed browser answers use Overview, Systems/relationships, and grounded
  Recommendations, citing ingested reports and relevant historical memory.
- Browser chat hides verifier metadata; backend verification and corrections
  continue through the existing workflow.
- Confident model routes (confidence >= 0.7) stand. Memory semantics, session
  resolution follow-ups, destructive-write blocking, approved-tool validation,
  and query ownership remain backend-controlled. Low-confidence routes retain
  deterministic fallback.
- The company classifier retains its four-attempt retry/diagnostic behavior.
  Its policy gets the missing question-shape fallback method required by the
  router; copying the local Windows classifier would discard those retries.
- Company evidence-tool selection wording is preserved before the updated
  formatting section. No AI client, settings, service, workflow, or environment
  is replaced.
- The old ChatAnswerVerification.tsx may remain unused in the receiving
  checkout. No file deletion is needed to hide it.
- Existing saved answers keep their original text; new formatting applies to
  newly generated replies. Telegram formatting is outside this browser change.

## Exact production files

- `backend/app/services/ai_agent/constants.py`
- `backend/app/services/shared/constants.py`
- `backend/app/services/graph_chat/chat_service/routing.py`
- `backend/app/services/graph_chat/intent_routing.py`
- `frontend/src/components/chat/ChatPanel.tsx`
- `frontend/src/components/chat/ChatResultData.tsx`
- `frontend/src/components/chat/ChatToolExplanation.tsx`
- `frontend/src/styles/chat.css`

Transfer-only files: README.md, FILES_TO_COPY.txt, MANIFEST.sha256, preflight.py.
Tests, private cases/reports, .env, certificates, migrations, dependencies,
database data, build output, and model settings are excluded.
The classifier file is included because its missing policy method is a tightly
coupled routing dependency; its company retry implementation is preserved.

## Stage outside the live checkout

Transfer the ZIP to /home/coder/transfers (or another staging directory), then:

```sh
mkdir -p /home/coder/transfers
unzip /home/coder/transfers/company_ai_agent_tool_orchestration_r5_2026-10-05.zip -d /home/coder/transfers
TRANSFER_DIR=/home/coder/transfers/company_ai_agent_tool_orchestration_r5_2026-10-05
TARGET_REPO=/home/coder/projects/cs-innovation
python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"

while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Review every diff. If live files contain newer or conflicting changes, merge
those files manually instead of running the copy loop unchanged. Back up the
listed live files or commit existing changes before replacement. Once reviewed:

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

cd "$TARGET_REPO"
rg -n 'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' backend/app backend/requirements.txt
```

Resolve active-source matches before rebuilding. Preserve the live .env,
approved gateway/model assignments, TLS/CA and Nexus setup, and named volumes.
The preflight checks known source markers; it cannot prove earlier revisions
were deployed or that a live model will follow the prompts.

## Rebuild and verify from the target checkout

```sh
cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
docker compose build --no-cache frontend
docker compose up -d --force-recreate --no-deps frontend
curl -fsS http://127.0.0.1:8000/health
docker compose logs --tail=80 backend memory-worker frontend
```

Do not extract into the checkout or copy transfer-only files into it. No
volume-removal command is needed.

Smoke test in browser chat:
1. Ask "How many systems are there?" Expect a short answer without count duplication.
2. Ask for affected systems of a known system. Expect a system list when available.
3. Ask for a detailed investigation and recommendations from uploaded evidence.
   Expect Overview, system/relationship context when available, and cited recommendations.
4. Confirm no Verified / Revised by verifier / Verifier unavailable badge appears;
   use backend logs to confirm verification still runs.
5. Ask a product question containing "systems" (for example, explain the systems
   view). A confident generic model route should stay generic.

Preparation checks: local frontend typecheck, build, and existing seven tests
passed for the corresponding source changes. Package preflight validates hashes,
Python syntax, routing cases, company retry preservation, and prerequisite
markers without third-party dependencies. Backend pytest was unavailable in the
local environment. No live company checkout, gateway, or deployment was accessed.
