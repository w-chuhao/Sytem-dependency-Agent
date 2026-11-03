# RAG evaluator: what it tests and how it works

[Interview index](README.md) | [RAG design](rag-design.md) | [Operator evaluation guide](../../handover/quality/verification-and-evaluation.md)

Updated **27 October 2026**. The current evaluator is **document retrieval,
report v22**, delivered by R25-R28 on the company application baseline. R29
changes ingestion/retrieval quality; R30 refreshes existing documents. Neither
changes the scoring definition. One October 22 R28 smoke succeeded; a later
full-run judge/cache failure remains unresolved in the supplied evidence.

## The interview answer

> I evaluate retrieval separately from the chat agent. For each reviewed
> question, the runner makes one document search and examines up to ten ranked
> chunks. It measures whether the expected facts appear, how early their complete
> coverage is reached, and how much irrelevant evidence is returned. Literal
> coverage is deterministic; human passage labels and optional AI relevance
> judgments provide separate precision signals. Errors and unscored cases remain
> visible, so a good-looking average cannot hide failed searches or judge calls.

## What is and is not measured

| Component | Included? |
| --- | --- |
| Real document query embeddings and retrieval | Yes; normal configured backend/provider calls |
| OpenSearch BM25/vector candidate fusion | Yes when selected; actual backend/fallback diagnostics are recorded |
| Postgres visibility, lifecycle and filter checks | Yes, through the existing retrieval service |
| R29 filtering/deduplication | Yes if the deployed retrieval code contains R29 |
| Generated assistant answer or live verifier | No |
| LangGraph routing/tool selection or conversation rewriting | No |
| `searchKnowledge` and long-term memory retrieval | No |
| Parent/neighbor context expansion | No; only the returned child text is scored |
| Graph correctness, browser rendering or abstention | No |
| Optional model relevance labeling | Yes when enabled; a separate judging stage, not answer generation |

A chat answer and an evaluator result can differ legitimately: the app may use
a different query, retrieve an active memory, expand context or execute graph
tools. Compare the actual query and evidence scope before diagnosing quality.

## One case from input to report

```mermaid
flowchart TD
    Cases[Private reviewed case file] --> Validate[Validate case contracts and select scope]
    Validate --> Query[Reviewed standalone query or original question]
    Query --> Search[One document search, at most ten results]
    Search --> Literal[Check literal phrases in ranked child text]
    Search --> Human[Score available human source/chunk labels]
    Search --> Judge[Optional cached AI relevance judgments]
    Literal --> Report[Compact or verbose report and separate error counts]
    Human --> Report
    Judge --> Report
```

The module entrypoint is `app.evaluation_test.evidence_rag.runner`. `load_cases`
validates input before retrieval. The company factory in `retrieval.py`
constructs provider-neutral embeddings and the existing
`EvidenceRetrievalService`, rather than the ingestion service or chat agent.
`evaluate_case` calls that service once. `metrics.py` owns detailed cutoff
metrics; `scoring.py` owns compact summary scores; `relevance/` owns optional
judging/cache behavior. See the [current company contract](../../company-context/company_code/backend/app/evaluation_test/evidence_rag/README.md)
and [source runner](../../company-context/company_code/backend/app/evaluation_test/evidence_rag/runner.py).

## What goes in the private case file

A minimal illustrative case is:

```json
{
  "datasetName": "reviewed-document-questions",
  "datasetVersion": "1",
  "cases": [{
    "caseId": "timeout-recovery",
    "question": "How were the timeouts resolved?",
    "expectedOutcome": "answer",
    "systemIds": [],
    "filters": {},
    "expectedSourceIds": [],
    "expectedAnswerSpans": ["increased the pool limit", "restarted affected workers"]
  }]
}
```

`standaloneRetrievalQuery`, if supplied, replaces the question only for search.
Conversation history is retained as case context; the evaluator does not invoke
a rewriting model. Scope comes from the environment override, then dataset
scope, then `default-team`. Empty `systemIds` searches active documents across
that team. Supported filters are `documentType`, `lifecycleStatus` and exact ISO
`sourceDate`; these filters do not establish which document version is current.

Expected answer spans must be short, source-reviewed literal phrases. A reference
sentence assembled by a person or model may not occur verbatim in the document.
Source IDs can be omitted during discovery; their metrics then stay unscored.
Optional chunk/citation IDs and `relevanceJudgments` add separate checks. A
judgment identifies a **source/chunk pair**, not just a filename. Invalid dates,
duplicate labels, empty phrases and unfinished placeholders are rejected.

## Metrics with one example

Suppose rank 1 is a general incident overview, rank 2 contains
"increased the pool limit", and rank 3 contains "restarted affected workers".
Both phrases were reviewed against the original source.

| Metric | Result | Explanation |
| --- | --- | --- |
| Coverage@1 | 0 | Neither phrase is present |
| Coverage@2 | 0.5 | One of two distinct phrases is present |
| Answer Hit@3 | 1 | All required phrases have appeared by rank 3 |
| First complete-answer prefix rank | 3 | The prefix through rank 3 covers both facts |
| Answer reciprocal rank | 1/3 | A miss scores 0 |
| First single full-answer rank | None | No individual passage contains both facts |
| Source Hit@1 | Possibly 1 | The overview may be from the expected document without answering the question |

Matching ignores case and repeated whitespace. Each whole phrase must occur
inside one passage. Different phrases may appear in different passages; parts
of one phrase cannot be joined across boundaries. Duplicate normalized phrases
count once. A paraphrase can be a literal miss; contradictory/stale text can
still contain the expected phrase. These scores are not semantic correctness
or corpus-wide recall.

Answer MRR is the mean of case reciprocal ranks. Summary quality scores are
macro averages across eligible completed answer cases; negatives and execution
errors are excluded and counted separately. Cutoffs are 1/3/5/10 up to the
configured limit, plus a nonstandard limit such as 2 if selected. The default
and maximum limit are ten; one retrieval supplies every cutoff.

## Precision, missing labels and duplicates

Reviewed Precision@K is distinct relevant returned source/chunk pairs divided
by **K**, provided every returned pair inside that cutoff has a human label.
If only four passages are returned at K=10 and two are relevant, precision is
0.2. The verbose `precisionAmongReturned` diagnostic would be 0.5. Duplicate
identities consume slots but earn relevance credit once.

Missing labels produce **null**, not zero. A fully labeled result with no relevant
passages produces zero. Reviewed passage reciprocal rank identifies the first
human-relevant passage; it differs from literal complete-answer rank. Summaries
expose scored/unscored denominators. Do not compare two precision averages while
ignoring a large change in which cases were scored.

Negative `insufficient_evidence` cases are retrieval inspection only. A nonempty
result does not by itself prove a bad generated answer, and an empty result does
not measure abstention behavior.

## Why an AI judge is optional and separate

R27 added optional AI precision; R28 changed its response to compact labels.
The judge normally uses the configured `AI_VERIFIER_MODEL`, with an optional
evaluator-only model override. It evaluates all returned passages up to K,
including those after the literal answer is already found.

Uncached unique passages are sent sequentially in batches of five: normally two
batches for ten passages. The prompt includes the question, expected facts,
passage text, headings and populated scope-related case context. Short IDs 1-5
replace real source/chunk identifiers in the prompt. The response contains only
`relevant`, `irrelevant` or `uncertain` labels. Backend validation requires exact
ID coverage and valid labels; it does not guarantee a correct semantic judgment.
There are no generated reasons or supporting quotes in the R28 contract.

AI precision uses the same fixed K denominator but remains a separate metric
from human precision. An uncertain or failed judgment makes that case's AI
precision null. Empty retrieval scores zero without a judge call. Human labels
and the private case file are never overwritten by AI output.

R28 inherits the configured client's output budget instead of forcing 4,096
tokens. The reported company verifier budget was 16,384, not a universal default.
Known length truncation appears as `output_truncated`. Compact labels reduce
requested output; they do not guarantee that a reasoning model uses fewer tokens.

## Caches, early stopping and reports

The deterministic phrase scan stops at the first complete answer prefix in
compact mode. Search still runs once and returns the requested ranked set;
optional AI precision still checks the complete returned top K.

| Artifact | Purpose |
| --- | --- |
| Main report | v22 compact result/summary by default; verbose mode retains passage/metric diagnostics |
| `<report-stem>.judge-details.json` | Private passage identities/text, labels, scores and judge errors |
| `.relevance-judge-cache.json` | Reusable validated model judgments |

Cache identity includes model/route, rubric, scope, question/expected facts and
exact passage inputs. The R28 rubric is `passage-relevance-v2-labels`; older
rubric entries remain but are not reused. Failed batches are not cached;
uncertain judgments are cached. Changed inputs can invalidate entries even if
the report filename changes. Keep all private cases, reports and caches out of
Git and transfer packages.

With a report path set, the CLI writes the report without printing the full
report. Errors still go to stderr. Exit zero means execution completed, even if
quality is zero or the judge returned valid uncertainty. Invalid input, retrieval,
judge/cache or report-write failures produce nonzero exit. Partial deterministic
results may still have been saved. Check `generatedAt`: a host copy guarded by
shell `&&` may remain old when the container run fails.

## Commands after the matching evaluator is installed

From the company checkout, a deterministic baseline with verbose diagnostics:

```bash
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/retrieval-v22-baseline.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

To add AI precision, include `-e EVIDENCE_RAG_EVALUATION_AI_JUDGE=1` before
`backend`. Preserve the existing private case path/scope/model configuration.
Start with the one-case smoke procedure in the [R28 instructions](../../company-context/transfers/versions.md#company_evidence_rag_compact_judge_r28_2026-10-22)
before an expensive full judged run.

## How to use it when changing RAG

1. Freeze questions, reviewed phrases, corpus, scope, K, model and rubric.
2. Run and retain a baseline, inspecting errors and actual passages.
3. Deploy R29 filtering and compare the unchanged corpus first.
4. Trial R30 refresh on a selected source to isolate the chunking change; review
   citations and any affected chunk-based labels, then rerun evaluation.
5. Compare hit rate, coverage, answer MRR, precision and scored/error counts
   together. Test the same question separately through chat and its tool trace.

If the answer is absent from extracted/chunked text, fix source coverage or
ingestion. If present but ranked too low, examine query/filters/fusion before
testing a reranker. If retrieved passages are sufficient but the chat answer is
wrong, investigate routing, context composition and writer/verifier behavior.
Increasing a model size or relaxing expected phrases is not evidence of a
retrieval improvement.
