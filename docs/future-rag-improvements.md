Your RAG foundation is already substantially better than a basic “chunk → embed → top-k” system: it has asynchronous evidence ingestion, citeable chunks, Postgres full-text + pgvector hybrid search, scoped system filters, and a LangGraph evidence tool. The highest-value work is now to make those components document-aware, measurable, and enforceably grounded.
exploration_summary:
  depth: thorough
  relevant_files:
    - backend/app/services/evidence/document_processor.py
    - backend/app/services/evidence/retrieval.py
    - backend/app/repositories/evidence_repository.py
    - backend/app/services/graph_chat/chat_service/service.py
    - backend/app/services/graph/graph_chat_support.py
    - backend/app/services/memory/long_term/online_evaluation/gate.py
    - backend/tests/test_evidence_document_rag.py
    - backend/tests/test_retrieval_evaluation.py
  existing_patterns:
    - Backend-owned, typed retrieval tools; no model-written SQL/Cypher.
    - Hybrid retrieval and citeable evidence chunks already exist.
    - Graph chat has an answer verifier and long-term-memory relevance gate.
  risks_or_gaps:
    - Uploaded evidence uses uniform character-estimated chunking, not semantic/document-type chunking.
    - The evidence-RAG benchmark now simulates a Rank-1 document-only answer and measures generated-answer spans and abstention; full LangGraph and claim-level grounding evaluation still do not exist.
    - Source version/freshness/validity metadata is not searchable or enforced.
    - Verification is answer-level and permissive on unavailable/unknown memory verification.
  smallest_safe_plan:
    - Establish a labeled evaluation baseline before changing retrieval defaults.
    - Improve ingestion metadata/chunk representations, then retrieval and grounding.
  suggested_tests:
    - Retrieval benchmark, source/version filtering, reranking, sufficiency routing, and claim-to-citation verification.
What exists today
- DOCX extraction preserves heading hierarchy, tables, sections, and citations; PDF extraction is page-based. However, splitting is still a uniform default of roughly 150 estimated tokens with overlap, not semantic unit-aware per document class. Also, the current implementation uses pypdf and python-docx, not Docling. [document_processor.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\services\\evidence\\document_processor.py)
- Hybrid search combines pgvector similarity and Postgres full-text search with a fixed normalized 0.6 semantic / 0.4 lexical score. P1-P3 filter structural chunks, reject semantic-only candidates below `0.30`, and bound automatic evidence retrieval, but there is still no reranker, identifier-specific boost, freshness weighting, or version filtering. [retrieval.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\services\\evidence\\retrieval.py)
- The query is correctly scoped to active sources and can filter by associated systems/source ID, but source metadata is stored as JSON and is not used for validity, version, category, environment, or date filtering. [evidence_repository.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\repositories\\evidence_repository.py)
- The agent can call searchUploadedEvidence and carries citations into its references. [evidence_search.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\services\\ai_agent\\tools\\evidence_search.py)
- There is a strong long-term-memory evaluation gate, but it is not the same as document-RAG evaluation. More importantly, when verification is unavailable—or a judgment is unknown—the implementation may retain plausible memories as unverified advisory context unless fail-closed is configured. That is a sensible availability tradeoff, but not the strict “unsupported claims must be removed” posture described in the slides. [gate.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\services\\memory\\long_term\\online_evaluation\\gate.py)
- You have a 100-case retrieval benchmark for long-term memory and an opt-in uploaded-evidence benchmark. The latter retrieves Rank 1, generates a document-only answer, measures source recall at one, expected-answer-span coverage, and abstention, and writes a compact JSON comparison artifact. It does not evaluate the full application answer or claim-to-citation grounding. [test_evidence_rag_evaluation.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\tests\\test_evidence_rag_evaluation.py)
Recommended implementation plan
1. Expand the evidence-RAG baseline before tuning anything
The opt-in evaluation harness now provides the initial baseline. Grow its human-reviewed case file toward 75–150 questions drawn from incident reports, profiles, runbooks/manuals, FAQs, and genuinely empty scoped-retrieval cases.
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
2. Apply metadata/status/version filters first.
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
1. Evidence-RAG benchmark and telemetry.
2. Source metadata/version lifecycle plus document-type chunking.
3. Retrieval intent + filtering + fusion calibration.
4. Reranker behind a feature flag.
5. Conversation rewrite and sufficiency-driven graph/document routing.
6. Claim-to-citation grounding verifier.
7. Production monitoring: acceptance, correction, unsupported-claim, no-answer, retrieval failure, and latency metrics.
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

Goal: make retrieval changes measurable and make document lifecycle facts
filterable before changing ranking.

Status: the evaluator, discovery-to-strict source-labeling workflow,
company-local case-file process, and P1-P3 precision controls are in place.
The evaluator now compares the generated document-only answer with its single
Rank-1 input. Normalized metadata fields and retrieval filters have not been
implemented yet.

1. Build a company-local reviewed evaluation set of 75–150 cases, including
   document-owner questions, runbook questions, incident facts, ambiguous
   follow-ups, dependency-plus-document questions, and true no-answer cases.
2. Record the answer span, system association, document category,
   version/status/date requirements, and whether graph evidence is required.
   Add expected source IDs after discovery results are reviewed; only those
   labeled cases contribute to source-recall metrics.
3. Add normalized source metadata fields for document type, environment,
   version, lifecycle status, effective dates, source date, and authority.
   Keep the original JSON metadata for compatibility during migration.
4. Add optional retrieval filters for those fields without changing existing
   callers or default search behavior.
5. Promote only if Recall@1, generated-answer span coverage, strict no-result
   and abstention accuracy,
   and latency meet the recorded V1 baseline.

### V3 — document-aware ingestion and parent context

Goal: index the useful unit of each document rather than treating every source
as uniform text.

1. Keep existing raw source and current chunks unchanged as a fallback.
2. Add typed extraction for runbooks/manuals (heading parent plus child chunks),
   FAQs (question and paired answer), and incident reports (summary, symptoms,
   root cause, resolution, affected systems).
3. Store parent/child chunk identity and section/page/table provenance.
4. When a child is retrieved, return a bounded parent context window while
   citing the child’s precise location.
5. Re-ingest only selected evaluation documents first; compare against V2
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
   compare it against V3 with the same evaluation cases and latency budget.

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

Run and preserve the compact Rank-1 baseline first, then continue V2 with the
normalized metadata/filter contract. Treat a reranker as a later,
feature-flagged option only when the measured misses justify it.
