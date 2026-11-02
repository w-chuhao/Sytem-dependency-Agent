# Document RAG, conversion, and OpenSearch

[Back to handbook](../README.md)

## What RAG adds

Retrieval-augmented generation first finds relevant stored evidence, then supplies bounded passages to the answer workflow. It lets an answer refer to uploaded runbooks, reports, or reviewed operational knowledge rather than relying only on model training. Retrieval does not guarantee that the selected passage answers the question, and a citation is useful only if its text supports the claim.

Keep three stages separate when diagnosing quality: extraction determines what text exists, retrieval determines what passages are returned, and generation determines what the answer says. A failure at one stage cannot be diagnosed from a score produced by another.

## Ingestion and review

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

## Docling and native extraction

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

## R29 content quality and R30 refresh

R29 normalizer version 2 groups neighboring prose within known section/page/slide
boundaries, recovers conventional headings, retains all contributing element
references and keeps table rows labelled. Splitting prefers sentence endings
and whole-word overlap. Search text uses a local heading; full paths remain in
metadata. Retrieval filters structural/context-only fragments and removes exact
same-location duplicate bodies. Explicit date/time questions can retain bare
dates/times; short labelled facts remain eligible.

The retrieval policy works on existing chunks after deployment. Improved chunking
requires processing existing documents. R30 automates that from saved originals
or its raw-conversion cache; repeated identical uploads reuse the old source and
ordinary projection backfill cannot change chunks. R30 is a separate opt-in
company candidate, not automatic work triggered by installing R29.

See [refresh commands and safeguards](../company/operations.md#stored-document-refresh-r30).
It preserves source identity/associations, retains exact unchanged chunk citations,
blocks unsafe reference/section changes and checkpoints failed search projection.
Older review artifacts remain intact; the first refresh may run Docling again on
the saved original. No routine database clearing or converter/search upgrade is needed.

## Child search and parent context

Child chunks are embedded, searchable and citeable. Parents preserve bounded surrounding context without competing as separate search hits. Current parents are capped at 2,400 characters and respect known section/page/slide/heading boundaries. Document-profile chunks have no parent.

`searchUploadedEvidence` returns child references including `parentId`. `getEvidenceContext` expands an already retrieved child with parent text and up to two neighbors on each side, enforcing source, parent, lifecycle and scope boundaries. Legacy children without a parent use the supported neighbor-window behavior. Cite the actual child supporting the fact; parent text supplies interpretation context. Existing child/citation IDs remain stable during parent backfill.

## Hybrid search

For documents, the current backend performs:

1. Validate query, team scope, system associations, structured filters and limit.
2. Embed the query through the backend embedding client.
3. Ask OpenSearch for BM25 lexical candidates and filtered vector candidates.
4. Combine ranks with backend reciprocal rank fusion (RRF).
5. Recheck candidate IDs against Postgres for current active status, scope, filters and citation text.
6. Return bounded cited passages and retrieval diagnostics.

BM25 helps exact names and terms. Vector search finds semantic similarity. RRF combines rankings rather than treating two incomparable scores as probabilities. No cross-encoder reranker is currently configured. The index uses the same model/dimension contract as ingestion.

`EVIDENCE_SEARCH_BACKEND=auto` uses OpenSearch when configured; `postgres` forces the comparison/rollback path. OpenSearch request errors fall back to Postgres. A successful empty OpenSearch response remains empty; it must not silently invoke another engine and conceal indexing problems. Stale hits can occupy candidate slots even when Postgres rejects them, so rechecks do not eliminate the need for projection maintenance.

## Documents, memory, and graph are different paths

| Entry point | Sources |
| --- | --- |
| `/api/evidence/search`, `searchUploadedEvidence` | Uploaded evidence only |
| `/api/knowledge/search`, `searchKnowledge` | Original evidence plus active long-term memory, checked in Postgres |
| `recallLongTermMemory` | Existing governed Postgres/pgvector recall path |
| `getEvidenceContext` | Bounded original context from Postgres |
| Graph tools | Neo4j |

R23 adds `memory-chunks-v1` separately from `evidence-chunks-v1`. Shared search merges independently ranked document and memory results and favors original documents on equal rank. It validates memory citations against active scoped originals. A generated draft has no search projection until promotion and lifecycle rules create eligible memory.

## Company rollout and repair

R22 includes parent/child/OpenSearch code and main-Compose server changes. R23
adds shared search; R24 fixes the import cycle and memory-worker settings/mounts.
The snapshot predates their full merged state. October 20 evidence demonstrates
one document-plus-memory OpenSearch search without fallback, superseding the
October 19 search uncertainty. Whole-corpus counts and exact live source/settings
remain unaudited. R29/R30 rollout and quality improvement are unconfirmed.

Choose the repair by what is missing:

| Symptom | Appropriate next investigation |
| --- | --- |
| Import failure before backfill reads Postgres | Merge/verify code hotfix; rebuild consumers |
| CA path is a directory or TLS fails | Correct regular-file mount/trust; retain TLS verification |
| Authoritative chunks exist but search index is absent/incomplete | Projection backfill |
| Old children lack parent links | Parent migration/backfill |
| Extracted text/chunks/embeddings need a compatible pipeline update | Trial installed R30 refresh on one source; review blockers/changed citation labels |
| Authoritative records are gone | Approved restore or original-source ingestion; search index is not a full backup |

Use the exact commands in [company operations](../company/operations.md) and the maintained [backfill runbook](../../docs/app/opensearch-trial.md). Evidence backfill upserts active records but does not delete all stale index entries; memory backfill also reconciles inactive/expired entries. Clearing Postgres does not clear either index. A deliberate fresh dataset needs a fresh compatible index or an explicitly reviewed cleanup procedure.

Quality work should start with inspected answer-bearing passages, not a larger model. Compare engines using the same scope, documents and labeled queries. See [evaluation](../quality/verification-and-evaluation.md) for why source hit, passage relevance, phrase coverage and answer correctness are different measurements.
