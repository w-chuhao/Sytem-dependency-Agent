# November 17: focused retrieval evaluator v23

## Authority and scope

Implemented the user's approved retrieval-only plan in the top-level local
backend and company source candidate. The live Coder checkout/services were
not accessed. The existing root AGENTS.md working-tree edit was preserved.
No transfer ZIP, transfer revision, deployment, data change or model call was made.

## Changes

- Local evaluator now constructs the same lightweight repository/embedding/
  retrieval adapter pattern as the company candidate, preserving local versus
  company provider implementations. No production ranking/model client changed.
- Report v23 defaults to detailed output. The runner makes one top-ten search
  and expands three distinct retrieved anchors with the production context
  service, window=1. Anchors=0 disables expansion; explicit VERBOSE=0 stays compact.
- Initial retrieval metrics remain separate from expanded cited-child coverage.
  Parent payloads/matches are diagnostic, not answer credit. Trace steps retain
  original ranks, identities, scope, latency, citations and truncation.
- Context errors preserve initial scores and continue later steps/cases; partial
  expansion scores are excluded from expanded averages and cause a nonzero exit.
- Run provenance whitelists non-secret settings and includes a case-file SHA256.
  The focused AI_JUDGE=0 path invokes no judge, text client, agent or memory search.
  Query embeddings and configured reranking remain permitted; legacy judging is
  still separately opt-in.

Production paths changed are confined to `backend/app/evaluation_test/evidence_rag/`
in each source tree: `runner.py`, `cases.py`, new `expansion.py` and
`report_context.py`; the local tree also adds `retrieval.py`, matching the existing
company adapter pattern. Focused tests were added and existing schema/default
contracts updated. Evaluator guides, the AI evaluation chapter, operator quality
guide, local interview explanation, snapshot README and maintained company
references were updated. The context expansion guide includes explicit live
anchors=0 versus anchors=3 comparison commands.

## Verification

Using the existing `.venv/Scripts/python.exe`, with pytest cache disabled:

- Local evaluator/metrics/compact/AI-judge/judge-client/context-expansion and
  V4 retrieval suites: **151 passed, 2 skipped**.
- Company equivalents plus company adapter suite, run from the company snapshot
  root with isolated imports: **157 passed, 2 skipped**.
- Skips cover the absent private case file and explicitly opt-in live retrieval.
- New tests cover bounded distinct anchors, continued expansion after initial
  hits, cited-child gains, parent-only facts, duplicate overlap, no cross-passage
  phrase joining, truncation, empty/negative/disabled cases, scope/parent SQL
  boundaries, failures/denominators, CLI exits, metadata and lightweight clients.

These are offline tests with controlled dependencies. They establish no live
corpus freshness, deployed-source match, provider compatibility or quality gain.
Private cases/reports were not read or copied into source or delivery artifacts.

## Pending live checks

Compare/install matching evaluator files in Coder, then explicitly opt into the
two-run recipe in `backend/app/evaluation_test/evidence_rag/context-evaluation.md`.
Hold corpus, private cases, scope and ranking settings constant. Inspect actual
backend/reranker diagnostics and context errors before comparing baseline and
expanded coverage. No re-ingestion, refresh, migration or index rebuild is
required merely to run this evaluator. No sending/deployment status changed.

## Later request: prepare the company transfer

The user explicitly requested a ZIP after evaluator implementation. Reviewed the
single ledger, frozen evidence R4-R32 history, R25-R28 evaluator evolution,
October 22 session and available R38 package instructions. The next common
evidence-family revision is R39, not evaluator R29 (already used for content
quality). R39 is additive/non-cumulative over evaluator R25-R28 and the R32
retrieval baseline with its documented earlier prerequisites. Existing V5 and
R37/R38 app changes are preserved and not bundled.

Prepared `company_evidence_rag_context_evaluator_r39_2026-11-17.zip` and matching
loose pending directory under `company-context/transfers/`. It contains five
Python modules and two evaluator guides at exact destination paths, plus a root
local-only README. Unchanged retrieval.py is the sole tightly coupled earlier
Python file, required by the runner's company factory. Tests/private cases,
reports, configuration/model clients, JSON files and extra tooling are excluded.

Re-ran company suites: **157 passed, 2 skipped**. Verified syntax, archive CRC,
exact eight-member inventory, exclusions and LF-normalized source agreement.
ZIP size: **24,031 bytes**. SHA-256:
`aa91815ff17d9142acb56c6bde0ee8058aa54fa6f0c4bd5db50095a13fe3e6e5`.
The exact production paths, prerequisites, snapshot provenance and verified
reference HEAD are in the single revision ledger. No exact candidate commit/tag
exists; changes remain uncommitted. Previous packages were retained.

Company app/requirements and packaged files were scanned for prohibited
provider-specific symbols/dependencies; no active matches were found. Reviewed
the Coder environment/storage guidance; no environment guide change was needed.
Handoff commands retain company build configuration, rebuild the shared backend
and recreate all verified backend-image consumers, preserving volumes. The
README requires local extraction and manual individual-file comparison/copy in
remote Coder. No ZIP upload/remote extraction, model calls, live source writes,
rebuild or deployment was performed. Prepared does not establish sent/deployed.

## Later request: dedicated evaluator handover and explained shortcuts

The user requested a detailed handover guide for comprehensive/non-comprehensive
operation, flow and scoring, an explained shortcut sheet, and a ZIP containing
only changed/affected files at the proper destination paths. General evaluator
coverage already existed; the new guide supplies a dedicated operator walkthrough.
Comprehensive means detailed output and non-comprehensive means compact output;
context expansion is documented as an independent setting, not a report mode.

Added handover/quality/document-retrieval-evaluator.md. It covers private case
preparation, prerequisites, detailed/compact/search-only commands, report storage
and reading, scope/path overrides, fixed retrieval/expansion flow, exact fields,
metrics/denominators, parent-only diagnostics, errors and acceptance limits.
Updated handover/shortcut-command.md with both report modes, search-only baseline,
report reading, refresh dry-run and concise explanations of the existing commands.
Updated the handbook README, general testing chapter and reference glossary;
kept existing heading anchors and company-specific links. Local/company copies
are synchronized. No app code, runtime setting, private case or report changed.

Prepared handbook **R10**, additive/non-cumulative over R9/equivalent handbook,
not evidence R40. Runtime commands require separate evidence R39/equivalent v23
source and its existing baseline; copying Markdown installs no runtime code.
Artifact: company_handover_evaluator_docs_r10_2026-11-17.zip, **23,891 bytes**,
SHA-256 `c7f87bd8bcf3f069acd62358bd5c832564d1ff658e46faf43304741147b12a00`.
Six members: five destination Markdown pages plus root transport README. No
application source, tests, JSON files, secrets, private cases/reports or helpers
are packaged. Earlier R9 and R39 packages remain unchanged and retained.

Verification: **186 relative file/heading links** across local/company destination
pages resolve; **38 shell blocks** pass bash syntax checks. Illustrative JSON
was parsed, report/CLI claims checked against current source, company-specific
paths preserved, and exact ZIP inventory/CRC/LF-normalized source agreement
verified. No application tests or builds were rerun for prose-only changes.
Reviewed environment guidance; no environment chapter update was needed.
Commands were not executed against Coder or providers. No rebuild, restart,
refresh, migration or data operation is required merely to copy these docs.
Sending/live file comparison/copy and operator acceptance remain unverified.

## Later request: concise current-system guides and report directory

User requested the command that prints the full test, saved reports under
/app/data/evaluation-reports/, shorter handover/shortcut usage with variable
meanings, and removal of feature-release/change references from handed-over
documentation. Full output uses VERBOSE=1 and REPORT empty; summarised output
uses VERBOSE=0 and REPORT empty. Setting REPORT saves JSON silently instead.

Rewrote the evaluator operator guide and shortcut sheet around those commands.
Updated maintained local/company product documentation to current behavior,
removed obsolete feature rollback narratives, and replaced stale company-only
handbook history pages with links to current owners. A neutral ranking page
was added; the old filename is a small link page so no manual deletion is needed.
Actual model names, API contracts, index names, rubric identifiers and image tags
were preserved. Frozen context/raw/archive records and the single ledger retain
necessary historical evidence. Local interview explanations were updated but
remain outside the intentionally interview-free company snapshot/transfer.

The inspected Dockerfile owns /app/data for appuser. The evaluator already
creates report parent directories, so the requested path needs no application
or image change. It is outside the named upload volume; guides state to export
reports before container recreation when retention is needed. No persistent
mount was silently introduced. Environment storage guidance was updated.

Validation: 55 affected local/company pages, **521 relative links** and **65 shell
blocks** passed. The actual formatter was exercised with offline search/context
doubles using the documented full/summary command settings, confirming full
passage text versus short outcomes without any live/model/database call.
No app code changed and application suites/builds were not rerun for prose.

Prepared handbook **R11**, Markdown-only, additive/non-cumulative on R10/R9 or
equivalent handbook. Evaluator runtime R39/equivalent remains separate. Artifact:
company_handover_current_docs_r11_2026-11-17.zip, **67,188 bytes**, SHA-256
`9eeed124ff27e494a30cfb9540a44b3e1fd924dc5490c37171a0c1db062a5291`.
29 members: 28 affected company Markdown destinations plus root local-only
instructions. Source/staging/archive LF-normalized bytes, inventory/CRC and
no-code/tests/JSON/private-file exclusions were verified. Earlier pending R9,
R10 and R39 artifacts remain unchanged. Revision/source details are in the
single ledger. No live source copy, rebuild, restart, migration, refresh or data
operation was performed; prepared is not confirmed sent/deployed.

## Later correction: write reports directly into the Coder checkout

User clarified the destination is the workspace folder shown in the screenshot,
not container storage. REPORT=- now emits clean JSON; stdout is captured before
redirecting Python diagnostic prints to stderr. Streaming never calls write_report
and rejects enabled judging before constructing clients, so no report/sidecar
is created inside Docker. Host mkdir && exec > workspace-file creates the requested
folder/file in one command. Empty REPORT/readable and explicit-path modes remain
compatible. Both .gitignore files now exclude backend/app/data/evaluation-reports/.

Local/company source, tests, technical guides, handover/shortcuts and testing
links are synchronized. Tests: local **155 passed, 2 skipped**; company **161
passed, 2 skipped**. 40 links/24 shell blocks pass. No live calls/deployment.
R40 additive transfer contains seven destinations plus handoff README; tests
are excluded. Artifact company_evidence_rag_workspace_output_r40_2026-11-17.zip; 24854 bytes;
SHA-256 `b58d5a3d5d32a910653990fa310e43440dbca5d2408356bad2f017be76b9c2b6`. Earlier packages retained unchanged. Prepared is not sent or
deployed. Runtime update needs backend-image rebuild/recreation; no model,
settings, database, volume, migration, refresh or reindex change was made.

## Annotated CSV teaching sample R2

Prepared the user-requested two-file CSV transfer after reviewing CSV guide R1,
its retained ZIP and the company importer. Local/company importer implementation
and field-helper hashes match. Company handover CSV/guide are synchronized with
row explanations, two empty rows and 13 bad examples, retaining the company guide
introduction. No runtime source, settings or environment changes were needed.

CSV guide R2 is cumulative for R1's two-file scope; no earlier documentation ZIP
is required. Its exact members are handover/csv-import/README.md and
handover/csv-import/sample-dependencies.csv. No tests/helpers/manifests/JSON or
private files are shipped. R1 and other pending transfers remain unchanged.

Company-source importer verified offline using in-memory graph doubles: first
four rows create five systems/three edges; all 13 bad examples report issues;
the full file writes nothing. Empty rows and seven-column shape were checked.
An initial check expected empty physical lines; spreadsheet-saved empty records
contain seven blank cells instead. Validation was corrected to check empty
cells, matching actual importer behavior. No application change was made.
ZIP CRC, exact inventory and snapshot/staging/archive byte equality passed.

Artifact csv-import-guide-r2-2026-11-17.zip: 8052 bytes; SHA-256
25c70c21ed554b1f8abb4731b65d132ff996acdd3878be2a97c0a76d034c4869.
Unzip locally outside a checkout; compare and copy/paste individual files into
remote Coder at preserved paths, merging conflicts. No rebuild required. Delete
the bad-example separator and all rows below before applying the CSV. Prepared
is separate from sent or deployed; live copying and sending are unverified.

## November 17: cleaner evaluator report

Local and company candidates now share a concise overall summary in full/compact
modes. Full cases show cutoff metrics then text/source/chunk IDs, with additional
cited children deduplicated separately. Existing search and expansion scoring
remain separate. Optional reviewed Recall/binary NDCG require complete positive
references and explicit returned-prefix labels; missing labels remain null.
No generated-answer metrics or additional model calls. Schema identifier 24.

Company snapshot and coupled operator guides are synchronized. Local tests:
173 passed, 2 skipped; company: 179 passed, 2 skipped. Private/live checks skipped.
R41 is a narrow overlay on R39/R40; backend rebuild after manual file copy.
Prepared only; live copy, sending, deployment and corpus quality unverified.

Artifact `company_evidence_rag_clean_report_r41_2026-11-17.zip`: 24341 bytes; SHA-256 `64952ed564466a15d9b5129b5996fee2acb56786a02ca0ef660b1dcf34f3ef8d`.
Earlier pending artifacts retained; exact scope and prerequisites in the ledger.
