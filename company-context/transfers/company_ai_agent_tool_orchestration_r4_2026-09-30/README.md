# Company AI agent tool orchestration R4

This is the additive R4 revision in the AI-agent tool-orchestration family. It
requires R1, R2, and R3 from this family, plus the existing company
provider-neutral graph-chat baseline. It incorporates the R3 presentation
contract but is **not cumulative**: only the three production files listed in
`FILES_TO_COPY.txt` are included. Do not use it as a replacement for R1-R3.

R4 makes the real chat and investigation agent adapt answer length to the
question. Simple facts, counts, system lookups, and short direct dependency
lists can be answered in one or two sentences without a report template.
Incidents, broad or multi-hop dependency impact, root-cause work, and
multi-step investigations retain the detailed Summary/Results/AI-explanation
presentation. The verifier accepts either format. An explicitly empty
`aiExplanation` stays empty instead of triggering a second explanation call.
For a relevant prior incident, a concrete successful fix can appear under
Recommended Next Steps as a cited historical candidate after current
conditions, runbook requirements, and operational approval are checked.

## Exact included files

- `backend/app/services/ai_agent/constants.py` — tool-agent and final-answer
  prompts, including adaptive depth and historical resolution suggestions.
- `backend/app/services/shared/constants.py` — explanation and verifier rules.
- `backend/app/services/graph_chat/chat_service/service.py` — respects an
  explicitly empty explanation while preserving the existing fallback when
  the field is missing.
- `FILES_TO_COPY.txt` — the three repo-relative production paths above.
- `README.md` — this handoff.
- `preflight.py` — read-only package and prerequisite check.
- `MANIFEST.sha256` — hashes for the other six package files.

The source files are based on the current `company_code/` snapshot. That
snapshot's graph-chat service differs from the local Windows checkout. Review
the live checkout before copying; merge any newer company-only changes. In
particular, the intended service change is only the condition that checks
whether `aiExplanation` is **missing** rather than falsey. Do not replace a
newer live service file just to obtain that one-line change.

This archive contains no tests, private evaluation cases or reports, `.env`,
credentials, certificates, migrations, frontend files, or model settings.

## Stage, compare, and apply on the Linux/Coder machine

Transfer the ZIP to a staging location outside the live checkout. Adjust the
ZIP source path to where you placed it:

```sh
mkdir -p /home/coder/transfers
unzip -q /home/coder/company_ai_agent_tool_orchestration_r4_2026-09-30.zip -d /home/coder/transfers
TRANSFER_DIR=/home/coder/transfers/company_ai_agent_tool_orchestration_r4_2026-09-30
TARGET_REPO=/home/coder/projects/cs-innovation
python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"
```

Review the live paths and compare each exact file:

```sh
cd "$TARGET_REPO"
git status --short -- backend/app/services/ai_agent/constants.py backend/app/services/graph_chat/chat_service/service.py backend/app/services/shared/constants.py
while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

If a diff shows newer or conflicting live work, merge that file manually and
do not run the unchanged copy loop for it. When all three replacements are
safe, copy only the listed production paths:

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

The ZIP, README, manifest, preflight, and any test or private data stay outside
the target repository. Before rebuilding, scan active source and dependency
examples for prohibited company provider references:

```sh
cd "$TARGET_REPO"
rg -n 'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' backend/app backend/requirements.txt backend/.env.example
```

Resolve any active-source match before rebuilding; an empty result is expected.
Keep the existing `.env`, gateway, TLS/CA configuration, and named data volumes.

## Verify and rebuild

The focused tests live in `company_code/backend/tests/` but are not in this
ZIP. If compatible tests are present in the live checkout, run them from the
repository root. A host Python TLS error does not diagnose these prompt changes;
use the approved company Python environment for offline unit tests.

```sh
python -m pytest backend/tests/test_ai_agent_pipeline.py backend/tests/test_graph_chat_service.py -q
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
curl -fsS http://127.0.0.1:8000/health
```

The three prompt/service files can be smoke-tested through the normal chat UI:

1. `How many systems are there?` should return a short answer.
2. `Which systems are directly affected by APS?` should return a concise list
   when the result is small.
3. `Investigate the impact if APS fails, including prior relevant fixes` should
   retain the detailed report and label any past fix as historical advice.

The company snapshot's broader chat test suite currently has three unrelated
failures because its routing policy lacks
`has_read_only_information_request`; this R4 package does not alter routing.
The new behavior's focused tests passed in the snapshot. Live model wording
and deployment remain unverified until the company smoke test is run.
