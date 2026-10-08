# Ingestion And Enrichment


The platform should eventually use a simple data lifecycle for searchable
operational evidence:

```text
Bronze/raw
  original uploaded/imported source
Silver/extracted
  native-parser or Docling elements, text, tables, metadata, source references,
  page/section/table provenance, normalized system IDs
Gold/enriched
  chunks, embeddings, summaries, labels, search records
```

Initial source types can be text-first: runbooks, incident reports, tickets,
deployment notes, and investigation summaries. OCR and figure captioning should
be added only when source documents actually require image or PDF layout
understanding.

Use native extraction for clean text-based PDF and DOCX sources when it meets
the evaluation baseline. Route scanned, layout-sensitive, or table-heavy
sources through the future backend-owned Docling adapter when it is available.
Both paths must produce the same application-owned Silver contract so chunking,
embedding, indexing, citations, and review do not depend on one converter.

When a source mentions both a system's purpose and its maintenance work, keep
the original source and its chunks as the cited evidence. A later enrichment
step may propose separate, reviewable structured facts such as a
`system_profile` fact (what the system does) and a `maintenance_plan` fact
(planned work). It must retain the source ID and chunk citation for each fact;
the model must not silently update the system catalogue from an uncited guess.

Long documents should be split before indexing when they risk exceeding token
or indexing limits. Chunking should be source-specific:

- short chunks for focused question answering and low-noise citations
- longer chunks for preserving context in policy, runbook, or incident
  narrative documents
- overlap to reduce answer spans being split across chunk boundaries

LLM enrichment should run asynchronously and with concurrency limits. If a
future worker needs to caption many diagrams or summarize many sections, use a
bounded semaphore or queue worker settings to limit concurrent model calls,
avoid provider rate-limit spikes, and keep job progress observable.

The same lifecycle applies to the no-OpenSearch Plan B. The Gold records are
stored in Postgres as `rag_sources`, `rag_chunks`, long-term memories, or
investigation summaries, with Postgres full-text indexes and backend-generated
`pgvector` embeddings. The backend should track ingestion job stages and
partial failures so failed chunks or summaries can be retried without
reprocessing the entire source.

The same bounded-concurrency rule should apply to investigation-time evidence
gathering. Multiple independent evidence queries can run in parallel, but the
platform should cap concurrency per session, per incident, and per backend so
OpenSearch, Prometheus, log stores, databases, and model providers are not
overloaded during real incidents.
