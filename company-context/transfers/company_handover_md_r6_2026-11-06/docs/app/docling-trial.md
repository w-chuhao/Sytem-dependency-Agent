# Docling conversion trial

For the current candidate's grouping, heading filtering and preparation-version
behavior, see [evidence content quality](evidence-content-quality.md).

For the company Linux/Coder host runtime under `/tmp`, use [temporary Docling setup and recovery](../../handover/setup-instructions/04-docling-installation-and-recovery.md). That runtime has its own authenticated manager, version and offline-model lifecycle; the container commands below describe the local stack.

Docling is the default converter for newly uploaded PDF, DOCX, PPTX, Markdown,
HTML, PNG, JPG, and JPEG documents. TXT keeps lightweight text normalization.
Event/metric CSV and JSON retain their structured validation and ingestion.
XLSX, legacy Office files, remote URL crawling, audio/video, and diagram
interpretation are outside this first trial.

## Start an existing installation

1. Apply `backend/migrations/20261008_docling_preparation.sql` to the same
   Postgres database used by the backend, with `psql -v ON_ERROR_STOP=1`.
   The upgrade adds preparation jobs, the preparing source state, and the
   general-document category. Fresh installations use the updated consolidated
   evidence schema; the incremental migration is also safe to apply afterward.
2. Build the application and start the stack:

   ```sh
   docker compose build backend frontend
   docker compose up -d
   docker compose logs --tail=100 evidence-worker docling
   ```

The CPU service is pinned to `quay.io/docling-project/docling-serve-cpu:v1.36.0`.
It is a substantial one-time image download. Models are bundled in its image
layers, shared across container recreations. Application branch rebuilds do not
rebuild Docling. Keep `evidence_uploads`: it holds originals and saved conversion
results. Routine upgrades do not require `--no-cache` or volume deletion.

The included service has no host port. To run the backend outside Compose, run
the same pinned Docling image with a local port mapping, then set
`DOCLING_URL=http://localhost:5001`. For an approved internal deployment, point
`DOCLING_URL` to that service and set `DOCLING_API_KEY` if required. Compose
sets the URL to its internal service; use a Compose override when connecting
its worker to a different service.

## User flow

Upload -> prepare document -> review systems and DOCX sections -> confirm ->
embed/index -> optionally draft and promote memory.

The preview request returns quickly with a preparation job. The UI polls until
conversion and classification finish, then shows the existing review screen.
Prepared sources remain unsearchable until confirmation and successful indexing.
General-document classification accommodates runbooks and other operational
material beyond incident reports and system profiles.

Preview, indexing, and memory drafting reuse one source-local conversion
artifact. Selected DOCX sections retain their identifiers and refer back to that
artifact. Citations retain PDF pages, PPTX slides when supplied by Docling,
headings, table numbers, and structured element provenance. Format conversion
does not imply reliable interpretation of charts or diagrams.

Existing sources and citations are retained. Uploading identical content reuses
the existing source, including sources indexed with the older native parsers.
This release does not automatically reindex existing evidence. Use new documents
or an isolated trial database/scope to compare converters without replacing
existing evidence.

## Configuration and failure behavior

- `EVIDENCE_CONVERSION_ENGINE=docling` is the default. `native` restores the
  existing PDF/DOCX/TXT upload path, with its original limitations and no OCR.
  Native mode advertises only those documents plus structured CSV/JSON.
- `DOCLING_VERSION=1.36.0` records the deployed converter version in artifacts.
  Keep this value aligned with the pinned service image when upgrading.
- `DOCLING_TIMEOUT_SECONDS=600` bounds each conversion request. The bundled
  service also limits conversion to 200 pages and 10 MB; the backend upload
  limit must remain consistent with the server limit.
- One evidence worker claims one job at a time. Docling uses one local conversion
  worker and two CPU threads. It is independent of the memory worker.
- Failed jobs retry up to their configured attempt limit. The UI sees queued
  retries and only a terminal failure when attempts are exhausted. Worker
  heartbeats allow abandoned jobs to be recovered after an hour.
- Partial conversions fail explicitly. There is no silent native-parser fallback
  while trialing Docling. After an error or polling interruption, uploading the
  file again either resumes the existing preparation or creates a fresh attempt.

For restricted native-only operation, set the engine to `native`, build the app,
and start only application services with
`docker compose up -d --no-deps backend memory-worker evidence-worker frontend`.
This avoids pulling or starting Docling. The `20261008_docling_preparation.sql` database migration is still needed.

## Verification

Focused tests cover the HTTP response contract, partial failures and timeouts,
table header retention, page/slide citations, scope isolation, artifact reuse,
DOCX section confirmation, explicit metadata, memory drafting, and bounded retries.

```sh
python -m pytest backend/tests/test_docling_conversion.py backend/tests/test_evidence_document_rag.py backend/tests/test_evidence_service.py backend/tests/test_memory_worker.py
```

Run `npm test` and `npm run build` from `frontend`. Before judging conversion
quality, upload representative clean PDFs, scanned PDFs, mixed text/scanned PDFs,
DOCX files with tables and sections, slides, Markdown/HTML, and image scans. Check
answer evidence and citations, including the table row/column relationships.
Record conversion time and container memory usage. The default pipeline performs
OCR and table extraction; it does not enable a vision-language model.
