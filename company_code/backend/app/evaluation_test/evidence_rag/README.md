# Evidence RAG Evaluation Cases

`evaluation_cases.template.json` is a fill-in template for the first evidence-RAG benchmark. Copy it to a local file such as `evaluation_cases.json`, replace every value wrapped in angle brackets, and add cases from your own uploaded evidence.

Each case records the user question, the evidence expected to support it, and the expected answer or abstention. Start with 75 to 150 cases. Include a meaningful mix of direct document questions, exact identifiers, follow-up questions, graph-plus-document questions, and questions that should return insufficient evidence.

Use `POST /api/evidence/search` with the question and source scope to find the real `sourceId` values. Do not use the template's placeholder IDs in a benchmark run.

For `answer` cases, `expectedAnswerSpans` should be short excerpts that occur in the expected evidence chunks. They are evaluation assertions, not the complete response that the assistant must produce.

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

Copy only `sourceId` into `expectedSourceIds` for the initial benchmark. The
minimum fields for an answer case are `expectedSourceIds` and
`expectedAnswerSpans`. Keep `expectedChunkIds` and `expectedCitations` empty
unless you specifically need to measure exact-passage ranking; those values can
change after a document is re-chunked or re-indexed.

`systemIds` is passed to the current retrieval service as an optional filter.
Use a real system ID only when the document has been associated with that
system; otherwise use an empty list. `filters`, `conversationHistory`, and
`standaloneRetrievalQuery` are recorded for future evaluation work but are not
applied by the current evidence-only runner.

## Run it

The contract check is safe and does not call Postgres or an embedding provider:

```powershell
pytest backend/tests/test_evidence_rag_evaluation.py -q
```

After filling in `evaluation_cases.json`, run the live retrieval evaluation explicitly:

```powershell
$env:RUN_EVIDENCE_RAG_EVALUATION = "1"
$env:EVIDENCE_RAG_EVALUATION_SCOPE = "default-team"
pytest backend/tests/test_evidence_rag_evaluation.py -q -rA
```

Inside a Docker/Podman backend container, the application package is rooted at
`/app`; run the same test as `python -m pytest tests/test_evidence_rag_evaluation.py -q -rA`.

The live test calls the existing `EvidenceRetrievalService` through `EvidenceService`, so it requires the normal Postgres and embedding configuration. It verifies document retrieval using expected source IDs and answer spans; chunk IDs and citations are optional stricter checks. `expectedGraphAssertions` remain a future full workflow test and are not treated as proof of current graph impact by this runner.
