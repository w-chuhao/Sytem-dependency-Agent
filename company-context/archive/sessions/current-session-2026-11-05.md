# November 5, 2026 — V6 claim grounding and feedback

The user approved implementation of the detailed V6 plan for local and company
source, choosing strict-by-default publication, readable cited prose and inline
feedback without an admin queue. Workflow exploration/simplification constraints
and the company-code-context delivery rules were followed; no subagents used.

Implemented request-local evidence registration before summarization; typed answer
blocks and per-block semantic judgment; deterministic strict/advisory rendering;
bounded V5 recovery; partial-answer preservation without unchecked rewrite leaks;
and a final fallback gate. Graph data/IDs and current-state authority are retained.
Feedback is append-only in Postgres, tied to actual assistant-event IDs, validates
existing session ownership/reference provenance, deduplicates retries and cascades
on session deletion. Feedback does not promote memories or change evidence.

Added inline citation evidence views, feedback controls, saved-history identity,
additive/fresh-install schemas, configuration guidance and a separate opt-in
reviewed-conversation evaluator. Independent judgments never reuse online
approval as a quality score. Verification failure is not successful abstention.
Ranking, retrieval-only evaluator v22 and ingestion behavior remain unchanged.

Company changes were merged into its candidate, preserving provider clients,
JSON parsing/diagnostics, model budgets/assignments and semantic session context.
The later unpackaged R33 historical-incident prompt amendment is included in R34.
No wholesale Windows-source copy or provider/client replacement was performed.

Validation: local backend 584 passed, 3 skipped; company backend 678 passed,
10 skipped. Each frontend passed 30 tests, typechecking and production build.
39 focused V6 tests pass; the disposable-Postgres integration requires
CHAT_FEEDBACK_TEST_DSN and was skipped. Legacy scripted-answer suites explicitly
exercise the off rollback contract; strict-mode tests are separate. Existing
live-search and evidence-linking fixture leakage was isolated using the company
patterns. Frontend esbuild checks required normal parent-directory access outside
the sandbox; approved checks succeeded. Builds retain the existing large-bundle
warning; no dependency changes were introduced.

Prepared [R34 ZIP](../../transfers/company_evidence_v6_grounding_r34_2026-11-05.zip) and
[loose individual files](../../transfers/company_evidence_v6_grounding_r34_2026-11-05/).
35 production/configuration/migration files plus README; CRC, inventory, AST,
provider scan and snapshot/staging/member byte comparisons passed. SHA-256:
`4963e38b9c015b12e05736dac663089c6e04c87fd1d69865abba5df5418d750f` (78711 bytes).
Tests, private cases, actual .env files, credentials and generated artifacts are
excluded. The [single revision ledger](../../transfers/versions.md#company_evidence_v6_grounding_r34_2026-11-05)
records exact prerequisites and paths. Next evidence revision: R35.

No sending, remote copy, live migration, deployment, model semantic acceptance,
latency acceptance or interactive-browser acceptance is established. Apply the
additive SQL upgrade after backup and live comparison, then rebuild/recreate the
shared backend consumers and frontend as documented. No source refresh,
re-embedding or index rebuild is required. Existing unrelated user edits and
historical R33 artifacts were preserved.

## CSV import documentation package

Prepared `csv-import-guide-r1-2026-11-05.zip` containing only the CSV import
guide and fictional sample at `handover/csv-import/`. ZIP integrity and exact
source bytes were verified. This is local-behavior documentation, with no code
or snapshot changes and no rebuild required. Extract locally and copy individual
files into remote Coder after comparison. Sending and installation remain
unconfirmed; details and hash are in the
[transfer ledger](../../transfers/versions.md#csv-import-handover-documentation-r1---prepared-november-5-2026).
