# RAG evaluator: what it tests and how it works

[Interview index](README.md) | [RAG design](rag-design.md) | [Operator evaluation guide](../../handover/quality/testing-and-search-evaluation.md)

The document-retrieval evaluator measures document retrieval
independently of ingestion changes, document refresh, and the live chat workflow.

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
| Content filtering/deduplication | Yes |
| Optional Postgres RRF, exact-term boost, or HTTP reranker | Yes when enabled in the same retrieval settings; keep a fixed baseline |
| Conversational retrieval context and evidence-sufficiency recovery | No; these run inside the agent workflow |
| Generated assistant answer or live verifier | No |
| LangGraph routing/tool selection or conversation rewriting | No |
| `searchKnowledge` and long-term memory retrieval | No |
| Parent/neighbor context expansion | Yes: three distinct anchors, window=1; cited children score separately, parent text is diagnostic |
| Graph correctness, browser rendering or abstention | No |
| Optional model relevance labeling | Yes when enabled; a separate judging stage, not answer generation |

A chat answer and an evaluator result can differ legitimately: the app may use
a different query, retrieve an active memory, expand context or execute graph
tools. Compare the actual query and evidence scope before diagnosing quality.

### Which ranking strategy is being evaluated?

The evaluator reuses the production retrieval service and its configured settings;
it does not assign its own lexical/vector weights.

| Retrieval path | Base ranking |
| --- | --- |
| OpenSearch | Equal-weight reciprocal rank fusion: `1 / (60 + vector_rank) + 1 / (60 + lexical_rank)`; an absent candidate contributes zero for that list |
| Postgres, default `EVIDENCE_RANKING_METHOD=legacy` | `0.6 * normalized_semantic_score + 0.4 * normalized_lexical_score`; each score is divided by the maximum for that signal among the candidates |
| Postgres, `EVIDENCE_RANKING_METHOD=rrf` | Equal-weight reciprocal rank fusion instead of the default weighted scores |

The RRF constant `60` smooths rank contributions; it is not a 60% vector weight.
The Postgres ranking setting does not change OpenSearch fusion. Weighted RRF
such as `0.6 / (60 + vector_rank) + 0.4 / (60 + lexical_rank)` would require a
code change; it is not the current OpenSearch formula.

Production filtering, deduplication and applicable document-profile bonuses also
affect results. Exact-term boosting and the HTTP reranker are disabled by default;
when enabled, the evaluator includes them. A successful reranker orders its bounded
candidate group by reranker scores; a failure preserves the prior ordering. Keep
these settings fixed when comparing runs and inspect actual backend/fallback
diagnostics: a fallback can change the ranking method being measured.

See the company [fusion code](../../company-context/company_code/backend/app/services/evidence/opensearch_trial.py)
and [retrieval service](../../company-context/company_code/backend/app/services/evidence/retrieval.py).
These describe the source snapshot; live configuration and deployment require
separate verification.

## One case from input to report

```mermaid
flowchart TD
    Cases[Private reviewed case file] --> Validate[Validate case contracts and select scope]
    Validate --> Query[Reviewed standalone query or original question]
    Query --> Search[One document search, at most ten results]
    Search --> Literal[Check literal phrases in ranked child text]
    Search --> Human[Score available human source/chunk labels]
    Search --> Judge[Optional cached AI relevance judgments]
    Search --> Context[Expand three anchors; window 1]
    Context --> Expanded[Score cited children separately; parent diagnostic]
    Expanded --> Report
    Literal --> Report[Detailed default or explicit compact report; separate errors]
    Human --> Report
    Judge --> Report
```

The module entrypoint is `app.evaluation_test.evidence_rag.runner`. `load_cases`
validates input before retrieval. The company factory in `retrieval.py`
constructs provider-neutral embeddings and the existing
`EvidenceRetrievalService`, rather than the ingestion service or chat agent.
The local runner uses the same lightweight adapter pattern with its own embedding
provider. Neither factory constructs text/ingestion/graph clients. Both expand
bounded context through the production service and keep initial metrics separate.
`evaluate_case` calls the selected retrieval service once. `metrics.py` owns detailed cutoff
metrics; `scoring.py` owns compact summary scores; `relevance/` owns optional
judging/cache behavior. See the [current company contract](../../company-context/company_code/backend/app/evaluation_test/evidence_rag/README.md)
and [source runner](../../company-context/company_code/backend/app/evaluation_test/evidence_rag/runner.py).

The report defaults to detailed output. Use `EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=0`
to disable expansion and `EVIDENCE_RAG_EVALUATION_AI_JUDGE=0` for the focused
benchmark. Embeddings and configured reranking remain allowed. Failed expansion
is partial diagnostic data, excluded from expanded averages, and returns nonzero.
See the evaluator README for the opt-in two-run comparison.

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
    "conversationHistory": [],
    "expectedSourceIds": [],
    "expectedChunkIds": [],
    "expectedCitations": [],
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
Keep the required source/chunk/citation arrays present, using empty arrays during
discovery; their identity metrics then stay unscored. The loader requires
`systemIds`, `filters`, `conversationHistory`, and all four expected-result arrays.
Optional chunk/citation IDs and `relevanceJudgments` add separate checks. A
judgment identifies a **source/chunk pair**, not just a filename. Invalid dates,
duplicate labels, empty phrases and unfinished placeholders are rejected.

## Coverage versus precision: completeness versus noise

**Coverage means: did we find all the information needed?**
**Precision means: how much of what we found is useful?**

There is a distinction between the informal chunking trade-off above and formal retrieval metrics.

Suppose there are 5 relevant chunks in your database.

Your RAG retriever returns 4 chunks, of which 3 are relevant.

Precision@4
75%
3 relevant / 4 retrieved

Recall@4
60%
3 relevant / 5 total relevant

Suppose the question is “How was Payment API fixed?” and the expected answer has two facts:

1. Increase the connection-pool limit.
2. Restart the workers.

You retrieve five chunks:

| Retrieved evidence | Coverage | Precision |
| --- | --- | --- |
| Two useful chunks contain both facts; three are irrelevant | 100% — both facts found | 40% — 2 of 5 chunks useful |
| All five discuss the pool-limit change; none mentions restarting | 50% — one fact missing | 100% — all five are relevant |

So **high coverage can still include lots of noise**, while **high precision can still miss an essential fact**.

In this evaluator, coverage specifically checks for reviewed expected phrases.
Precision uses human relevance labels, or separate optional AI labels, for the
retrieved chunks.

## Common scores for judging a RAG system

Use separate retrieval, answer, and operational measurements. A high retrieval
score does not prove that the generated answer is correct. Here, **K** means the
evaluated result cutoff; it is unrelated to the smoothing constant in RRF.
“Current” below refers to this document-retrieval evaluator, not every other test
or verifier in the application.

### Retrieval quality

| Metric | What it tells you / definition | Current evaluator |
| --- | --- | --- |
| Phrase Coverage@K | Fraction of distinct expected phrases found in the top K child texts | Yes; literal matching |
| Answer Hit@K / answer hit rate | Per case: 1 if all required phrases appear by K, otherwise 0; average across cases for a hit rate | Yes |
| Precision@K | Relevant returned items / K; higher means fewer irrelevant result slots | Yes; human labels, plus separate optional AI labels |
| Recall@K | Relevant items retrieved / all relevant items in the defined reference set | Yes; requires complete reviewed references and explicit labels at the cutoff; not automatic corpus-wide recall |
| Passage MRR | Mean of 1 / rank of the first relevant passage; miss = 0 | Yes, when human labels permit scoring |
| Answer MRR | Mean of 1 / first prefix rank covering every expected phrase; miss = 0 | Yes; project-specific complete-answer definition |
| nDCG@K | Rank-discounted relevance, normalized by the ideal ordering | Yes; binary human relevance labels with complete reviewed references; graded relevance is not implemented |
| MAP | Mean average precision: average Precision@rank at relevant hits, then average across queries | No; requires a defined relevant-item reference set |
| Source / Chunk / Citation Hit@K | Whether any reviewed expected identity occurs in the top K | Yes when the corresponding expected IDs are supplied |

Standard retrieval definitions are covered in [Introduction to Information
Retrieval, evaluation chapter](https://nlp.stanford.edu/IR-book/pdf/08eval.pdf).
The project's phrase coverage and complete-answer MRR are its own explicit
contracts, rather than interchangeable names for recall or ordinary passage MRR.
Ragas “Context Precision” variants can use rank-aware scoring; do not assume they
equal this project's relevant-count/K calculation. Compare the actual formula and
labels before comparing scores from different tools.

### Generated-answer quality

These require running answer generation and evaluating the resulting answer;
they are not scores produced by the current document-only benchmark.

| Metric | What it tells you / definition | Current evaluator |
| --- | --- | --- |
| Faithfulness / groundedness | Whether answer claims are supported by supplied evidence; a common claim-level form is supported claims / checked claims | No |
| Answer correctness | Whether the answer agrees with a reviewed reference or domain judgment | No |
| Answer relevance | Whether the answer addresses the user's actual question | No |
| Answer completeness | Whether the generated answer includes the required supported facts | No; distinct from retrieved phrase coverage |
| Citation precision / completeness | Precision: share of checked citations that support their associated claim; completeness: share of claims requiring evidence that have supporting citations | No; citation-ID hits do not measure entailment |
| Abstention precision / recall | Precision: share of abstentions justified by insufficient evidence; recall: share of insufficient-evidence cases correctly abstained on | No; negative retrieval cases alone do not test abstention |

Faithfulness and answer relevance address different failures: an answer may
faithfully repeat the wrong passage, or directly address the question with
unsupported claims. See the primary [Ragas faithfulness
definition](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/faithfulness/)
and [response-relevance definition](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/answer_relevance/).
Exact match and token-level F1 can supplement structured or short-answer checks,
but wording overlap alone does not prove factual support.

### Operational quality

| Metric | What it tells you | Current evaluator |
| --- | --- | --- |
| Latency p50 / p95 | Median and 95th-percentile elapsed time; distinguish retrieval from end-to-end answer latency | Search p50/p95 are reported; optional judge timing is separate |
| Failure rate and scored-case count | How often execution fails and how many cases actually contribute to each average | Errors and scored/unscored denominators are reported; keep them visible alongside scores |
| Cost per query / token usage | Resource cost of embedding, retrieval, reranking, generation, verification, and judging | No complete end-to-end cost score |

There is no universal “good RAG score.” Compare the same reviewed cases, K,
filters, labels, and judge rubric against a fixed baseline. Report quality
alongside failures, latency, and cost instead of collapsing everything into one
number. The current coverage, precision, and rank implementations are in
[`metrics.py`](../../backend/app/evaluation_test/evidence_rag/metrics.py) and
[`scoring.py`](../../backend/app/evaluation_test/evidence_rag/scoring.py).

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

### Complete reviewed references for Recall and nDCG

Add `"relevanceJudgmentsComplete": true` beside the case's `relevanceJudgments`
only when the complete relevant source/chunk reference set has been reviewed,
including relevant passages outside the returned top K. Labeling only the returned
results is not sufficient to make that assertion. The flag defaults to false.

Both metrics require the completeness flag, at least one positive reference,
and an explicit human label for every returned passage within the cutoff.
Otherwise the score is null with `incomplete_reference_set`,
`no_relevant_reference`, or `incomplete_labels`. Negative inspection cases are
`not_applicable`. With complete references, an empty retrieval scores zero.

Recall divides the number of distinct relevant retrieved source/chunk pairs by
the total number of reviewed positive pairs. Binary nDCG sums
`1 / log2(rank + 1)` for relevant results and divides by the ideal sum for
`min(K, total_reviewed_positives)` results. Duplicates occupy rank slots but earn
credit once; fewer returned results do not shorten the ideal ranking.

Reports expose `recallAtK`, `ndcgAtK`, and `passageMrrAtK` summaries with
scored/unscored case counts at each cutoff. AI judgments and retrieval scores do
not fill missing human labels. These metrics evaluate the asserted reference set;
they cannot establish that unreviewed corpus passages are irrelevant.

Negative `insufficient_evidence` cases are retrieval inspection only. A nonempty
result does not by itself prove a bad generated answer, and an empty result does
not measure abstention behavior.

## Why an AI judge is optional and separate

Optional AI precision uses compact relevance labels.
The judge normally uses the configured `AI_VERIFIER_MODEL`, with an optional
evaluator-only model override. It evaluates all returned passages up to K,
including those after the literal answer is already found.

Uncached unique passages are sent sequentially in batches of five: normally two
batches for ten passages. The prompt includes the question, expected facts,
passage text, headings and populated scope-related case context. Short IDs 1-5
replace real source/chunk identifiers in the prompt. The response contains only
`relevant`, `irrelevant` or `uncertain` labels. Backend validation requires exact
ID coverage and valid labels; it does not guarantee a correct semantic judgment.
There are no generated reasons or supporting quotes in the passage judge contract.

AI precision uses the same fixed K denominator but remains a separate metric
from human precision. An uncertain or failed judgment makes that case's AI
precision null. Empty retrieval scores zero without a judge call. Human labels
and the private case file are never overwritten by AI output.

The passage judge inherits the configured client's output budget instead of forcing 4,096
tokens. The reported company verifier budget was 16,384, not a universal default.
Known length truncation appears as `output_truncated`. Compact labels reduce
requested output; they do not guarantee that a reasoning model uses fewer tokens.

## Caches, early stopping and reports

The deterministic phrase scan stops at the first complete answer prefix in
compact mode. Search still runs once and returns the requested ranked set;
optional AI precision still checks the complete returned top K.

| Artifact | Purpose |
| --- | --- |
| Main report | Detailed passages/metrics and expansion by default; explicit compact output available |
| `<report-stem>.judge-details.json` | Private passage identities/text, labels, scores and judge errors |
| `.relevance-judge-cache.json` | Reusable validated model judgments |

Cache identity includes model/route, rubric, scope, question/expected facts and
exact passage inputs. The passage judge rubric is `passage-relevance-v2-labels`; older
rubric entries remain but are not reused. Failed batches are not cached;
uncertain judgments are cached. Changed inputs can invalidate entries even if
the report filename changes. Keep all private cases, reports and caches out of
Git and transfer packages.

With an explicit report file path set, the CLI writes the report without printing the full
report. Errors still go to stderr. Exit zero means execution completed, even if
quality is zero or the judge returned valid uncertainty. Invalid input, retrieval,
judge/cache or report-write failures produce nonzero exit. Partial deterministic
results may still have been saved. Check `generatedAt`: a host copy guarded by
shell `&&` may remain old when the container run fails.

Setting `EVIDENCE_RAG_EVALUATION_REPORT=-` instead streams JSON to stdout.
Diagnostics go to stderr, so the Coder shell can save the JSON directly into
the checkout. This mode requires `EVIDENCE_RAG_EVALUATION_AI_JUDGE=0` to avoid
container-side judge/cache artifacts. Use `EVIDENCE_RAG_EVALUATION_VERBOSE=1`
for full JSON or `0` for summarised JSON. An empty REPORT prints readable output.

## Commands after the matching evaluator is installed

From the company checkout, a deterministic baseline with verbose diagnostics:

```bash
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evaluation-reports/retrieval-expanded.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

To add AI precision, include `-e EVIDENCE_RAG_EVALUATION_AI_JUDGE=1` before
`backend`. Preserve the existing private case path/scope/model configuration.
For a one-case smoke run, create a separate private case file containing one
reviewed case and point `EVIDENCE_RAG_EVALUATION_CASES` at it. Setting
`EVIDENCE_RAG_EVALUATION_LIMIT=1` limits passages per case, not the number of
cases. Keep the intended K for a comparable judged run. Use the
[operator guide](../../handover/quality/testing-and-search-evaluation.md) for acceptance context.

To save full JSON directly into the company Coder checkout, run from its root:

```bash
mkdir -p backend/app/data/evaluation-reports && \
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=- \
  backend python -m app.evaluation_test.evidence_rag.runner \
  > backend/app/data/evaluation-reports/retrieval-full.json
```

The shell creates the workspace report; this command stores no report inside
the container and needs no copy step. Preserve the existing private case and scope
settings. Change VERBOSE to `0` for summarised JSON, and use a separate filename
for each comparison run. A failed command can leave an empty or partial file;
check the exit status and report contents before comparing scores. These commands
require the matching evaluator code to be installed in the running backend image.

## Testing conversational retrieval and coverage separately

The case loader records `conversationHistory` but `evaluate_case` does not use
it to construct the search query. Its actual selection is:

```python
query = str(case.get("standaloneRetrievalQuery") or case["question"]).strip()
```

Source: [cases.py](../../backend/app/evaluation_test/evidence_rag/cases.py).
The optional AI relevance judge also receives the original question and reviewed
expected facts, not the live agent's rewritten conversation or coverage assessment.
Use a clear question and explicit facts for meaningful passage judgments.

| Experiment | What it establishes |
| --- | --- |
| Reviewed standalone query in report | Whether the document retriever can find the required phrases for that query |
| Unchanged ambiguous fragment such as "How was it fixed?" | Retrieval for that fragment only; it does not test the live follow-up helper |
| Scripted conversational-retrieval tests | Query substitution, preserved explicit filters, coverage provenance, duplicate prevention and lookup budgets |
| Real multi-turn chat with actual model and stores | Whether the live route, query, tools, coverage decisions and final supported answer work together |

To assess the new conversation path, keep a known earlier user question, then
ask an implicit follow-up and an explicit topic change. Inspect the runner's
`retrievalContext`, actual `toolTrace` query, and `orchestrationTrace`. Test a
question requiring both a documented procedure and current graph impact, with
empty and failed source variants. Check that the writer exposes remaining gaps
and the verifier does not promote a document into current graph evidence.
The runner returns the coverage metadata; browser display of every diagnostic
is not established by that return shape.

Run the existing offline contracts from the repository root:

```powershell
.venv/Scripts/python.exe -m pytest backend/tests/test_evidence_rag_compact.py backend/tests/test_evidence_rag_metrics.py backend/tests/test_evidence_rag_ai_judge.py backend/tests/test_conversational_retrieval.py -q
```

Use the corresponding Python executable in your configured environment. These
tests inject retrieval/model doubles; they do not ingest company data or qualify
provider behavior. For a real local benchmark the module is
`python -m backend.app.evaluation_test.evidence_rag.runner`; use
`EVIDENCE_RAG_EVALUATION_CASES`, `EVIDENCE_RAG_EVALUATION_SCOPE`, and a new report
path. Local text/embedding clients must support the chosen models and stored
vector dimensions; a company Qwen setting alone does not adapt the local SDK.

**Interview answer:** "I separate retriever quality from orchestration quality.
The document benchmark searches documents once and measures literal fact coverage,
rank, and passage precision. I test conversation-aware queries and bounded
coverage recovery through the agent path separately. Neither an AI relevance
label nor a successful source lookup proves that the final claim is entailed."

## How to use it when changing RAG

1. Freeze questions, reviewed phrases, corpus, scope, K, model and rubric.
2. Run and retain a baseline, inspecting errors and actual passages.
3. Deploy content quality filtering and compare the unchanged corpus first.
4. Trial stored-document refresh on a selected source to isolate the chunking change; review
   citations and any affected chunk-based labels, then rerun evaluation.
5. Compare hit rate, coverage, answer MRR, precision and scored/error counts
   together. Test the same question separately through chat and its tool trace.

If the answer is absent from extracted/chunked text, fix source coverage or
ingestion. If present but ranked too low, examine query/filters/fusion before
testing a reranker. If retrieved passages are sufficient but the chat answer is
wrong, investigate routing, context composition and writer/verifier behavior.
Increasing a model size or relaxing expected phrases is not evidence of a
retrieval improvement.
