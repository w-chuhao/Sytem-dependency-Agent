# Document Conversion

## Current Docling Trial

Docling Serve is the primary backend-owned converter for PDF, DOCX, PPTX,
Markdown, uploaded HTML, and PNG/JPEG documents. It runs in a separate pinned
CPU container; browser code calls the application API only. TXT and structured
event/metric CSV/JSON retain lightweight native handling. See
[the trial guide](../app/docling-trial.md) for deployment and validation.

Preview preparation runs as a durable Postgres job. Conversion artifacts record
source scope/checksum, converter version, normalization/chunk configuration,
and element provenance. Indexing, selected DOCX sections, and memory drafts
reuse the saved content. Preparation does not make evidence searchable or
promote it to memory; user confirmation remains required before indexing.

## Boundaries And Further Evaluation

The evidence worker runs separately from memory ingestion, with one claimed job
at a time, bounded conversion requests, retries, and abandoned-job recovery.
Partial conversions fail explicitly during the trial. Existing evidence is not
automatically reindexed. XLSX needs sheet/table provenance and suitable chunking
before being enabled.

Docling is one stage in the ingestion pipeline, not the owner of ingestion,
retrieval, embeddings, or memory:

```text
uploaded source
  -> type and size validation
  -> Postgres preparation job and Docling conversion
  -> normalized Silver elements with page/section/table provenance
  -> saved conversion artifact and reviewable preview
  -> explicit confirmation
  -> source-aware Gold chunks, summaries, and embeddings
  -> authoritative Postgres records and current OpenSearch evidence indexing
```

`EVIDENCE_CONVERSION_ENGINE=native` retains the tested `python-docx`/`pypdf`
path for restricted deployments, with no OCR. These libraries also preserve
explicit Office/PDF properties during Docling preparation without repeating
document text extraction. The trial does not silently switch parsers on failure.

Do not assume Docling improves every document. Before making it the default for
a document class, compare it with native extraction on representative sources
using OCR coverage, reading order, table fidelity, answer-span coverage,
citation precision, latency, peak memory, and failure rate. Keep conversion
asynchronous, concurrency-limited, retryable by job or failed unit, and isolated
from interactive API latency.
