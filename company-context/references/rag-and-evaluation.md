# RAG improvements and evaluation

## Planned document replacement and retention

The [handover plan](../../handover/roadmap/document-versioning.md) specifies
explicit whole-file replacement, automatic embeddings and scoped search updates,
current-version guards, and one current plus two historical versions by default.
Referenced history is protected from cleanup. This is planned work, distinct from
existing stored-original refresh and projection-only reindex; no runtime change,
mapping update, reprocessing, or deletion is performed by the documentation package.

## November 19: reviewed learning and preview-only overviews

R44 removes document-to-memory promotion while retaining explicit temporary AI
overviews and company multi-source selection. New reusable learning needs two
independent incident cases, a conditional pattern needs three, or an undocumented
outcome needs an attributed concrete user statement. Backend admission and explicit
human source/novelty/case confirmations govern activation; passing evaluations stay
pending_review. Legacy rows remain stored but excluded from ordinary recall/indexing
until re-curated. Documents are searched independently, with at most two approved
memories per question and bounded conditional original-source access. Existing JSONB
and statuses are reused; no migration or provider/dependency change.

Authentication/authorization remains future-team implementation, now specified in
handover: company-approved identity, backend-derived user/team scope, permissions
across APIs/tools/jobs, review ownership, audits and cross-team tests. Browser IDs
still provide attribution, not trusted identity or permission.

Verified offline: 638 local backend tests passed (2 skipped); 732 company backend
tests passed (9 skipped); both frontend variants passed 26 tests, typecheck and
production build. Company frontend used an isolated local copy with installed local
dependencies. Live model semantics, private-registry/container parity and rollout
remain unverified. No private production logs/data or live model/database calls used.
[Transfer instructions](../transfers/company_evidence_reviewed_memory_r44_2026-11-19/README.md) list exact destinations and rebuild/acceptance steps.
The company snapshot is synchronized, preserving provider clients and semantic
session selection. Exact candidate uncommitted; no identifying commit/tag. Prepared,
not confirmed sent, copied or deployed. Prior R42/R43 artifacts remain unchanged.

## Bounded context after retrieval

The R42 candidate bounds what the agent, writer and final verifier receive from
existing retrieval results. Citation IDs, historical labels and coverage markers
survive selection; omitted data is explicit. It adds no searches, ingestion,
ranking changes or evaluator metrics. Existing R39-R41 evaluator work remains
independent. Offline context-contract tests do not establish live retrieval or
answer quality; see the [source contract](../company_code/docs/ai/current-graph-chat.md#bounded-context-assembly).

## November 17: cleaner evaluator report

Local and company candidates now share a concise overall summary in full/compact
modes. Full cases show cutoff metrics then text/source/chunk IDs, with additional
cited children deduplicated separately. Existing search and expansion scoring
remain separate. Optional reviewed Recall/binary NDCG require complete positive
references and explicit returned-prefix labels; missing labels remain null.
No generated-answer metrics or additional model calls. Schema identifier 24.

Company snapshot and coupled operator guides are synchronized. Local tests:
173 passed, 2 skipped; company: 179 passed, 2 skipped. Private/live checks skipped.
R41 is a narrow overlay on R39/R40; backend rebuild after manual file copy.
Prepared only; live copy, sending, deployment and corpus quality unverified.


## November 17: direct workspace report output

The user's intended location is the Coder checkout folder, not /app inside a
container. REPORT=- streams JSON; `> backend/app/data/evaluation-reports/...json`
in the host shell creates the file directly. Logs/errors remain on stderr.
Use VERBOSE=1 for full JSON and 0 for summary. Streaming rejects AI judging to
avoid container-side artifacts. See the operator guide's ready commands.

## November 17: concise evaluator operation

Use the [operator guide](../company_code/handover/quality/document-retrieval-evaluator.md)
for the full/summary print commands and variable table. VERBOSE=1 plus empty
REPORT prints the full test; VERBOSE=0 plus empty REPORT prints the summary.
Saved examples use `/app/data/evaluation-reports/`, outside the upload volume.
Export reports before container recreation when needed. Detail selection changes
reporting only, not retrieval settings. No evaluator behavior or app code changed.

## November 17: retrieval evaluator report v23

Operator instructions now live in the dedicated
[handover evaluator guide](../company_code/handover/quality/document-retrieval-evaluator.md),
covering detailed/compact reports, search-only/context comparisons, fields,
metrics and failures. Handbook R10 packages only five changed documentation
pages; R39 runtime remains separate. Both report modes explicitly disable AI
judging in the documented focused commands.

The local/company candidate now uses lightweight document-retrieval adapters
and defaults to detailed reports. One top-ten search is followed by expansion
of three distinct anchors (window=1), without agents or generation. Initial
metrics remain separate from expanded cited-child coverage; parent-only matches
are diagnostic. Query embeddings and configured reranking remain enabled.
Use AI_JUDGE=0 for the focused run; optional legacy judging stays opt-in.
See the [v23 contract and two-run comparison](../company_code/backend/app/evaluation_test/evidence_rag/context-evaluation.md).
Expansion errors preserve baseline metrics, exclude partial expanded scores and
return nonzero. The narrow [R39 evaluator transfer](../transfers/company_evidence_rag_context_evaluator_r39_2026-11-17/README.md) is prepared; sending and deployment
remain unverified. No corpus refresh or migration occurred.
Older v22 sections below describe their dated baseline. Live corpus freshness,
model behavior and quality changes remain unverified.

## November 6: explanation for non-simple investigations

R38 requests evidence-based aiExplanation for non-simple investigation/explanatory
answers, beyond recommendations; simple lookups keep it empty. Requested recovery
steps remain in answer. UI heading is AI explanation. Local/company prompts and
V5 docs synchronized, preserving company-specific context/provider behavior.
No V6, new validator or tests; syntax, local TypeScript and package checks passed.
Live compliance/deployment unverified. R38 carries R37 prompts plus the UI label.


## November 6: question-specific answer-layout prompts

Evidence R37 aligns the tool-agent brief, writer and verifier instructions for
outage-impact and next-step/recovery questions. Requested actions remain in answer;
ordinary lookups stay concise. Only the two prompt constants files change.
No universal schema/validator or V6 behavior added. Local/company sources and V5
documentation are synchronized. No new tests or test runs, per user instruction;
syntax/provider/package checks passed. Live output/deployment remains unverified.


## November 6: V6 withdrawn, suggestion only

The user requested complete removal of the V6 implementation. Current local and
company source retain V5 conversational retrieval/evidence sufficiency and the
existing answer verifier, plus the later historical-incident prompt amendment.
Claim-block enforcement, advisory/verification labels, response feedback,
feedback migration source and the separate investigation evaluator were removed.
V6 is now only an [optional future suggestion](../../docs/ai/claim-grounding.md),
not a retrieval-quality improvement or current deployment requirement.

Use the R36 rollback handoff after live source comparison if R34 was installed.
No data deletion or SQL rollback is needed; a previously created feedback table
can stay unused. Keep templates/model budgets and existing source/index data.
The original R34 preparation and test results remain historical; its cancelled
package is retired. See [operator steps](../../handover/code-changes.md#return-to-v5-after-the-withdrawn-v6-candidate)
and [the current revision ledger](../transfers/versions.md).

## November 4 V5 conversational retrieval candidate

Subsequent prompt amendment in local/company `REASONING_MODEL_PROMPT`:
outage-impact answers include supported prior-incident context and finish with
history-backed troubleshooting/recovery suggestions; next-step answers give
the suggestions directly. Missing historical evidence stays explicit. The
amended company constants are not in the earlier R33 ZIP. Both pipeline suites
passed (12 tests each); live model behavior remains unverified.

[Evidence R33](../transfers/versions.md#company_evidence_v5_conversational_r33_2026-11-04)
adds bounded follow-up query context, original/derived query traceability and
structured coverage of answered parts, missing parts and execution failures.
Coverage recovery uses registered read-only tools, avoids duplicate calls,
respects global budgets and allows at most two extra lookups. Documents and
historical memory do not establish current dependency facts. Company JSON
parsing, diagnostics and model-selected session context are preserved.

At R33 packaging, the snapshot and narrow seven-file transfer were synchronized; 156 offline tests
passed. No ingestion, ranking, evaluator, provider or index contract changed.
R32 and its prerequisites plus chat-continuity R1/R3 remain required. Sending,
live deployment, model behavior and quality gains remain unverified. Provenance
validation does not establish claim-level entailment; that is only a future V6 suggestion, not current functionality.

R31's [manual-copy deployment guide](../../handover/code-changes.md#r31-manual-file-copy-update)
covers saved-review invalidation through R30. Saving review alone leaves existing
indexed chunks unchanged: dry-run/apply one source, then dry-run again for
stability, retaining its scope options. New uploads use saved review during
confirmed ingestion. R25-R28 evaluator behavior remains separate; successful
deployment and retrieval-quality improvement remain unconfirmed.

## November 2 chat context and memory-status boundary

The user-reported APS follow-up became generic within the same chat. This is
not evidence that Postgres long-term memories were deleted or that OpenSearch
recall failed. The prepared fix uses model-selected short-term retrieval before
normal routing; it does not reindex, restore records or change the evaluator.
See [the November 2 handover](../archive/sessions/current-session-2026-11-02.md#chat-continuity-symptom-source-findings-and-final-decision)
for chat-continuity R1/R3, model-call cost/fallback, review/queue semantics and
outstanding live diagnostics. The saved-chat display issue is separate and
addressed by workspace R4, also recorded there.

## November 2 refresh failure and command interpretation

User output reports three sources and three conversion failures during apply;
this is not a successful refresh or a retrieval-quality measurement. Host
Docling startup was subsequently blocked by the confirmed CRLF requirements
mismatch. See [incident evidence](../archive/sessions/current-session-2026-11-02.md) and the
[refresh guide](../../handover/code-changes.md#reprocess-existing-documents-after-processing-or-review-changes).
Dry run is optional and read-only. Zero failures in a dry run does not establish
successful conversion; for apply, inspect each source's completed/skipped status.

## October 27 stored-document refresh and documentation checkpoint

R30 now provides the previously separate controlled reprocessing candidate:
`python -m app.rag_refresh` with default/dry-run, explicit apply, scoped source
selection and document projection-only repair. It requires R29 and the earlier
company application baseline. It reuses stored originals/caches, fingerprints
processing versions, preserves source identity/associations and checkpoints
pending search reconciliation. Referenced changed chunks and ambiguous selected
sections stop for review. No routine clearing, manual upload, converter reinstall
or container restart runs; installing new code still needs image rebuild/recreation.
Vector migrations, automatic citation remapping and deleted-source recovery remain
outside this revision. See [R30 operations](../../handover/company/operations.md#stored-document-refresh-r30)
and the [October 27 checkpoint](../archive/sessions/current-session-2026-10-27.md).

The current evaluator remains R25-R28/report v22; R29/R30 do not redefine its
scores. Its default/maximum K is ten. The [new interview walkthrough](../../docs/interview/rag-evaluator.md)
and [updated handover](../../handover/quality/testing-and-search-evaluation.md)
explain deterministic phrase/rank checks, human/AI precision, caches and failure
semantics. R30's 132-pass/six-skip offline suite does not establish live integration
or benchmark improvement. One October 22 R28 smoke succeeded; the separate full-run
judge/cache error remains unresolved. Earlier sections below retain dated history.

## October 22 incident diagnosis and R29 content-quality candidate

The user supplied a successful report-v22 R28 one-case smoke result: literal
answer rank 2, coverage 1, answer MRR 0.5, AI precision 0.4, OpenSearch without
fallback and no judge/cache errors. A subsequent full run exited 1 with the
generic judge/cache failure; its detailed cause remains pending diagnostics.

A supplied incident case used a handwritten evaluator query while the
fresh-session app searched the original question through searchKnowledge.
The app retrieved restoration/verification passages plus an active memory that
the document-only evaluator omitted. The evaluator's compound reference sentence
also differs from the source's separate Resolution facts. Its top ten contained
heading/date fragments. The source has conflicting closure/stability durations;
do not silently replace reviewed truth with an AI answer or verifier approval.
The final app answer text was not included in the trace, so its correctness is
not independently scored here. Names in supplied excerpts were anonymized.

[R29](../transfers/versions.md#company_evidence_content_quality_r29_2026-10-22)
addresses ingestion/retrieval noise first: known heading prefixes, standalone
report titles, context-only fragments, conservative same-location duplicates,
grouped prose and intact overlap. Preparation versioning preserves cached
selection semantics; identical uploads still reuse old evidence. R29 changes
no evaluator score, case file, chat routing, provider or stored document. Compare
retrieval on the unchanged corpus before separately trialing newly prepared
documents. Semantic fact coverage, app evaluation, reranking and controlled
existing-source reprocessing remain separate next work. No live R29 deployment
or improvement over the reported 6/24 hit baseline is claimed.

For the consolidated session decisions, observed R27 failure, R28 verification,
report-copy behavior and pending one-case company check, start with the
[October 22 handover](../archive/sessions/current-session-2026-10-22.md). The compact five-passage,
label-only approach below is the final choice; the discussed two-passage
alternative was not implemented.

## October 22 compact AI judging R28 prepared

The user-provided R27 run selected `qwen3-5-122b` and recorded 30 failed model
batches out of 46, zero cache errors and about eight minutes of judge time.
A one-batch diagnostic confirmed `finish_reason=length` with the evaluator's
explicit 4,096-token override; the user reports a configured verifier budget
of 16,384. This establishes truncation for that diagnostic request, not every
failed batch or a successful rollout of the fix.

The additive [R28 transfer](../transfers/versions.md#company_evidence_rag_compact_judge_r28_2026-10-22)
requires R27 and replaces only the relevance contract/service. It removes the
output override and sends compact label-only output with short IDs in batches
of five, still scoring all top ten. No generated reasons/quotes or quote checks.
The new `passage-relevance-v2-labels` rubric preserves but does not reuse old
cache entries; known truncation becomes `output_truncated`. Private case files,
human precision and deterministic scores remain compatible. 110 local and 116
company tests pass; two private/live checks skip in each. Use the packaged
one-case smoke command before another full benchmark. Live model quality and
company deployment remain unverified.

## October 22 optional AI precision R27 prepared

Report v22 adds compact macro coverage, answer MRR and separate human-reviewed
and optional AI-estimated precision. One top-ten search and short hit ranks
remain. AI precision judges all returned passages, even after a phrase hit,
using the configured verifier in batches of five, with validated evidence
quotes and private cached judgments. No case edits or new dependencies are
required. Human labels and deterministic scores remain independent.

The additive [R27 transfer](../transfers/versions.md#company_evidence_rag_ai_judge_r27_2026-10-22)
requires R26/R25 and their documented prerequisites; ten production files,
including a narrowly adjusted provider-neutral text client, are packaged.
101 local and 107 company tests pass; two private/live checks skip in each.
No live model judging, measured AI quality or company rollout is established.
Earlier evaluator entries below describe historical preparations.

## October 21 compact report R26 prepared

Report v21 defaults to compact per-case results: hit rank, or checked ranks and
missing phrases. One search returns at most ten passages; the evaluator stops
reading passage text once all expected phrases have been found. It does not
retry queries or change backend ranking. Default limit is now ten.
EVIDENCE_RAG_EVALUATION_VERBOSE=1 retains full reviewed metrics and passage
diagnostics. With a report path set, the CLI writes only the file while
execution errors go to stderr. 62 company tests pass; two checks skip.
The narrow [R26 transfer](../transfers/versions.md#company_evidence_rag_compact_report_r26_2026-10-21)
requires R25 and preserves its company adapter/validation. Existing private
cases remain supported. This is prepared source, not confirmed live deployment
or measured semantic accuracy. Earlier R25/v20 entries below are historical.

## October 20 document-only evaluator R25 prepared

The company evaluator now implements report v20 with Answer Hit at available
1/3/5/10 cutoffs, first complete-answer prefix rank, answer reciprocal rank,
source/chunk/citation hits, reviewed precision/passage MRR and literal phrase
coverage. Default five, maximum ten. Complete phrases match inside individual
passages; distinct phrases may occur in different passages. Missing labels stay
unscored; negatives are retrieval inspection only. Backend/fallback/latency
and errors are separate from quality. The old R19 metric proposal below is now
implemented in this prepared candidate, not confirmed deployed.

The company factory constructs only provider-neutral embeddings and the existing
EvidenceRetrievalService through an evaluator adapter. It does not construct
text/ingestion clients, call shared knowledge search, expand parents, run
LangGraph or generate answers. Existing cases and filters remain supported.
50 focused tests pass, two private/live checks skip. R25 changes only five
evaluator production paths; see the
[file-first transfer guide](../transfers/versions.md#company_evidence_rag_answer_hit_r25_2026-10-20).
The snapshot still predates live R22–R24 application source; those prerequisites
must be retained. Live rollout and accuracy remain unverified.

## October 20 shared retrieval verified for one request

The latest live `searchKnowledge` trace returned cited document passages and an
active memory, with `documentBackend: opensearch` and `memoryBackend: opensearch`.
Document diagnostics show lexical/semantic candidates and RRF; no fallback was
logged. This supersedes the earlier memory-only routing observation below.
Postgres remains authoritative; direct `recallLongTermMemory` keeps its existing
Postgres/pgvector path. See [the dated evidence](../archive/sessions/current-session-2026-10-20.md).

The user reports completing backfill, but full corpus counts were not supplied.
Search availability is demonstrated; retrieval quality still needs reviewed cases.
The first document result was a heading, while the memory contained the detailed
incident narrative. Check answer-bearing ranks, direct citation support and the
final answer rather than treating verifier approval as factual validation.

## October 19 shared-search projection repair

R23 adds a separate active-memory OpenSearch projection to the document index,
while Postgres remains authoritative. Later live logs show the CA-file mount
being repaired, `evidence-chunks-v1` being created, and the R23 memory backfill
failing on an import cycle. R24 is a prepared fix; live application and index
population have not been verified. Use the
[backfill runbook](../../docs/app/opensearch-trial.md#backfill-reingestion-and-postgres-repair)
to repair missed projections from Postgres. Reingestion does not fix the import
cycle, and clearing Postgres is not required for projection repair.

## October 19 runtime-log interpretation

The latest captured chat is not an uploaded-evidence retrieval test. Its tool
trace called `resolveSystemReference` and `recallLongTermMemory`, then returned
HTTP 200; `searchUploadedEvidence` was absent. That earlier memory-recall tool
used Postgres/pgvector, so this request neither proves nor disproves OpenSearch
evidence retrieval. The memory log's `fallback_used: false` is unrelated to the
OpenSearch/Postgres evidence fallback.

OpenSearch reached green and created a `top_queries-*` index, which establishes
that the node was operating. It does not establish application indexing because
the configured evidence index is `evidence-chunks-v1`. Successful ingestion and
retrieval remain acceptance checks: inspect evidence-worker, verify the evidence
index document count, call `/api/evidence/search` directly, and require returned
diagnostics `searchBackend: opensearch` and `rankingMethod: rrf`. See the
[October 19 handover](../archive/sessions/current-session-2026-10-19.md).

## October 16 current OpenSearch RAG implementation

Uploaded-document retrieval now uses OpenSearch as the primary search engine
when configured. The backend issues BM25 and filtered Faiss HNSW vector
candidate searches, combines the two rankings with reciprocal rank fusion, and
then rechecks scope, lifecycle, filters, and citation text in Postgres. Postgres
remains authoritative and provides the comparison/error-fallback path. Parent
and child passages are stored in Postgres; `getEvidenceContext` expands a
retrieved child with bounded parent context. Long-term memory remains on
Postgres/pgvector, and no cross-encoder reranker is implemented yet.

New ingestion writes authoritative Postgres records and projects active chunks
to OpenSearch whenever an OpenSearch URL is configured. Existing chunks can be
linked to parents and projected with the two backfill commands supplied by R22.
If the operator clears the evidence tables and reingests everything instead,
use a fresh OpenSearch index name because clearing Postgres does not delete
stale index documents. Evaluate the current OpenSearch path with the same R19
cases and reviewed answer-bearing ranks; also test live LangGraph tool choice,
because the retrieval-only evaluator does not prove that chat calls
`searchUploadedEvidence`.

The user reports that the OpenSearch image builds, and later logs show its node
reaching green. Evidence-index creation, projection/reingestion, and
OpenSearch-backed query results remain unverified. See the
[October 19 handover](../archive/sessions/current-session-2026-10-19.md) for the latest boundary.

## October 14 live evaluation and app diagnosis

The user confirms a live `reportVersion: 19` evaluation, reports only two
ingested documents, high Source Hit, literal phrase coverage `0.0417` at an
unspecified cutoff, and null passage relevance metrics. These figures do not
establish top-5 answer recall or a Docling failure. A separate app attempt
called system resolution and long-term memory recall; the user reports no
`searchUploadedEvidence` call and no browser answer. The request's final status
and complete non-sensitive trace are still needed. The recommended next work is
to compare one completed app evidence search with its R19 case, inspect 5-10
  cases at ranks 5 and 20, and manually label a small passage subset as the
  baseline for the current OpenSearch path. See the [dated handover](../archive/sessions/current-session-2026-10-14.md)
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
the folder `company-context/transfers/company_evidence_rag_retrieval_only_r19_2026-10-13/`, requiring R5–R18
or equivalent merged state. It contains five changed evaluator modules plus
file-first instructions and preflight, excludes tests/private data, and passes
local archive integrity and preflight checks. No live deployment is confirmed.

Use the company evaluator guide for current commands and schema:
[Current company evaluator guide](../company_code/backend/app/evaluation_test/evidence_rag/README.md).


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
[R18 instructions](../transfers/versions.md#company_evidence_rag_precision_coverage_r18_2026-10-12).
This is prepared source, not confirmed company deployment or measured accuracy.

The long-term strategy is documented in
[Future RAG improvements](../../docs/future-rag-improvements.md). The current evaluator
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
