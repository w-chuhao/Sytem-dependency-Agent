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
    - The evidence-RAG retrieval benchmark now provides source recall, answer-span coverage, case diagnostics, and optional report artifacts; answer-level abstention and grounding evaluation still do not exist.
    - Source version/freshness/validity metadata is not searchable or enforced.
    - Verification is answer-level and permissive on unavailable/unknown memory verification.
  smallest_safe_plan:
    - Establish a labeled evaluation baseline before changing retrieval defaults.
    - Improve ingestion metadata/chunk representations, then retrieval and grounding.
  suggested_tests:
    - Retrieval benchmark, source/version filtering, reranking, sufficiency routing, and claim-to-citation verification.
What exists today
- DOCX extraction preserves heading hierarchy, tables, sections, and citations; PDF extraction is page-based. However, splitting is still a uniform default of roughly 150 estimated tokens with overlap, not semantic unit-aware per document class. Also, the current implementation uses pypdf and python-docx, not Docling. [document_processor.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\services\\evidence\\document_processor.py)
- Hybrid search already combines pgvector similarity and Postgres full-text search, with a fixed normalized 0.6 semantic / 0.4 lexical score. It retrieves up to 4× the requested count but has no reranking, identifier-specific boost, source freshness weighting, or version filtering. [retrieval.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\services\\evidence\\retrieval.py)
- The query is correctly scoped to active sources and can filter by associated systems/source ID, but source metadata is stored as JSON and is not used for validity, version, category, environment, or date filtering. [evidence_repository.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\repositories\\evidence_repository.py)
- The agent can call searchUploadedEvidence and carries citations into its references. [evidence_search.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\services\\ai_agent\\tools\\evidence_search.py)
- There is a strong long-term-memory evaluation gate, but it is not the same as document-RAG evaluation. More importantly, when verification is unavailable—or a judgment is unknown—the implementation may retain plausible memories as unverified advisory context unless fail-closed is configured. That is a sensible availability tradeoff, but not the strict “unsupported claims must be removed” posture described in the slides. [gate.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\app\\services\\memory\\long_term\\online_evaluation\\gate.py)
- You have a 100-case retrieval benchmark for long-term memory and an opt-in uploaded-evidence retrieval benchmark. The latter measures expected-source recall at ten and expected-answer-span coverage, prints per-case diagnostics, and can write a JSON comparison artifact. It does not yet evaluate the final model answer, abstention, or claim-to-citation grounding. [test_retrieval_evaluation.py](C:\\Users\\86159\\Documents\\HTX\\system_dependency\\backend\\tests\\test_retrieval_evaluation.py)
Recommended implementation plan
1. Expand the evidence-RAG baseline before tuning anything
The opt-in evaluation harness now provides the initial baseline. Grow its human-reviewed case file toward 75–150 questions drawn from incident reports, profiles, runbooks/manuals, FAQs, and genuinely empty scoped-retrieval cases.
Each case should record:
- Question and conversational variant
- Expected source and answer span
- Expected systemId
- Expected version/status/date constraints
- Whether graph evidence is also required
- Whether the correct outcome is “insufficient evidence”
Measure Recall@5/10, MRR, citation precision, answer-span coverage, abstention accuracy, grounding/unsupported-claim rate, and latency. Keep the current long-term-memory benchmark separate from this document-RAG benchmark.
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
