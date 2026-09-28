# Evidence RAG Evaluation Cases

`evaluation_cases.sample.json` is a checked-in placeholder-only starting point. Copy it to the company-local `evaluation_cases.json`, then replace every `<...>` value with IDs and excerpts from active uploaded evidence. Keep the filled file outside source transfers and Git.

Each case records the user question, the evidence expected to support it, and the expected answer or abstention. Start with 75 to 150 cases. Include a meaningful mix of direct document questions, exact identifiers, follow-up questions, graph-plus-document questions, and questions that should return insufficient evidence.

Use `POST /api/evidence/search` with the question to find the real `sourceId` values.

For `answer` cases, `expectedAnswerSpans` are excerpts that occur in the expected evidence chunks. They are retrieval assertions, not the complete response that the assistant must produce. A value may be a paragraph; matching normalizes whitespace, although two to four distinctive sentences are usually less brittle.

For `insufficient_evidence` cases, leave `expectedSourceIds`, `expectedChunkIds`, and `expectedAnswerSpans` empty. These cases measure whether the system avoids confident but unrelated answers.

## Find the source ID

Usually, one uploaded document is one evidence source, so most cases need one
value in `expectedSourceIds`. The field is a list only because a future
multi-document answer can expect more than one source.

The simplest way to get the ID is from the upload-preview response. After
uploading a document through `POST /api/evidence/uploads/preview`, copy its
`sourceId` value:

```json
{
  "sourceId": "2a5d0000-0000-0000-0000-000000000001",
  "status": "draft"
}
```

After the source is confirmed and processed, you can also search it through
`POST /api/evidence/search`. Every returned result includes the same source ID:

```json
{
  "sourceId": "2a5d0000-0000-0000-0000-000000000001",
  "chunkId": "8c910000-0000-0000-0000-000000000001",
  "citation": "payment-runbook.docx · Mitigation actions"
}
```

`expectedSourceIds` is optional for answer cases. Start with `[]` when you do
not yet know which source should win; the report records the top-ten
`returnedSourceIds` and `returnedSystemIds`, which you can review and then add
back as a strict source assertion. `expectedAnswerSpans` remains required for
answer cases. Keep `expectedChunkIds` and `expectedCitations` empty unless you
specifically need to measure exact-passage ranking; those values can change
after a document is re-chunked or re-indexed.

`systemIds` is passed to the current retrieval service as an optional filter.
Leave it as `[]` to search all active evidence. Retrieved results still report
their confirmed `systemIds` in the evaluation JSON as `returnedSystemIds`.
`filters`, `conversationHistory`, and
`standaloneRetrievalQuery` are recorded for future evaluation work but are not
applied by the current evidence-only runner.

Do not treat `filters` as a retrieval constraint yet. In particular,
`documentType` and `status` in a case do not change the query: the service
always searches active sources and does not support document-type filtering.
Keep them empty until corresponding retrieval filters are implemented.

If a positive case returns zero results with `systemIds`, the evaluator runs
one unfiltered diagnostic query. When it finds the expected source there, the
failure reports the source's actual associated system IDs. Correct the source
association, or use an empty `systemIds` list when the benchmark is intended
to measure document retrieval rather than the source-to-system filter.

## Run it

The contract check is safe and does not call Postgres or an embedding provider:

```powershell
pytest backend/tests/test_evidence_rag_evaluation.py -q
```

After filling in `evaluation_cases.json`, run the live retrieval evaluation explicitly:

```powershell
$env:RUN_EVIDENCE_RAG_EVALUATION = "1"
pytest backend/tests/test_evidence_rag_evaluation.py -q -rA
```

The runner defaults to the existing `default-team` evidence scope. Set
`EVIDENCE_RAG_EVALUATION_SCOPE` only when evaluating a different scope; case
files do not need a `scopeId` field.

Inside a Docker/Podman backend container, the application package is rooted at
`/app`; run the same test as `python -m pytest tests/test_evidence_rag_evaluation.py -q -rA`.

The live test calls the existing `EvidenceRetrievalService` through `EvidenceService`, so it requires the normal Postgres and embedding configuration. It verifies document retrieval using expected source IDs and answer spans; chunk IDs and citations are optional stricter checks. `expectedGraphAssertions` remain a future full workflow test and are not treated as proof of current graph impact by this runner.

For repeatable before/after comparisons, set
`EVIDENCE_RAG_EVALUATION_REPORT` to a writable JSON path. The report records
case results plus source recall at ten, answer-span coverage, and the strict
zero-result accuracy for `insufficient_evidence` cases. This is a
retrieval-only benchmark: broad semantic-search negatives usually return some
chunks, so they do not test answer abstention. Test model abstention separately
through the full graph-chat/RAG workflow.

The live pytest output always prints a compact case-by-case report: each row
shows `PASS` or `FAIL`, source matching, and matched answer spans. For each
missing span it also shows the closest retrieved evidence excerpt and a text
similarity score. The report summary begins with `passedCases/totalCases` and
the pass rate, so the same case file can be compared after every retrieval
change without requiring chunk IDs or citations. When cases fail, pytest emits
only a short failure summary; it does not repeat the full JSON report or the
captured embedding logs that would otherwise bury the case-by-case output.

## Inspect a result

The report has two intentionally different views of retrieval. `retrievedEvidence`
is the audit view: it preserves the exact returned chunk text, in rank order,
with the source, citation, section, page/table metadata, and scores. Keep this
report private because it contains internal evidence. The console prints the
same ranked chunks as 500-character excerpts so before/after runs stay readable.

`retrievalDiagnostics` is the compact score view used for comparing ranking
behavior. `semanticScore` is the raw vector similarity, `lexicalScore` is the
text-match score, and `hybridScore` is the current combined rank score. A
hybrid score is relative to that query's candidate set, not a confidence
percentage. `candidateSources` identifies whether semantic search, lexical
search, or both nominated a chunk; `scoreMarginToNext` shows how far ahead a
result was from the next one; and `chunkType` distinguishes normal content from
a document profile.

This runner does **not** generate an assistant answer. Every result therefore
contains `generation.status: "not_run"`; it is an honest marker, not a failed
generation. Use this report to compare ingestion and retrieval. A separate
end-to-end graph-chat evaluation is needed to compare the final generated
answers, citations, and abstentions.

Only cases with non-empty `expectedSourceIds` count toward source recall at
ten. A row marked `source=not-asserted` still passes when its answer spans are
retrieved, and exposes the returned IDs for later review.

The live benchmark is strict: any failed case makes pytest return exit status
`1`, even when the report was written successfully. This is a benchmark score,
not a Docker or embedding-provider crash. The configured report path is inside
the persistent `evidence_uploads` volume, not the Git working tree. To retain
an ignored repository copy after a run, use:

```bash
mkdir -p backend/evaluation_reports
docker compose exec backend cat /app/data/evidence_uploads/evaluation-reports/aps-baseline.json > backend/evaluation_reports/aps-baseline.json
```

`/backend/evaluation_reports/` is ignored by the repository because reports
contain internal evidence IDs and retrieved text excerpts.
