# Evidence R38 — AI explanation for non-simple investigations

Narrow additive update for the restored company V5 baseline. Incorporates R37's
two prompt files plus the explanation heading; no separate R37 copy required.
Company-specific semantic session-context instructions and provider adaptations
are preserved. No V6, new response schema, validator, config or model call added.

Non-simple investigation/explanatory answers now request nonempty aiExplanation:
evidence-based rationale, implications, context or limitations without repeating
answer. It may contain supported advice but is not limited to recommendations.
Simple fact/count/system/direct-dependency lookups leave it empty. Requested
outage/recovery actions remain in answer; outage answers keep the final recovery
paragraph. UI heading changes Recommendations to AI explanation. This applies to
the investigation writer/verifier path; generic chat is not redesigned.

No tests added/run per user instruction. Python syntax/provider checks, local
frontend TypeScript checking and ZIP integrity passed; the company UI component
matches the locally checked version. Prompt compliance/live quality unverified.

## Prerequisites

Existing V5/R33/R36 or equivalent merged company baseline: retain R32/R31/R30/R29,
R23/R24, R22 (R20/R21), evidence R5-R19, AI-agent R1-R6, chat-continuity R1/R3,
compatible Docling and evaluator R25-R28. If V6/R34 is still installed, complete
R36 rollback first. Cancelled R35 delivery is not an installation prerequisite.
These earlier files are not bundled. The replacements retain R37's targeted
answer layout and the earlier V5 incident/recovery prompt amendment.

## Copy individual files

Unzip locally outside checkouts; keep ZIP/README locally. Compare/merge newer
live edits and copy/paste individual files at these paths in remote NGINe Coder:

- backend/app/services/ai_agent/constants.py
- backend/app/services/shared/constants.py
- frontend/src/components/chat/ChatToolExplanation.tsx

No remote ZIP upload/unzip. Keep private .env, keys/URLs, model routes/budgets,
embedding dimensions, TLS, volumes and data unchanged.

From the verified company checkout root after applying all three files:

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
docker compose build frontend
docker compose up -d --force-recreate --no-deps frontend
```

Backend and frontend rebuilds are needed. No new env settings, SQL migration,
backfill, document refresh, re-embedding or index rebuild. Verify a simple lookup
and a non-simple investigation after copying. Explanation is part of the existing
writer response. Prepared; sending and live installation unconfirmed.
