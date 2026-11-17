# Current handover and evaluator documentation

Narrow Markdown-only handoff: simplify evaluator usage, use
/app/data/evaluation-reports/ for saved reports, and describe the handed-over
system without feature-release history. The installed guides show which command
prints the full test and which prints the summarised test, plus variable meanings.
The archive contains only the affected company documentation and this README.

## Copy files

Unzip locally into a new folder outside project checkouts. Keep this root README
and the ZIP local. In remote Coder, compare each listed destination with the live
file and merge newer/conflicting edits, then copy/paste the individual files at
their preserved relative paths. Do not upload/extract the ZIP into the checkout.

Copying Markdown requires no rebuild, restart, migration, reindex or refresh.
Application code/configuration is not included. Preserve private settings,
company build files, model routes, TLS/Nexus and all data/volumes.

## Administrative prerequisites

This is handbook R11, additive/non-cumulative over the existing R10/R9 or
equivalent handbook. R9 incorporates earlier R1-R8 documentation; only changed
pages are included here. The commands use the existing evidence R39/equivalent
evaluator and its R25-R28/R32 application baseline; no runtime revision is
installed by copying these docs. Existing pending R9/R10/R39 artifacts remain
separate and unchanged. Release tracking belongs in the local transfer ledger,
not in the destination operator guides.

The new ranking page has a neutral filename. The previous ranking-page path
remains a small link page for bookmarks; no manual file deletion is needed.
Other old handover entry points now route to their current owner chapters.

## Destination paths

- `backend/app/evaluation_test/evidence_rag/README.md`
- `backend/app/evaluation_test/evidence_rag/context-evaluation.md`
- `docs/ai-agent-architecture.md`
- `docs/ai/claim-grounding.md`
- `docs/ai/conversational-retrieval.md`
- `docs/ai/retrieval-evaluation.md`
- `docs/app/document-review.md`
- `docs/app/opensearch-trial.md`
- `docs/app/parent-child-chunks.md`
- `docs/app/rag-v4-retrieval.md`
- `docs/app/retrieval-ranking.md`
- `docs/future-rag-improvements.md`
- `docs/index.md`
- `docs/rag/plan-b/implementation-sequence.md`
- `handover/ai/investigation-workflow.md`
- `handover/architecture/product-and-status.md`
- `handover/code-changes.md`
- `handover/company/source-and-revisions.md`
- `handover/data/rag-and-opensearch.md`
- `handover/development/backend.md`
- `handover/quality/document-retrieval-evaluator.md`
- `handover/quality/testing-and-search-evaluation.md`
- `handover/quality/verification-and-evaluation.md`
- `handover/reference/glossary-and-source-map.md`
- `handover/setup-instructions/04-temporary-docling.md`
- `handover/setup-instructions/06-testing-and-first-use.md`
- `handover/setup-instructions/09-setup-history.md`
- `handover/shortcut-command.md`

## Usage

Open handover/shortcut-command.md. VERBOSE=1 with REPORT empty prints the full
report; VERBOSE=0 with REPORT empty prints the summary. Set REPORT to
/app/data/evaluation-reports/retrieval-full.json to save full JSON instead of
printing it. The command to print a saved report is also provided. This directory
is inside the backend container, outside the upload volume; copy reports out
before container recreation if you need to retain them.

Both documented modes set AI_JUDGE=0. Query embeddings and any configured
retrieval reranker remain allowed; no agent or answer-generation workflow runs.
No operator command was executed against Coder as part of this handoff.

## Verification and status

Validated 55 updated local/company pages, 521 relative file/heading links and
65 shell blocks (bash syntax only). The documented full/summary command settings
were exercised against the real report formatter with offline retrieval/context
doubles. All packaged files match the company snapshot after LF normalization;
archive scope/CRC and Markdown-only exclusions were checked. No app code changed,
so application suites/builds were not rerun. No tests, private cases/reports,
credentials, JSON files, application code or extra helpers are shipped.

Prepared only; sending, live comparison/copy and operator acceptance remain
unverified. Prior packages were retained, not regenerated or removed.
