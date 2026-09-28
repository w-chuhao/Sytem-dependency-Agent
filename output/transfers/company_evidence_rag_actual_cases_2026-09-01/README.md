# Company evidence-RAG actual-cases overlay — 2026-09-01

This additive overlay removes the obsolete template-file requirement from the evidence-RAG evaluator. It does not include `evaluation_cases.json`: that file is company-local because it contains IDs from active uploaded evidence.

Apply only after comparing the target files with the current company checkout.

1. Copy the `backend/` directory from this overlay to the company repository root.
2. Delete `backend/app/evaluation_test/evidence_rag/evaluation_cases.template.json` on the company checkout if it remains.
3. Retain the company's filled `backend/app/evaluation_test/evidence_rag/evaluation_cases.json` unchanged.
4. The existing test file no longer loads the template. It continues to run the company-local case file only when `RUN_EVIDENCE_RAG_EVALUATION=1`.

`expectedAnswerSpans` now compare case-insensitively with normalized whitespace, so a paragraph assertion can span line-wrap differences from extraction. Positive cases may use actual system IDs only when the active source has been confirmed with that same ID. A zero-result positive receives an unfiltered diagnostic that reports whether the expected source is available without the system filter and which system IDs it has. The case `filters` object remains informational only; it does not filter document type or status. An `insufficient_evidence` case still means retrieval must return no chunks; it is unsuitable for broadly scoped semantic-search negatives until the product has a relevance threshold or answer-level abstention evaluator.

Set `EVIDENCE_RAG_EVALUATION_REPORT` to a writable JSON path to retain each run's source recall at ten, answer-span coverage, negative accuracy, and case diagnostics for before/after comparison.

The pytest run also prints every case as `PASS` or `FAIL`, its source match,
and answer-span coverage. Each missing expected span includes the closest
retrieved evidence excerpt plus a text similarity score; the first summary
line is `passedCases/totalCases` with the pass rate.

On failure, pytest prints only a short benchmark summary and failed case-ID
preview. The full JSON remains available only when
`EVIDENCE_RAG_EVALUATION_REPORT` is set, avoiding terminal truncation.

The test is strict: any failed case returns exit status `1` after the report is
saved. This is the benchmark score, not a Compose failure. The report starts
in the persistent upload volume; copy it to `backend/evaluation_reports/` for
repository-local comparison. This overlay adds that directory to `.gitignore`
because reports contain internal identifiers and evidence excerpts.

This overlay changes Python source, its test entrypoint, and the root
`.gitignore`. It adds no dependencies, migrations, environment values, model
settings, credentials, certificate files, volumes, or uploaded evidence data.
