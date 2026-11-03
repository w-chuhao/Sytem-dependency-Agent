# Document Conversion

## Current State

The backend performs evidence extraction in-process without external model
downloads. `python-docx` extracts paragraphs and native DOCX table cells;
`pypdf` extracts text from text-based PDFs while preserving page citations.

This supports the existing evidence-ingestion, chunking, retrieval, and memory
promotion flow in restricted environments. It does not support OCR for scanned
documents or reliable visual table reconstruction from PDFs.

## Future Extension

If model-based layout or PDF-table extraction is required later, introduce an
explicit backend-owned conversion client for an approved internal service or
versioned offline model bundle. Keep that integration private to backend
networks, validated, tested, and independent of browser code.
