# Evidence R37 — question-specific answer layout

Narrow, non-cumulative prompt-only update for the restored company V5 baseline.
Includes only two production files. No new tests or format validator were added;
no tests were run, as requested. Python syntax and package integrity were checked.
Live model/gateway response quality remains unverified.

## Behavior

Outage-impact questions: graph-supported potential impact, relevant cited past
incident/resolution when retrieved, then a final answer paragraph containing
concrete recovery/check suggestions and conditions to verify before a past fix.
Next-step/troubleshooting/recovery questions: lead answer with the requested
actions, including relevant historical/document support and current conditions.
Missing relevant history is disclosed; evidence-gathering advice must be justified.
Writer and verifier agree that these requested actions belong in answer, not
only aiExplanation or followUpSuggestions. Simple lookups/counts remain concise.
This is question-specific guidance, not a mandatory format for every question.
It does not introduce a new schema, validation gate, retrieval policy, tool loop,
model assignment or V6 behavior. It cannot create evidence that was not retrieved.

## Prerequisites

Existing company V5/R33 with its R32/R31/R30/R29, R23/R24, R22 (R20/R21),
evidence R5-R19, AI-agent R1-R6, chat-continuity R1/R3 and compatible Docling
baseline, or equivalent merged behavior. Retain evaluator R25-R28. If V6/R34 is
still installed, complete the separate R36 rollback first; R37's two files cannot
remove V6 modules/UI. A company checkout already on V5 does not need to install
the cancelled R35 package. R37 incorporates the earlier historical-incident prompt
amendment in constants.py. Earlier prerequisite files are not bundled here.

## Copy files

Unzip locally into a separate folder outside checkouts. Keep the ZIP/this README
locally. Compare and merge newer live edits, then copy/paste the two individual
files into remote NGINe Coder at the paths below. No ZIP upload/remote unzip.
Do not replace private .env or provider clients; keep current keys, endpoints,
model routes, token budgets, embedding dimensions, TLS and persistent volumes.

Exact included destination paths:

- backend/app/services/ai_agent/constants.py
- backend/app/services/shared/constants.py

## Activate in remote Coder checkout root

This changes Python prompt code, so rebuild the shared backend image and recreate
its consumers individually; editing .env or restarting the old image is insufficient:

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
```

No frontend rebuild, environment setting, migration, backfill, source refresh,
re-embedding or index rebuild. Ask a new outage-impact question and a next-step
follow-up after deployment. Check answer versus aiExplanation in the actual
response, the verifier outcome and retrieved historical evidence. Prompt alignment
improves consistency but does not guarantee every model response's wording/layout.
Prepared only; sending and live installation are not confirmed.
