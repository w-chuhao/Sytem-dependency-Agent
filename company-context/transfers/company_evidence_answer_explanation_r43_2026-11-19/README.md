# R43: explain findings and reconcile historical evidence

Prepared November 19, 2026. Narrow additive/non-cumulative follow-up to R42:
two runtime prompt files and three owning guides. No earlier runtime files are
bundled. Requires the R42 bounded-context company candidate and its documented
restored V5/R33/R36, R38 (incorporates R37), and earlier company prerequisites,
or verified equivalent merged source. Withdrawn R34/V6 and cancelled R35 are
not prerequisites. R39-R41 evaluator work is independent. Keep R42 and earlier
pending packages; this ZIP does not replace a full checkout or the R42 package.

## What changes

A shared explanation contract is used by the tool-agent evidence brief, answer
writer, graph-result fallback explainer and final verifier. The Overview answers
the question; AI explanation interprets the findings, consequences, relevant past
incident comparisons and specific remaining uncertainty. Inline citations remain.
Retrieval inventories, tool/database names, match reasons and other internal
metadata should appear only when requested or when a material lookup failure
limits the answer. The old fallback recommendations-only instruction is removed.

A retrieved incident report is historical evidence even if there are no separate
long-term-memory records. The verifier checks both prose fields together and may
correct a contradictory explanation while preserving a supported Overview. A
report with an unknown resolution must be described as such, rather than as no
incident history. Ordinary documents do not automatically establish prior
incidents; past incidents never prove the present cause or a guaranteed fix.

This is prompt guidance, not a semantic code validator. Offline scripted tests
verify evidence delivery and correction plumbing, not live model compliance.
No new model call, schema, API/frontend change, dependency, environment setting,
private data/configuration edit, retrieval/ranking change or memory write.
Company-specific session instructions, provider clients, JSON parsing, approved
model/output-budget assignments and R42 context limits remain in place.

## Copy the individual files

On the company laptop, unzip into a separate local folder outside project
checkouts. Keep the ZIP and this README locally. In remote NGINe Coder, confirm
the actual checkout path, stage loose files outside it when practical, compare
these five destinations with live source and merge newer/conflicting edits before
copying complete individual files or their contents at the preserved paths:

- `backend/app/services/ai_agent/constants.py`
- `backend/app/services/shared/constants.py`
- `docs/ai/current-graph-chat.md`
- `docs/ai/conversational-retrieval.md`
- `handover/ai/investigation-workflow.md`

Copy both Python files together because the agent prompt imports the shared
contract. Save UTF-8/LF. No JSON transport conversions, ZIP upload or remote unzip
are needed. Tests remain in the local company snapshot and are excluded here.
If R42 is not applied yet, compare/copy its files and then these R43 replacements
before performing one shared backend rebuild. Do not modify the existing R42 ZIP.

## Rebuild and check in Coder

Run from the verified remote Coder checkout root, after manual comparison/copy.
These are instructions, not commands already executed against your environment:

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
curl --fail http://127.0.0.1:8000/health
```

The established docker compose wrapper is Podman Compose 1.0.6. Preserve TLS,
Nexus, private .env files and named volumes; follow handover/code-changes.md if
storage constrains rebuilding. No frontend rebuild, migration, backfill,
re-ingestion, re-embedding or index rebuild is required.

With private data kept inside Coder, compare: an incident report with no separate
memory; a report without a confirmed cause/fix; a graph-plus-history investigation;
and a simple count/lookup. The explanation should interpret supported findings
without contradicting the Overview or merely listing sources. Specific gaps must
remain explicit; simple lookups should still leave aiExplanation empty. Check
that supported requested actions remain in answer and current causes are not
inferred from past incidents. Retrieval-mechanics questions may discuss sources.

Local offline verification: 176 tests passed; company snapshot: 188 passed.
Includes document-only and mixed document/memory context plus explanation-only
verifier correction. Company source and tests are synchronized. Archive CRC,
exact inventory, provider exclusions and source/staging/member equality checked.
Live model behavior, company source conflicts, rebuild, sending and deployment
remain unverified. Prepared only; no sensitive logs were requested or used.
