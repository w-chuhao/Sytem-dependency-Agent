# Document-aware ingestion and review (V3)

Implemented locally and prepared for company deployment as evidence R31.
Company rollout and live model quality still require acceptance. The full
evaluator/baseline work remains deferred.

Upload preview includes a document subtype review: incident report, FAQ,
runbook, manual, architecture document or general document. Existing category
and related-system choices keep their meaning. Mixed DOCX sections have
independent reviews inherited by selected child sources.

Optional model proposals contain incident fields or passage/chapter summaries,
each backed by an exact source quotation. Reviewers edit text and accept or
reject every item before saving. Backend validation rejects stale source
passages, unsupported fields and missing quotations. Model failure leaves
ordinary indexing available. Generation samples at most 12 passages in three
calls; the UI reports coverage. It does not claim complete summary coverage of
arbitrarily long documents.

Original passages remain indexed. Saved accepted proposals add embeddings of
the reviewed text while returning the supporting source quotation with its
physical provenance. This uses summaries to find precise evidence without
presenting generated summaries as source text. Explicit FAQ question/answer
pairs embed the question and return both parts; unmatched text keeps ordinary
chunks. Manual/runbook representations group bounded content within headings
and page/table boundaries. Existing parent passages and citation contracts remain.

Review state lives under source metadata `documentReviews`; no database schema
or OpenSearch mapping change is required. API endpoints under
`/api/evidence/sources/{source_id}/document-review` load/save reviews, and
`/document-review/proposals` generates optional proposals. All calls resolve
the source in the requested scope; draft and active sources are eligible.

For active documents, use “Review an existing document” with the source ID.
Saving changes review metadata; the company R30 `--source-id` dry-run/apply flow
updates stored chunks and projections. A review digest invalidates the previous
processing checkpoint. R30 maps approved quotations to refreshed passages at
the same physical location and blocks ambiguous mappings or protected citation
replacement. Reviewed mixed parent sections should be inherited before initial
confirmation; later active-source review/refresh targets the indexed child ID.

See the [R31 transfer instructions](../../company-context/transfers/versions.md#company_evidence_document_review_r31_2026-10-29)
for prerequisites, staged comparison, rebuilding and company acceptance checks.
