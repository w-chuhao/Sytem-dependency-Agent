# Context update — 2026-09-10

## Evidence-RAG evaluator R6 and R7

The current evidence-RAG evaluator transfer lineage is R5 -> R6 -> R7.
R6 provides the placeholder-only sample, `default-team` fallback, and returned
source/system reporting. R7 allows an answer case to omit `expectedSourceIds`
while retaining required answer-span assertions. R7 reports discovered source
and system IDs and excludes those discovery cases from source recall until a
reviewer records an expected source.

The user reports that the company-local benchmark tests and case-file workflow
are now prepared. The project is ready to begin V2 retrieval improvements from
a recorded baseline. No V2 metadata schema, migration, document lifecycle
filter, retrieval filter, ranking change, or reranker has been implemented in
this readiness update.

These are retrieval-only evaluator changes. They do not replay the complete
app workflow, including LangGraph routing, tool-query rewriting, session
context, graph resolution, or final answer synthesis. Compare the exact query,
scope, system filter, and limit when an app tool trace and an evaluator result
differ.

## Company-local dataset and reports

`evaluation_cases.json` is company-local and must never be transferred because
it contains internal uploaded-evidence identifiers and excerpts. The portable
sample is not a live dataset. Verify the file loaded inside the backend
container before interpreting a report; an old container image or an explicit
`EVIDENCE_RAG_EVALUATION_CASES` override can cause the runner to use an older
case file.

The evaluator writes a report only after it loads cases and completes retrieval.
The persistent destination is under the `evidence_uploads` volume. A temporary
`/tmp` report proves write permission but is not visible in the repository;
copy a completed report to the Git-ignored `backend/evaluation_reports/`
directory when a checkout-local comparison artifact is needed.

## Deployment status

The local snapshot and transfer archives are not evidence that R6 or R7 is
installed on the company machine. Compare the live checkout with each package,
run its preflight, preserve `.env`, TLS, credentials, and named volumes, then
rebuild the shared backend image and recreate `backend` and `memory-worker` as
documented by the transfer README.
