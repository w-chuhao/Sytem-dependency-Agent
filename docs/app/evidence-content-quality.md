# Evidence ingestion and retrieval content quality

The October 22 local candidate and company R29 overlay address heading-only
hits and fragmented converted documents. Company rollout is not established.

## Ingestion

Docling normalizer version 2 groups neighboring prose while keeping section,
PDF-page and slide boundaries. Isolated dates/field labels attach to nearby
prose; table rows retain their column labels and independent provenance.
Recognized conventional report titles mislabelled as text become section
boundaries. Other document structures still depend on the converter's labels.

Chunks retain the full heading path as metadata, but search text receives
at most the local heading rather than a repeated outer annex heading. Each
group retains every contributing element reference. This is conservative
grouping, not document-wide semantic chunking or guaranteed factual coherence.

The existing character budget remains. Splitting prefers complete sentences
when practical and aligns overlap to whole words. Overlong sentences/tokens
still need bounded splits. Native extraction remains the fallback path.

Preparation fingerprints include the normalizer version and existing converter
settings. Already prepared/confirmed sources are not silently converted again;
selected section IDs continue to refer to the original saved artifact.

## Retrieval

The shared body policy recognizes known heading prefixes, report titles,
empty labels and bare dates/times. Ordinary content searches exclude structural
and context-only fragments. Explicit date/time questions may retrieve bare
dates/times. Short labelled facts and timestamp/event table rows remain eligible.
Stored text, stable chunk/source IDs and citations are preserved.

After existing ranking, exact equal bodies within one source, section, heading
and page/slide location receive one result slot. Different sections/sources keep
their independent evidence. Filtering/deduplication precede the final limit;
only the existing bounded candidate pool is used. This does not rescore old
heading-contaminated embeddings or guarantee enough valid candidates.

Postgres scope, lifecycle and filters still validate OpenSearch hits. RRF,
fallback selection and memory search contracts remain. No reranker/model call,
query expansion, index mapping or schema change is introduced.

## Rollout and measurement

First compare the same questions/corpus/backend/K before and after retrieval
filtering, retaining original reports and reviewed reference facts. Inspect
passage text, answer-bearing ranks, precision, hit coverage and result counts.
Judge/cache errors remain distinct from retrieval misses.

Then trial genuinely new documents through preview/review/confirmation and
check complete resolution facts, timeline rows, short ownership facts,
section selection and citations. Uploading the same bytes, even under a new
filename, reuses the old source. Rebuilding an OpenSearch projection or parent
links does not re-extract, re-chunk or re-embed it. Existing-source reprocessing
requires a separate controlled procedure and reference/citation review.

Use the [company R29 handoff](../../company-context/transfers/versions.md#company_evidence_content_quality_r29_2026-10-22)
for the five-file package, source comparison and shared-backend rebuild.
The current evaluator remains literal; semantic fact coverage and a real chat
workflow benchmark are separate follow-ups. A more lenient evaluator must not
hide a real absence of answer evidence.
