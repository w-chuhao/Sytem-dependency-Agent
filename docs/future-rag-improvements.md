# RAG Progress and Improvement Roadmap

October 22 next ingestion/retrieval increment is implemented as the local
candidate and [company R29 overlay](../company-context/transfers/company_evidence_content_quality_r29_2026-10-22/README.md):
body-aware structure filtering, coherent section/page-bounded Docling prose,
conservative deduplication and sentence/word-aware splitting. See
[content-quality behavior and rollout](app/evidence-content-quality.md).
Company deployment and benchmark gains are not established. Compare filtering
on the existing corpus first, then newly prepared documents separately; unchanged
uploads and index backfills do not apply new chunking. Semantic fact coverage,
app-level answer evaluation and controlled source reprocessing remain next work.

The current implementation uses OpenSearch for uploaded-evidence retrieval and
includes bounded parent passages linked to citeable child chunks, scoped
parent-context retrieval, and migration/backfill paths for existing evidence.
OpenSearch supplies BM25 and filtered vector candidates; backend RRF fuses them
and Postgres rechecks scope, lifecycle, filters, text, and citations. See
[OpenSearch evidence search](app/opensearch-trial.md) and
[parent/child chunks](app/parent-child-chunks.md). This completes the hierarchy
and initial OpenSearch portions of V3. FAQ pairing, incident-field
representations, chapter summaries, and cross-encoder reranking remain future work.

For the company/Linux Coder variant, the latest prepared evaluator is
document-retrieval report v22 (transfer R28 over R27/R26/R25), documented in
[company RAG and evaluation](../company-context/references/rag-and-evaluation.md). The
October 5 baseline description below is historical: its Rank-1 answer
generation, strict pass/fail and source-recall labels describe R18 and earlier.
Automatic Answer Hit@K and first complete-answer rank from existing expected
spans are implemented and capped at ten results. R27 retains compact hit ranks
and adds coverage, answer MRR and separate reviewed/optional AI precision. The
configured verifier judges all returned passages for precision, with compact
label-only output and private cached decisions. R28 removes the evaluator
output-budget override and keeps old rubric cache entries isolated; deterministic checks still stop on a hit.
Verbose mode retains full diagnostics.
Live deployment and measured quality remain unverified.
The actual graph-chat answer path is a separate investigation.

The current RAG implementation includes asynchronous evidence ingestion,
citeable parent/child chunks, OpenSearch BM25 plus vector retrieval with RRF,
Postgres validation and fallback search, scoped system filters, a LangGraph
evidence tool, and an implemented baseline evaluation harness. Source metadata
capture and version lifecycle filtering are deferred. The next priority is
retrieval quality using the existing benchmark; a cross-encoder is warranted
only when answer-bearing passages are already present in the candidate set but
rank too low.

## Current progress (2026-10-05)

V1 is complete; V2 is partially complete. The baseline test harness is already
implemented and should be reused for comparisons. Private case files and
reports can remain outside this checkout; their absence here does not imply
the baseline test is missing. This progress update does not assert a measured
accuracy score, case count, or deployment result.

### Current priority decision

Defer normalized source metadata capture, version/effective-date filtering,
and current-approved-version selection. These are still useful future work
when revised or conflicting documents become a demonstrated problem; they
are not prerequisites for ranking, chunking, or grounding improvements.
Keep existing scope, system/source, active-source, and optional metadata
filters in place.

Start with V4 ranking experiments on existing chunks, guided by baseline
misses. Move V3 chunking ahead of ranking if the expected answer is absent
from candidates or split across chunk boundaries. V1-V6 labels describe
capabilities, not a mandatory execution order.

## What exists today
- DOCX extraction preserves heading hierarchy, tables, sections, and citations; PDF extraction is page-based. However, splitting is still a uniform default of roughly 150 estimated tokens with overlap, not semantic unit-aware per document class. Also, the current implementation uses pypdf and python-docx, not Docling. [document_processor.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\services\\evidence\\document_processor.py)
- OpenSearch retrieval runs BM25 and filtered Faiss HNSW vector searches and
  combines their candidate ranks with backend reciprocal-rank fusion. Postgres
  rechecks access and current records, and remains the error fallback. The
  older Postgres 0.6 semantic / 0.4 lexical path remains available for baseline
  comparison and rollback. There is still no cross-encoder reranker,
  identifier-specific boost, freshness weighting, or version filtering.
  See [retrieval.py](../backend/app/services/evidence/retrieval.py).
- Retrieval is scoped to active sources and can filter by associated systems/source ID. Optional `documentType`, `lifecycleStatus`, and exact `sourceDate` filters are implemented through the API, agent tool, service, repository, and evaluation cases. They use JSON source metadata, with category and application source-status fallbacks. Normalized source columns, version/environment/effective-date filters, and current-version enforcement remain planned. See [retrieval.py](../backend/app/services/evidence/retrieval.py) and [evidence_repository.py](../backend/app/repositories/evidence_repository.py).
- Normal upload creation stores classification, category, preview, and system candidates, but does not populate reviewed source dates, document lifecycle status, or source-level versions. Document-profile chunks can contain extracted version facts, but those are not source-level version filters. Application source status `active` does not establish that a document is the current approved version. See [service.py](../backend/app/services/evidence/service.py).
- The agent can call searchUploadedEvidence and carries citations into its references. [evidence_search.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\services\\ai_agent\\tools\\evidence_search.py)
- There is a strong long-term-memory evaluation gate, but it is not the same as document-RAG evaluation. More importantly, when verification is unavailable—or a judgment is unknown—the implementation may retain plausible memories as unverified advisory context unless fail-closed is configured. That is a sensible availability tradeoff, but not the strict “unsupported claims must be removed” posture described in the slides. [gate.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\services\\memory\\long_term\\online_evaluation\\gate.py)
- The separate long-term-memory benchmark and opt-in uploaded-evidence baseline harness are implemented. The evidence harness retrieves top-K candidates, generates an answer from Rank 1 only, and reports source Recall@1/3/5, MRR, generated-answer span coverage, and strict zero-result-plus-abstention accuracy. It writes a compact JSON comparison artifact. It does not evaluate the full LangGraph answer, automatic conversational rewriting, or claim-to-citation grounding. See [evaluation README](../backend/app/evaluation_test/evidence_rag/README.md).

## Recommended implementation plan

1. Reuse and expand the existing evidence-RAG baseline
The baseline harness is complete; a replacement evaluator is not the next task. Reuse existing cases and reports for before/after comparisons, and grow the human-reviewed case file toward 75–150 questions drawn from incident reports, profiles, runbooks/manuals, FAQs, and genuinely empty scoped-retrieval cases.
Each case should record:
- Question and conversational variant
- Required answer span and, once reviewed, expected source
- Expected systemId
- Expected version/status/date constraints
- Whether graph evidence is also required
- Whether the correct outcome is “insufficient evidence”
Start a new case in discovery mode with an empty expected-source list when the
correct source is not yet known. Review the evaluator's returned source and
system IDs, then add the confirmed source ID to promote that case into a strict
source-recall assertion. Measure source recall only over source-labeled cases;
do not count discovery-mode cases as implicit hits. Measure Recall@5/10, MRR,
citation precision, answer-span coverage, abstention accuracy,
grounding/unsupported-claim rate, and latency. Keep the current long-term-memory
benchmark separate from this document-RAG benchmark.
This turns chunk-size, hybrid-weight, embedding, and reranker decisions into measured choices rather than intuition.
2. Upgrade ingestion into typed, hierarchical knowledge
Source lifecycle/version metadata in the following target contract is deferred;
section/page provenance and chunk context can be improved independently.
Extend the source and chunk contracts with first-class fields—not only JSON metadata—for:
- document_type, system_ids, environment, severity
- version, lifecycle status, effective-from/to, source date
- title, section path, page/table location
- parent/child chunk identity and source authority
Then use document-specific indexing:
- Manuals/policies/runbooks: heading-aware parent sections plus smaller child chunks.
- FAQs: embed the question separately; return the paired answer.
- Incident tickets: index summary, symptoms, root cause, resolution, and affected systems as separate searchable representations.
- Long architecture documents: add document and chapter summaries as parent nodes, alongside detailed child chunks.
- PDFs: improve extraction before tuning chunk size. Page-only chunks lose hierarchy; add title/heading recovery where practical, and use Docling only if it materially improves your real documents and evaluation results.
Keep raw text/source files as Bronze, extracted text and metadata as Silver, and enriched chunks/summaries/embeddings as Gold—the project’s existing roadmap already points in this direction.
3. Make hybrid retrieval accuracy-oriented
Retain EvidenceRetrievalService as the single backend boundary, then improve its internals:
1. Build a deterministic retrieval intent from the query, resolved systems, source type, date/version hints, and conversation context.
2. Preserve existing scope, active-status, and optional metadata filters before ranking. Add version filtering only when the deferred lifecycle work resumes.
3. Retrieve lexical and vector candidates independently.
4. Use reciprocal-rank fusion or calibrated scores rather than per-request max normalization.
5. Add explicit exact boosts for error codes, system IDs, component names, versions, config keys, and ticket IDs.
6. Rerank only the bounded candidate set—e.g. top 20–40 candidates to top 5–8—using a cross-encoder or carefully evaluated model-based reranker.
7. When a child chunk wins, fetch its parent/source window for answer context without degrading citation precision.
This is the largest direct retrieval-quality improvement after source-aware chunking.
4. Add conversational rewrite and evidence sufficiency routing
Before document search, convert an ambiguous follow-up into a bounded standalone retrieval query using recent session context and resolved systems. Do not replace the user’s question; retain both for traceability.
After retrieval, add a structured sufficiency check:
{
  "sufficient": false,
  "answeredParts": ["probable database failure"],
  "missingParts": ["downstream impact"],
  "nextTools": ["getDownstreamGraph"]
}
The workflow should then call the minimum additional typed tool—typically Neo4j for dependency/impact facts—and only then synthesize. This is much safer than generic “reflection.”
5. Enforce claim-level grounding and citations
The current graph verifier is useful, but document answers need stronger, structured verification:
- Generate answer claims with one or more evidence chunk IDs each.
- Verify every factual claim against the cited chunk text, not merely against a broad tool trace.
- Delete or soften unsupported claims.
- Require “insufficient evidence” when a requested part lacks support.
- Return user-visible citations with document/version/section/page.
- Make fail-closed configurable for high-stakes operational answer modes; retain the current fail-open advisory behavior for lower-risk continuity if desired.
This should coexist with your rule that Neo4j remains the source of truth for current topology and current impact, while documents and memory are historical/explanatory evidence.
6. Roll out in measured increments
Suggested sequence:
1. Reuse the existing evidence-RAG baseline and classify its misses.
2. Compare fusion and exact-identifier ranking on existing stored chunks.
3. Evaluate bounded reranking behind a feature flag when candidates contain the answer but ordering is weak.
4. Improve document-type chunking and parent context when coverage is weak; move this earlier if baseline misses require it.
5. Conversation rewrite and sufficiency-driven graph/document routing.
6. Claim-to-citation grounding verifier.
7. Production monitoring: acceptance, correction, unsupported-claim, no-answer, retrieval failure, and latency metrics.
8. Revisit source metadata/version lifecycle when stale or conflicting documents become a demonstrated problem.
For each stage, promote only if it improves benchmark accuracy and does not create unacceptable latency or false-confidence regressions.
The key architectural recommendation is: keep graph facts, document evidence, current telemetry, and long-term memory as separate typed evidence sources. Your LangGraph workflow is already positioned to do this well; the next step is making retrieval selection and answer acceptance more deterministic and measurable.

## Delivery roadmap

### V1 — guided evidence-first RAG: complete

V1 is complete in the repository and company-source snapshot. It provides
evidence-first guidance for relevant AI requests, system resolution followed by
the required current graph check for dependency/impact questions, citeable
evidence retrieval, document-profile chunks for direct document questions,
resilient mixed-DOCX review, and bounded memory-draft extraction.

V1 deliberately remains guidance rather than a rigid rule engine: the model
selects approved tools, while backend workflow gates ensure that a relevant
knowledge-base or graph check is not silently skipped. Deployment and gateway
verification remain separate from this roadmap status.

### V2 — measurable retrieval baseline and typed source metadata

Goal: make retrieval changes measurable and eventually make document lifecycle
facts filterable. Lifecycle work is currently deferred and does not block ranking.

Status: partially complete. The baseline evaluator, discovery-to-strict
source-labeling workflow, company-local case-file process, and P1-P3 precision
controls are implemented. The evaluator compares the generated document-only
answer with its single Rank-1 input and reports top-K source retrieval metrics.
Optional document-type, lifecycle-status, and source-date filters already work
against JSON metadata. Reviewed metadata capture in upload confirmation,
normalized source fields, and version/effective-date enforcement remain open
and are explicitly deferred. Steps 3-4 below describe that deferred work.

1. Reuse the existing baseline tests and grow the company-local reviewed
   evaluation set toward 75–150 cases, including
   document-owner questions, runbook questions, incident facts, ambiguous
   follow-ups, dependency-plus-document questions, and true no-answer cases.
2. Record the answer span, system association, document category,
   version/status/date requirements, and whether graph evidence is required.
   Add expected source IDs after discovery results are reviewed; only those
   labeled cases contribute to source-recall metrics.
3. Capture and validate reviewed document type, source date, version, and
   document lifecycle status during upload preview/confirmation. Keep document
   lifecycle separate from application source status and leave unknown dates
   or versions unset rather than inferring approval or currency.
4. Add normalized fields and optional version/effective-date filters
   incrementally, retaining the existing JSON metadata and filter contract for
   compatibility. Environment and authority can follow when real use cases
   require them. Define explicit current-version selection before claiming
   that a retrieved document is current.
5. Promote only if Recall@1, generated-answer span coverage, strict no-result
   and abstention accuracy,
   and latency meet the recorded V1 baseline.

### V3 — document-aware ingestion and parent context

October 29 implementation: subtype review, source-backed model proposals,
explicit approval, FAQ/procedure representations and reviewed summary navigation
are implemented locally and prepared as company R31. Existing sources use review
then source-specific R30 refresh. Original chunks remain available; summary
proposal coverage is bounded and shown in the UI. Company deployment, live
model checks and broad evaluator comparisons remain pending. See
[document review](app/document-review.md) for behavior and limits.

Goal: index the useful unit of each document rather than treating every source
as uniform text.

1. Keep existing raw source and current chunks unchanged as a fallback.
2. Add typed extraction for runbooks/manuals (heading parent plus child chunks),
   FAQs (question and paired answer), and incident reports (summary, symptoms,
   root cause, resolution, affected systems).
3. Store parent/child chunk identity and section/page/table provenance.
4. When a child is retrieved, return a bounded parent context window while
   citing the child’s precise location.
5. Re-ingest only selected evaluation documents first; compare against the existing baseline
   before a wider re-index.

### V4 — accuracy-oriented retrieval

Goal: improve ranking without weakening scope, citations, or deterministic
filters.

1. Derive a backend-owned retrieval intent from the question, resolved systems,
   source hints, and date/version hints.
2. Apply scope, active-status, and metadata filters before candidate ranking.
3. Retrieve lexical and vector candidates independently, then combine them
   with reciprocal-rank fusion or evaluated calibrated scoring.
4. Add deterministic exact-match boosts for system IDs, error codes, versions,
   ticket IDs, component names, and configuration keys.
5. Put reranking behind a feature flag: rerank only a bounded candidate set and
   compare it against the existing baseline with the same evaluation cases and
   latency budget. V3 re-ingestion is not a prerequisite for ranking experiments.

### V5 — conversational retrieval and evidence sufficiency

Goal: handle follow-ups and multi-part operational questions without generic
reflection loops.

1. Create a bounded standalone retrieval query from recent session context and
   resolved systems; retain the original user wording for traceability.
2. Add a structured sufficiency result containing answered parts, missing
   parts, and the next approved tool.
3. For missing impact facts, request the typed graph tool; for missing
   explanatory/history facts, request evidence search; use both only when the
   question needs both.
4. Preserve the V1 rule that graph data is authoritative for current topology
   and impact, while documents explain historical or procedural context.
5. Add routing cases proving that the workflow does not claim a dependency
   result when no graph result exists.

### V6 — claim-to-citation grounding and production feedback

Goal: make final answers explicitly supportable and continuously measurable.

1. Represent factual answer claims with one or more evidence chunk IDs or
   graph-tool facts.
2. Verify each claim against its cited source; remove, soften, or label
   unsupported claims as insufficient evidence.
3. Make fail-closed grounding configurable for high-stakes operational modes;
   preserve advisory continuity behavior where appropriate.
4. Track acceptance, correction, citation use, unsupported-claim reports,
   no-answer outcomes, retrieval failures, and latency.
5. Roll out per feature flag and retain a rollback path to V1 ranking and
   answer behavior.

## Recommended next change

Improve ranking on existing chunks first, using the existing baseline. The
current ranker uses per-query maximum normalization and a fixed 0.6 semantic /
0.4 lexical blend. Compare that baseline with reciprocal-rank fusion and
bounded exact-match boosts for error codes, ticket IDs, and configuration keys.
Keep scope checks, relevance rejection, profile handling, and citations intact.
Ranking-only changes do not require document re-ingestion.

Inspect answer-bearing chunks as well as source Recall@1/3/5 and MRR: retrieving
the correct source can still return the wrong passage. A correct chunk below
Rank 1 suggests an ordering problem; evaluate a bounded reranker only if simpler
ranking changes do not resolve it. Keep each experiment independently switchable
and compare answer-span coverage, abstention, and separately recorded latency.

If answers are missing or split across chunks, prioritize paragraph/section-aware
chunking and bounded neighboring or parent context instead. Preserve page,
section, and table citations. Re-chunk/re-embed selected evaluation documents
first, retaining a fallback before any wider reprocessing.

Next, evaluate conversational query rewriting and claim-to-citation grounding.
The current Rank-1 document-only benchmark does not prove full-workflow,
multi-chunk synthesis, or conversational correctness; add targeted evaluation
for those behaviors while retaining the existing baseline.
