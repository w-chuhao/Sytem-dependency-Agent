# RAG improvements and evaluation

The long-term strategy is documented in
[Future RAG improvements](../future-rag-improvements.md). The current evaluator
and company rollout state are described here.

## Current precision controls

The R8 P1-P3 implementation is present in the current source:

- new ingestion skips heading-only and table-label-only chunks;
- retrieval filters legacy structural noise and restricts document-profile
  chunks to explicit profile questions;
- semantic-only candidates below `0.30` are rejected while lexical matches
  remain eligible;
- the automatic evidence path searches focused wording first, retries once only
  after a successful empty result, and requests at most three chunks;
- ranking diagnostics expose chunk type, section, candidate source, score
  components, and score margin for investigation.

Existing structural chunks are filtered at retrieval time. Re-ingestion is
needed only when the operator wants to prevent those legacy chunks from
remaining in storage.

## Current Rank-1 document-answer evaluator

The harness lives in `backend/app/evaluation_test/evidence_rag/`, with its
pytest entrypoint at `backend/tests/test_evidence_rag_evaluation.py`. R9-R14
evolved it from a broad retrieval-only report into a compact document-only
answer simulation.

For every case, the evaluator:

1. runs one evidence search with a default limit of five (R15 onward);
2. passes only that Rank-1 chunk to the configured application text model;
3. excludes graph, dependency, memory, and other tools;
4. checks `expectedAnswerSpans` against the generated answer;
5. saves the expected answer beside the Rank-1 text, its origin and scores, and
   the generated answer.

This represents what the document-only answer path can produce from its first
result. It is not a full LangGraph, graph-impact, conversation-rewrite, or
multi-document evaluation.

The JSON case contract did not change. `expectedSourceIds` is optional for
answer cases and becomes a strict Rank-1 source assertion only when populated.
`expectedChunkIds` and `expectedCitations` remain optional stricter checks.
R15 applies the reviewed `standaloneRetrievalQuery` and optional document-type,
lifecycle-status, and source-date filters. `conversationHistory` is recorded;
automatic conversational rewriting is not evaluated.

The live contract test loads the private `evaluation_cases.json`; the optional
sample is not required. `evaluate_case` accepts an omitted `answer_generator`
for compatibility callers, while the live benchmark explicitly creates
`DocumentOnlyAnswerGenerator`.

Before report compaction:

- `retrievalPassed` means all supplied source, chunk, and citation assertions
  matched the one retrieved result.
- `generationPassed` means generation succeeded and the generated answer
  contains all required answer spans.
- `sourceAssertionProvided` means `expectedSourceIds` is non-empty.
- `answerSpanDiagnostics` compares expected spans with the generated answer.
- `retrievedAnswerSpanDiagnostics` compares them with the raw retrieved chunk.

The compact saved result contains the case ID, pass state, question, expected
answer, Rank-1 chunk, generated answer, and explicit top-level
`returnedSourceId`, `semanticScore`, `lexicalScore`, and `hybridScore` fields.
Those four diagnostics are null when no Rank-1 chunk is returned. It adds a
failure reason or generation error only when needed. The hybrid score is
ranking evidence, not a confidence percentage.

R14 is available as
`company_evidence_rag_explicit_rank1_diagnostics_r14_2026-09-14.zip`. The
package is additive, requires R5-R13, and contains the live evaluator
entrypoint, its focused README, and a preflight. Its deployment on the company
machine has not been confirmed.

The summary reports source recall at one over source-labelled answer cases,
generated-answer span coverage, and strict no-result-plus-abstention accuracy.
A lower pass count than an earlier top-ten retrieval-only baseline can expose a
Rank-1 retrieval failure or a generation/paraphrase failure that the older
benchmark did not test.

## Running and retaining reports

### R17 per-rank answer coverage

The October 5 candidate adds per-rank literal phrase coverage to both console
and JSON reports: `full`, `partial`, `none`, or `unlabelled` when no expected
phrases exist. `retrievedTopK` preserves text, section, scores, matched/missing
phrases and character count. `firstFullAnswerRank` identifies the first single
chunk containing all required phrases, independently of source rank.
`generatedAnswerCoverage`, `retrievalPassed`, and `generationPassed` distinguish
passage coverage from generated-answer and identifier-assertion failures.

Extra text surrounding a matching phrase does not fail the existing substring
check; paraphrases can still fail. Coverage does not verify semantic correctness
or unsupported additional claims. Rank-1 generation and pass/fail rules are
unchanged. Rerun the private benchmark to obtain these new fields; no document
re-ingestion is needed. The narrow additive R17 requires R5-R16 and is prepared,
not confirmed deployed. Tests remain in the company snapshot, outside the ZIP.

The live benchmark deliberately returns pytest status `1` when any case
fails. That is a strict quality result unless a traceback separately identifies
a database, schema, embedding, or model failure.

The private case file and generated report must not enter transfers or Git.
Reports written under
`/app/data/evidence_uploads/evaluation-reports/` persist in the named upload
volume. Copy one to the Git-ignored `backend/evaluation_reports/` directory
only when a checkout-local comparison copy is needed. A `/tmp` report is only
a container write diagnostic.

## Current boundary and next work

The P1-P3 controls and compact Rank-1 evaluator provide a measurable baseline.
Optional metadata filters already exist in R15. Normalized document lifecycle
capture and version enforcement are deferred for now. Conversational rewriting,
reranking, and claim-level grounding remain future work. A P4 change
should be selected from actual baseline failures rather than assumed complete.

For mixed-DOCX upload review, the September 7 resilience overlay makes category
suggestion failure non-blocking. Its deterministic section preview is only a
review aid; users still assign categories before ingestion.

Historical extraction, citation, graph-first, and temporary chunk-size details
remain preserved in the raw company handovers. The active embedding target is
Qwen3-Embedding-4B with `halfvec(2560)`; MXBai/1024 descriptions in raw notes
are historical.
