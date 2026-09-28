# Evidence RAG Evaluation Cases

`evaluation_cases.sample.json` is a checked-in placeholder-only starting point. Copy it to the company-local `evaluation_cases.json`, then replace every `<...>` value with IDs and excerpts from active uploaded evidence. Keep the filled file outside source transfers and Git.

Each case records the user question, the evidence expected to support it, and the
expected answer or abstention. This runner is deliberately **document-only**:
it retrieves one chunk (Rank 1), gives only that chunk to the configured text
model, and saves the generated answer beside it. It does not run graph,
dependency, memory, or other tools. Start with 75 to 150 direct-document,
identifier, follow-up, and insufficient-evidence cases.

Use `POST /api/evidence/search` with the question to find the real `sourceId` values.

For `answer` cases, `expectedAnswerSpans` are the short factual phrases that
must occur in the generated answer. Use a distinctive phrase such as `30
seconds`, not a whole evidence paragraph: the model may safely paraphrase the
source. Matching normalizes whitespace.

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
applied by the current document-only runner.

Do not treat `filters` as a retrieval constraint yet. In particular,
`documentType` and `status` in a case do not change the query: the service
always searches active sources and does not support document-type filtering.
Keep them empty until corresponding retrieval filters are implemented.

The evaluator intentionally makes one retrieval call only. If a case returns
zero results with `systemIds`, investigate source-to-system associations in a
separate search rather than adding a fallback result to this top-one comparison.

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

The live test calls the existing `EvidenceRetrievalService` through
`EvidenceService`, with `limit=1`, then calls the configured application text
model using that one chunk and an evidence-grounded answer prompt. It requires
the normal Postgres, embedding, and text-model configuration. Source IDs,
chunk IDs, and citations remain optional strict retrieval checks;
`expectedAnswerSpans` now validate the generated answer.

For repeatable before/after comparisons, set
`EVIDENCE_RAG_EVALUATION_REPORT` to a writable JSON path. The report records
top-one source recall, generated-answer span coverage, and the strict
zero-result-and-abstention accuracy for `insufficient_evidence` cases. This is
a document-only answer benchmark; it does not measure graph dependencies or
multi-document synthesis.

The live pytest output always prints a compact case-by-case report: each row
shows `PASS` or `FAIL`, source matching, the retrieved Rank 1 excerpt, and the
generated answer. For each missing expected answer phrase it also shows the
closest generated wording and a text-similarity score. The report summary
begins with `passedCases/totalCases` and the pass rate, so the same case file
can be compared after every retrieval or prompt change. When cases fail,
pytest emits only a short failure summary; it does not repeat the full JSON
report or captured provider logs that would otherwise bury the case-by-case
output.

## Inspect a result

The report records one `retrievedEvidence` entry—the Rank 1 chunk—and its
`generation` object. This is the most direct before/after comparison: read the
question, the exact retrieved text, then the generated answer. Keep the report
private because it contains internal evidence. The console prints the chunk as
a 500-character excerpt and the generated answer in full.

`retrievalDiagnostics` is the compact score view used for comparing ranking
behavior. `semanticScore` is the raw vector similarity, `lexicalScore` is the
text-match score, and `hybridScore` is the current combined rank score. A
hybrid score is relative to that query's candidate set, not a confidence
percentage. `candidateSources` identifies whether semantic search, lexical
search, or both nominated a chunk; `scoreMarginToNext` shows how far ahead a
result was from the next one; and `chunkType` distinguishes normal content from
a document profile.

The `generation` object is a real configured-model call. Its status is `ok` or
`failed`, and a failed model call fails the case rather than being hidden. It
uses no graph/dependency information, so do not use this report as proof of an
impact-analysis answer; evaluate that separately when graph behavior matters.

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
