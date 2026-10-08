# Document Conversion

## Current State

The backend performs evidence extraction in-process without external model
downloads. `python-docx` extracts paragraphs and native DOCX table cells;
`pypdf` extracts text from text-based PDFs while preserving page citations.

This supports the existing evidence-ingestion, chunking, retrieval, and memory
promotion flow in restricted environments. It does not support OCR for scanned
documents or reliable visual table reconstruction from PDFs.

## Future Extension

Use Docling as the preferred future conversion candidate for scanned,
layout-sensitive, table-heavy, or otherwise complex documents. Keep it behind a
backend-owned conversion interface so the application can use either a pinned
in-process/offline bundle or an approved internally hosted Docling Serve
deployment. Browser code must never call Docling directly.

Docling is one stage in the ingestion pipeline, not the owner of ingestion,
retrieval, embeddings, or memory:

```text
uploaded source
  -> malware, type, size, scope, and authorization checks
  -> native parser or Docling conversion
  -> normalized Silver elements with page/section/table provenance
  -> source-aware Gold chunks, summaries, and embeddings
  -> Postgres/pgvector or future OpenSearch indexing
```

Retain `python-docx` and `pypdf` as a lightweight fallback for clean text
documents and restricted deployments. Store conversion engine, version,
configuration, status, warnings, element counts, and timings so a source can be
reprocessed and compared without losing its identity.

Do not assume Docling improves every document. Before making it the default for
a document class, compare it with native extraction on representative sources
using OCR coverage, reading order, table fidelity, answer-span coverage,
citation precision, latency, peak memory, and failure rate. Keep conversion
asynchronous, concurrency-limited, retryable by job or failed unit, and isolated
from interactive API latency.
