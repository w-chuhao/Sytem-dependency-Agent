# Future RAG improvements

## V6 — suggestion only: answer grounding and reviewed feedback

V6 is not part of the current application. Its initial implementation was
withdrawn at the user's request; the V5 retrieval/answer flow and existing
verifier remain. Claim-level verification, advisory/status labels, inline
feedback and a separate full-investigation evaluator are optional suggestions
for future consideration, not deployed capabilities or required upgrade steps.
They do not themselves improve document retrieval or ranking. Reconsider them
only after reviewed evaluation shows better supported answers without rejecting
correct paraphrases or losing useful explanations. See the
[V6 suggestion](ai/claim-grounding.md) for acceptance considerations.

## Baseline to extend

The application supports asynchronous Docling conversion, native extraction for
supported formats, parent/child passages, source-backed document review, grouped
prose, noise filtering, and source citations. Hybrid OpenSearch retrieval combines
BM25 and vectors with backend rank fusion. Postgres validates scope, lifecycle,
and citation text and supplies fallback retrieval.

Shared knowledge search includes eligible active memories. Stored-document
refresh applies compatible processing changes to retained originals, preserves
unchanged citations, and retries failed search projection. Optional ranking
controls support Postgres RRF, exact-term boosting, and bounded HTTP reranking.

The document-only evaluator measures one top-ten search per case, literal fact
coverage and complete-answer rank, and separate reviewed or optional AI precision.
Use it as the baseline for the following additions.

## 1. Evaluate the full investigation workflow

Expand the reviewed question set across incident reports, manuals, FAQs,
architecture documents, and questions with insufficient evidence. Include
follow-ups, topic changes, multi-document questions, contradictory sources,
and questions needing both graph and document evidence.

Add semantic fact coverage, claim-to-citation support, answer completeness,
unsupported-claim rate, abstention quality, and end-to-end latency. Keep these
separate from retrieval-only hit rates and judge-estimated passage precision.
Record scored/unscored denominators and execution errors explicitly.

**Completion:** a repeatable benchmark distinguishes extraction, retrieval,
routing, generation, verification, and presentation failures.

## 2. Improve source coverage and processing lineage

Extend reviewed summary coverage beyond sampled passages. Add derived system
profiles and maintenance facts with original source references and review.
Improve extraction for difficult layouts, tables, and scanned PDFs before
changing ranking to compensate for missing source text.

Track processing stages, converter/model/options, and source generations so
operators can identify why an artifact changed. Extend refresh with reviewed
citation remapping for blocked sources and explicit vector-schema migration.
Keep originals and reusable conversion artifacts; refresh selected sources
before broad reprocessing.

**Completion:** a processing change is traceable, repeatable, and recoverable,
and citations continue to identify the supporting physical source location.

## 3. Improve query understanding and evidence sufficiency

Turn ambiguous follow-ups into bounded standalone retrieval queries using
selected session context and resolved system IDs. Retain original wording and
the derived query for traceability.

Represent answered parts, missing facts, source failures, and the next approved
lookup explicitly. Request graph tools for topology/impact and evidence tools
for historical/procedural support. Bound extra searches and parent expansion.

**Completion:** multi-part questions receive supported answers or precise
missing-evidence explanations within predictable time and tool budgets.

## 4. Extend metadata and document lifecycle controls

Add reviewed environment, version, effective-date, authority, and document
lifecycle fields when conflicting or revised sources become a recurring problem.
Distinguish an active application source from a currently approved document.
Resolve identity and authorized scope before relevance filtering.

**Completion:** users can select current approved evidence or deliberately
request historical versions without weakening access checks.

## 5. Measure and tune ranking

Compare optional rank fusion, exact boosts, and reranking independently on a
fixed corpus and reviewed cases. Inspect actual answer-bearing passages, not
only source hits. Measure ordering, coverage, precision, fallback, and latency.
Tune candidate budgets only after confirming that missing answers are present
in the candidate pool; reranking cannot recover absent text.

Explore dedicated normalized identifier indexing, evaluated query expansion,
and freshness/authority signals where benchmark failures justify them. Retain
independent switches and a rollback baseline.

**Completion:** each enabled ranking option has a measured benefit and an
acceptable latency/cost tradeoff.

## 6. Connect feedback to reviewed learning

Capture corrections, citation usefulness, unsupported claims, missing answers,
and source-quality issues. Link feedback to evidence IDs and processing versions.
Use reviewed outcomes to extend evaluation cases and improve retrieval rules.
Keep durable memory promotion explicit and separate from document review.

**Completion:** repeated production failures become reproducible cases and
reviewed improvements rather than undocumented prompt changes.

## Further reading

- [Document review](app/document-review.md) and [content quality](app/evidence-content-quality.md).
- [Retrieval options](app/rag-v4-retrieval.md) and [OpenSearch workflow](app/opensearch-trial.md).
- [Evaluation runbook](../handover/quality/testing-and-search-evaluation.md).
- [Refresh operations](../handover/company/operations.md#understand-stored-document-refresh-and-handle-failures).
- [Platform roadmap](future-architecture.md).
