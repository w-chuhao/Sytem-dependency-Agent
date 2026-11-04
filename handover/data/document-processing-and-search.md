# How uploaded documents become searchable evidence

[Back to handbook](../README.md)

## How retrieved documents support AI answers

Retrieval-augmented generation first finds relevant stored evidence, then supplies bounded passages to the answer workflow. It lets an answer refer to uploaded runbooks, reports, or reviewed operational knowledge rather than relying only on model training. Retrieval does not guarantee that the selected passage answers the question, and a citation is useful only if its text supports the claim.

Keep three stages separate when diagnosing quality: extraction determines what text exists, retrieval determines what passages are returned, and generation determines what the answer says. A failure at one stage cannot be diagnosed from a score produced by another.

## Follow a document from upload to indexing

```text
Upload -> evidence-worker conversion / normalization -> saved review preview
 -> explicit systems/section review and confirmation
 -> evidence-worker reuses the saved conversion artifact
 -> section-aware child chunks and bounded parents
 -> backend embeddings
 -> authoritative Postgres records
 -> OpenSearch projection of active child chunks
```

The UI retrieves categories and supported formats from the backend. Conversion/preparation can be asynchronous, so follow job status rather than assuming upload response means indexing is complete. A mixed document can have detected sections/child sources; reviewer choices, categories, system IDs and citations must remain attached through later drafting/promotion.

A useful lifecycle model is Bronze (original upload), Silver (normalized text/elements, tables and provenance), and Gold (chunks, embeddings, search records and derived summaries). This model explains ownership; it is not a claim that a separate lakehouse exists.

## Choose Docling or native document extraction

The local app uses a backend-owned conversion interface with Docling support for
PDF, DOCX, PPTX, Markdown, uploaded HTML and PNG/JPEG documents, including
layout/OCR-sensitive cases. Native extraction remains a tested explicit engine
alternative for supported files. A failed Docling/OCR request is not silently
downgraded to incomplete native text. Both paths produce normalized application data.

Company Docling runs as a temporary host process, not the local Compose service. Earlier company MD/HTML/DOCX conversion was demonstrated. Reliable company PDF/OCR depends on the approved runtime and model assets and is not established by those trials. Check per-format capability and preparation output; do not advertise OCR merely because Docling imports successfully.

Dependencies, caches, models and scratch can be lost with `/tmp`; original evidence and Postgres records must not depend on temporary runtime storage. The company script restores the converter without resetting application databases.

Original files and `.conversion.json` artifacts remain in the shared upload
volume; Postgres holds source/jobs/chunks/vectors and OpenSearch holds derived
search records. The converter's temporary software/model cache is separate.
Database-clearing scripts do not uninstall Docling or clear OpenSearch.

## Improve passage quality and refresh existing documents

The document normalizer groups neighboring prose within known section/page/slide
boundaries, recovers conventional headings, retains all contributing element
references and keeps table rows labelled. Splitting prefers sentence endings
and whole-word overlap. Search text uses a local heading; full paths remain in
metadata. Retrieval filters structural/context-only fragments and removes exact
same-location duplicate bodies. Explicit date/time questions can retain bare
dates/times; short labelled facts remain eligible.

The retrieval policy works on existing chunks after deployment. Improved chunking
requires processing existing documents. Stored-document refresh automates that from saved originals
or its raw-conversion cache; repeated identical uploads reuse the old source and
ordinary projection backfill cannot change chunks. Refresh is an explicit maintenance operation after processing changes.

Use the [refresh command guide](../code-changes.md#reprocess-existing-documents-after-processing-or-review-changes)
and [reference/checkpoint safeguards](../company/operations.md#understand-stored-document-refresh-and-handle-failures)
when applying processing changes to stored documents.

## How reviewed summaries, FAQ pairs, and procedures are indexed

Review supports incident reports, FAQs, runbooks, manuals, architecture documents
and general documents. Category and related-system selection retain their
existing meaning. Incident fields and passage/chapter summaries are optional
model proposals: at most 12 sampled passages across three calls, with explicit
coverage reporting. Reviewers accept/reject items and save; stale anchors,
unsupported fields and missing exact quotations are rejected.

Original chunks remain. Accepted representations embed reviewed text but return
the supporting source quotation and provenance. Explicit FAQ question/answer
pairs embed the question and return both parts. Runbook/manual representations
group bounded text within physical/heading boundaries. These are implemented
representations, not a claim of complete summary coverage for long documents.

A saved active-source review updates metadata only. Company stored-document refresh is needed
to replace indexed chunks, and can block ambiguous quotation remapping or protected
citations. Review mixed sections before initial confirmation; later active-source
review/refresh targets the indexed child ID. See [document review](../../docs/app/document-review.md).

## Search small passages and retrieve their surrounding context

Child chunks are embedded, searchable and citeable. Parents preserve bounded surrounding context without competing as separate search hits. Current parents are capped at 2,400 characters and respect known section/page/slide/heading boundaries. Document-profile chunks have no parent.

`searchUploadedEvidence` returns child references including `parentId`. `getEvidenceContext` expands an already retrieved child with parent text and up to two neighbors on each side, enforcing source, parent, lifecycle and scope boundaries. Legacy children without a parent use the supported neighbor-window behavior. Cite the actual child supporting the fact; parent text supplies interpretation context. Existing child/citation IDs remain stable during parent backfill.

## Combine keyword and vector search with Postgres checks

For documents, the current backend performs:

1. Validate query, team scope, system associations, structured filters and limit.
2. Embed the query through the backend embedding client.
3. Ask OpenSearch for BM25 lexical candidates and filtered vector candidates.
4. Combine ranks with backend reciprocal rank fusion (RRF).
5. Recheck candidate IDs against Postgres for current active status, scope, filters and citation text.
6. Return bounded cited passages and retrieval diagnostics.

BM25 helps exact names and terms. Vector search finds semantic similarity. RRF combines rankings rather than treating two incomparable scores as probabilities. An optional HTTP reranker adapter exists and defaults off; no live endpoint
configuration or measured improvement is established by this handover. The index uses the same model/dimension contract as ingestion.

`EVIDENCE_SEARCH_BACKEND=auto` uses OpenSearch when configured; `postgres` forces the comparison/rollback path. OpenSearch request errors fall back to Postgres. A successful empty OpenSearch response remains empty; it must not silently invoke another engine and conceal indexing problems. Stale hits can occupy candidate slots even when Postgres rejects them, so rechecks do not eliminate the need for projection maintenance.

## Adjust search ranking and optional reranking

Optional ranking adds independently configurable Postgres RRF, exact-term boosting,
and HTTP reranking. Keep the [configuration defaults](../setup-instructions/02-configuration.md#keep-optional-search-ranking-settings-off-for-the-baseline)
for baseline acceptance. OpenSearch already uses RRF; the Postgres switch does not
change that path.

Exact hints come from explicit identifiers, quoted terms and supplied system IDs;
they do not infer lifecycle or permission filters. Boosting and optional reranking
operate only on hydrated, authorized, content-filtered, deduplicated passages.
The adapter caps candidate count at 20-40, text at the configured per-passage
limit, and timeout at 0.1-10 seconds. Its endpoint accepts query/documents/top_n
and returns indexed finite relevance scores for every supplied passage.
Credentials require HTTPS. The endpoint/model must be provisioned separately.

On reranker failure, deterministic order and backend are retained with
`reranker=fallback`. Successful reranking reports scores/latency; other diagnostics
include ranking method, exact matches/boost and score margin. Scores are ranking
signals, not confidence. Compare one switch at a time on fixed reviewed cases,
corpus, scope and K before enabling it. No database/index migration is required.

## Choose document search, memory search, or graph tools

| Entry point | Sources |
| --- | --- |
| `/api/evidence/search`, `searchUploadedEvidence` | Uploaded evidence only |
| `/api/knowledge/search`, `searchKnowledge` | Original evidence plus active long-term memory, checked in Postgres |
| `recallLongTermMemory` | Existing governed Postgres/pgvector recall path |
| `getEvidenceContext` | Bounded original context from Postgres |
| Graph tools | Neo4j |

Shared search uses `memory-chunks-v1` separately from `evidence-chunks-v1`. Shared search merges independently ranked document and memory results and favors original documents on equal rank. It validates memory citations against active scoped originals. A generated draft has no search projection until promotion and lifecycle rules create eligible memory.

## Diagnose missing search results and choose a repair

The application includes document and active-memory search with settings and
CA mounts for both workers. Verify backend diagnostics, scoped counts, and
citations when troubleshooting retrieval.

Choose the repair by what is missing:

| Symptom | Appropriate next investigation |
| --- | --- |
| Import failure before backfill reads Postgres | Merge/verify code hotfix; rebuild consumers |
| CA path is a directory or TLS fails | Correct regular-file mount/trust; retain TLS verification |
| Authoritative chunks exist but search index is absent/incomplete | Projection backfill |
| Old children lack parent links | Parent migration/backfill |
| Extracted text/chunks/embeddings need a compatible pipeline update | Trial installed stored-document refresh on one source; review blockers/changed citation labels |
| Authoritative records are gone | Approved restore or original-source ingestion; search index is not a full backup |

Use the [search repair commands and backfill limits](../code-changes.md#repair-missing-or-stale-document-and-memory-search-indexes) after identifying the cause. Clearing Postgres does not clear either index; a deliberate fresh dataset needs a fresh compatible index or an explicitly reviewed cleanup procedure.

Quality work should start with inspected answer-bearing passages, not a larger model. Compare engines using the same scope, documents and labeled queries. See [evaluation](../quality/testing-and-search-evaluation.md) for why source hit, passage relevance, phrase coverage and answer correctness are different measurements.
