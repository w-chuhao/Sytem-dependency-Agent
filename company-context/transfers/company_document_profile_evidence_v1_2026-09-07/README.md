# Document-profile evidence RAG v1 — company overlay

Date: 2026-09-07  
Scope: additive evidence-ingestion and retrieval improvement only.

## What this changes

This overlay adds a small, citeable `document_profile` chunk for each newly
ingested TXT, DOCX, or PDF source. The profile records only explicit document
metadata:

- DOCX: document title/author/subject properties, a visible heading title, and
  labelled content such as `Owner:`, `Prepared by:`, `Version:`, and
  `Effective date:`.
- PDF: PDF document properties plus explicitly labelled text.
- TXT: explicitly labelled text.

It also adds a bounded retrieval preference for profile chunks when the user
asks a metadata question such as document owner, author, preparer, version, or
effective date. Answering remains AI-led: this only makes the relevant
evidence easier for the existing evidence-search tool to retrieve and cite.

The implementation does not infer an owner from a filename, upload record, or
unlabelled prose. When an owner/preparer is absent from the document, the
correct answer remains that the uploaded evidence does not establish it.

## Included files

- `backend/app/services/evidence/document_processor.py`
- `backend/app/services/evidence/retrieval.py`

No AI client, config, `.env`, certificate, Compose, migration, test file, or
volume definition is included.

## Apply safely on the company machine

1. Compare these two files with the live company checkout before copying. This
   archive is based on the 2026-09-01 company snapshot plus the local v1 RAG
   change; it is not proof that the running checkout has no newer changes.
2. Copy only the two included files, preserving the live provider-neutral AI
   client, settings, TLS/Nexus configuration, and named volumes.
3. Rebuild the shared backend image and recreate both consumers:

   ```powershell
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

4. Verify the container source:

   ```powershell
   docker compose exec backend sh -lc 'grep -n "document_profile" /app/app/services/evidence/document_processor.py /app/app/services/evidence/retrieval.py'
   ```

## Re-ingestion requirement

Profile chunks are generated only when a source is processed after this code is
deployed. Existing evidence records do not change automatically. Use the
application's supported re-ingestion/reindex path for the maintenance-plan
source, then ask the owner question again and inspect the returned evidence
reference/chunk.

The current upload flow may reuse a source when the byte checksum is unchanged.
Do not delete database rows, named volumes, or uploaded files to work around
that behavior. If there is no supported safe reindex action, add one as a
separate controlled change before retesting.

## Expected result

For a document that explicitly contains, for example, `Owner: Platform
Operations`, an owner question should retrieve the `Document profile` chunk and
allow the final response to state that value with a document citation. A file
that contains no explicit owner/preparer must still result in an evidence-based
"not established by this document" answer.
