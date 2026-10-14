# RAG improvements and evaluation

## October 14 live evaluation and app diagnosis

The user confirms a live `reportVersion: 19` evaluation, reports only two
ingested documents, high Source Hit, literal phrase coverage `0.0417` at an
unspecified cutoff, and null passage relevance metrics. These figures do not
establish top-5 answer recall or a Docling failure. A separate app attempt
called system resolution and long-term memory recall; the user reports no
`searchUploadedEvidence` call and no browser answer. The request's final status
and complete non-sensitive trace are still needed. The recommended next work is
to compare one completed app evidence search with its R19 case, inspect 5-10
cases at ranks 5 and 20, and manually label a small passage subset before
considering OpenSearch. See the [dated handover](current-session-2026-10-14.md)
for exact observations, code boundaries, and next checks.

## October 13 current evaluator — retrieval-only report v19

The company snapshot now runs a retrieval-only benchmark. One search per case
returns all ranked passages; no answer-generation client is constructed.
Report v19 retains Source Hit@K, reviewed passage Precision@K and MRR@K,
and literal phrase coverage at supported cutoffs 1/3/5 plus the configured
limit. Missing labels remain unscored; metrics are macro-averaged across
answerable cases with explicit scored/unscored counts. Insufficient-evidence
cases appear separately for inspection, without an accuracy claim. A successful
run exits zero regardless of metric values; execution/input failures are nonzero.

Passages and their ranking scores appear once. Generated answers, generation
metrics, combined pass/fail, source MRR, and repeated Rank-1 diagnostics are
removed. Existing case files and environment variables remain readable.
Retrieval ranking, ingestion, live-chat routing, dependencies, and data remain
unchanged. Company deployment is unverified. Historical R18 reports/transfers
are retained. The current narrow additive transfer is
the folder `output/transfers/company_evidence_rag_retrieval_only_r19_2026-10-13/`, requiring R5–R18
or equivalent merged state. It contains five changed evaluator modules plus
file-first instructions and preflight, excludes tests/private data, and passes
local archive integrity and preflight checks. No live deployment is confirmed.

Use the company evaluator guide for current commands and schema:
[Current company evaluator guide](../../company_code/backend/app/evaluation_test/evidence_rag/README.md).


## October 13 evaluation findings and next steps

The user-provided anonymized R18 report had 25 cases and 0 strict passes. It is
historical R18 evidence, not a measured R19 outcome. In its owner example, all
uses of each fictional name refer to the same entity. The expected document
ranked first, but rank 1 said only "System Owner (ABC), ICA"; the passage with
the expected person's name ranked third (and appeared again at rank 4). R18
passed only rank 1 to its answer model, which abstained. The case demonstrates
that finding the correct document is weaker than finding the answer-bearing
passage. A hybrid ranking score of 1.0 is not an answer-confidence score.

R19 measures retrieval alone. Existing private `evaluation_cases.json` files
remain valid: `expectedAnswerSpans` provides literal phrase coverage without
any added labels. `sourceHit` uses expected document IDs. Passage `precision`
and `passageReciprocalRank` require manual `relevanceJudgments` for every
returned source/chunk pair inside the measured cutoff. Null means unmeasured;
a numeric zero means a measured miss. `scoredCaseCount` and
`unscoredCaseCount` identify the denominator for each summary metric. Summary
literal phrase coverage averages case scores and matches only normalized
wording, not semantic correctness. New or re-indexed chunk IDs need review
before reviewed relevance metrics can be scored again.

The next **planned retrieval-only improvement**, still absent from R19, is
Answer Hit@K, first complete-answer rank, and answer reciprocal rank. Compute
them automatically from the expected spans already in each case: all distinct
phrases must appear within individual passages by rank K; different phrases
may occur in different passages, but fragments cannot be joined across
passage boundaries. The first prefix covering all phrases sets the rank;
reciprocal rank is `1 / rank`, or zero if no prefix covers the answer. Keep
these phrase-based signals separate from reviewed Precision@K and passage MRR:
they can miss paraphrases or count stale/contradictory passages. Use a small,
fixed manually reviewed subset for trustworthy relevance checks. An AI
relevance judge is optional later, after comparing its labels with that subset;
its estimates must be identified as model judgments. Proper Recall@K remains
deferred until a relevant-passage reference set also accounts for missed
passages. R19 company rollout and live accuracy remain unconfirmed.

### Separate live app-answer investigation

The actual app answer in the sample said the owner was unavailable because
the Neo4j `System` node lacks an owner property. That comes from a different
execution path than the R18 document-only benchmark. The company snapshot's
deterministic evidence-intent terms include `maintenance`, `report`, and
`runbook`, but omit `owner`, so graph-only routing is plausible; it has not
been confirmed from the live trace. A separate app-answer task should inspect
`routeDecision`, `toolTrace`, evidence search arguments/results, and the final
answer context for the same owner question, then fix routing or grounding as
the trace warrants. A missing Neo4j owner property establishes only what the
graph records; a cited document may state ownership subject to date/version
checks. The retrieval-only R19 benchmark does not test LangGraph routing or
live-chat answers. No app-answer change is part of the current RAG work.

## Historical October 12 R18 metric reporting

R18 extends the existing private report command with reviewed passage
Precision@K, combined retrieved phrase coverage, Rank-1 context coverage,
generated-answer phrase coverage and passage reciprocal rank. Optional
`relevanceJudgments` label each source/chunk pair explicitly; missing or
incomplete judgments produce null precision. Full text, scores, relevance and
generation-context membership appear per rank. Macro summaries are grouped
by K and expose scored/unscored counts. Legacy source-recall keys remain
any-expected-source hit rates; the console now names that distinction.

Coverage is literal phrase matching, not semantic correctness or faithfulness.
Rank-1 generation and pass/fail remain unchanged. The additive three-file
transfer requires R5-R17; no re-ingestion or model/dependency change is needed.
Tests and private data/reports stay outside the ZIP. See
[R18 instructions](../../output/transfers/company_evidence_rag_precision_coverage_r18_2026-10-12/README.md).
This is prepared source, not confirmed company deployment or measured accuracy.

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

## Historical R9–R18 Rank-1 document-answer evaluator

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
