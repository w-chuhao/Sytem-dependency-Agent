EVIDENCE RAG EVALUATION QUICK START

One uploaded document normally creates one evidence source. Therefore, use one
ID in expectedSourceIds for most answer cases. It is a list only to support a
future answer backed by multiple documents.

How to find a source ID
-----------------------
1. Upload the document through POST /api/evidence/uploads/preview.
2. Copy the sourceId field from the preview response.
3. Confirm the source and wait for its ingestion job to complete.
4. Optionally call POST /api/evidence/search with an example question. Every
   returned result includes the same sourceId plus its chunkId and citation.

Example search result:

{
  "sourceId": "2a5d0000-0000-0000-0000-000000000001",
  "chunkId": "8c910000-0000-0000-0000-000000000001",
  "citation": "payment-runbook.docx · Mitigation actions"
}

Initial case recommendation
---------------------------
For the first benchmark, record expectedSourceIds and expectedAnswerSpans.
expectedChunkIds and expectedCitations are optional stricter checks for
exact-passage ranking:

{
  "expectedSourceIds": ["2a5d0000-0000-0000-0000-000000000001"],
  "expectedChunkIds": [],
  "expectedAnswerSpans": ["Increase retry timeout to 30 seconds."]
}

Set systemIds to an empty list unless the uploaded source is associated with a
real system ID. The current evidence-only evaluator records filters and
conversation context but does not apply them yet.
