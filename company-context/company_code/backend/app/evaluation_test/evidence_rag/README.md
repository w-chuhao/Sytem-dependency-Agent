# Document Retrieval Evaluation

The evaluator measures uploaded-document retrieval through the company's
existing OpenSearch-first EvidenceRetrievalService, including Postgres validation and
fallback. It makes one search per case, followed by bounded context expansion.
It does not generate an answer, replay LangGraph, search memories, or run a
conversation. Normal query embeddings are still required. AI passage relevance judging is optional (see below).

The default and maximum retrieval limit are **10 passages per question**, not
10 test cases. One search supplies all metric cutoffs in both modes.

## Context expansion and live comparison

Default policy: expand three distinct initial anchors with window=1. Only cited
child passages score; parent text is diagnostic. Initial ranked-search metrics
remain unchanged. See [context scoring and comparison commands](context-evaluation.md)
for expanded metrics, errors, non-secret run provenance and configuration.
Set `EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=0` for a search-only baseline and
`EVIDENCE_RAG_EVALUATION_AI_JUDGE=0` for the focused no-generation benchmark.

## Compact output (explicit VERBOSE=0)

With context disabled, a compact hit contains its case ID, status, and first complete-answer rank:

```json
{"caseId": "timeout-resolution", "status": "hit", "hitRank": 3}
```

A miss identifies how many available passages were checked and what is missing:

```json
{"caseId": "timeout-resolution", "status": "miss", "checkedRanks": 10, "missingAnswerSpans": ["restarted workers"]}
```

Distinct phrases may be found in different passages; a phrase cannot be joined
from fragments across boundaries. A hit is literal phrase coverage, not a
semantic correctness claim. If only three passages are returned, a miss says
three checked, with no additional search. Negative cases use `inspection`
rather than claiming abstention accuracy. Errors remain explicit.

The short summary contains hit/miss/error counts, Answer Hit at available
cutoffs, backend counts and fallback count, plus these macro averages:

| Summary field | Meaning |
| --- | --- |
| `hitRate` | Fraction of completed answer cases with all expected phrases found. |
| `coverage` | Average fraction of distinct expected phrases found. |
| `answerMrr` | Average 1 / first complete-answer prefix rank; zero for misses. |
| `reviewedPrecisionAtK` | Human-reviewed distinct relevant passage IDs / K. |
| `aiPrecisionAtK` | Optional, separate AI-estimated relevant passage IDs / K. |

All scores range from 0 to 1; higher is better. Errors and negatives are
excluded; `scoredAnswerCases` gives the hit/coverage/answer-MRR denominator.
Precision exposes scored/unscored and uncertain/error case counts. Missing
human labels leave human precision null. Use answer MRR as the primary ranking
comparison alongside hit rate, coverage and precision. No blended score is
introduced. Two relevant passages with K=10 score 0.2 even with fewer returns.
Compact hits retain only their first hit rank.

Set `EVIDENCE_RAG_EVALUATION_VERBOSE=1` for the full report: overall summary, per-case metrics,
then initial ranked passages and additional cited children. Each passage contains
only sourceId, chunkId and text. Array order is search rank; additional children
are deduplicated against initial and earlier expanded IDs. Detailed output is the default; set it to `0` for compact output. When
`EVIDENCE_RAG_EVALUATION_REPORT` is a file path, the CLI writes it silently;
execution errors still go to stderr. Without a report path, the console shows
the selected compact or detailed format.

## Existing test cases

Keep your private `evaluation_cases.json` in this directory or set
`EVIDENCE_RAG_EVALUATION_CASES` to another file. Private cases and reports must
remain outside Git and transfers. The checked-in sample is an optional template;
it is not required to run a private case file.

Existing case files remain valid:

```json
{
  "datasetName": "operations-document-retrieval",
  "datasetVersion": "1",
  "cases": [{
    "caseId": "timeout-resolution",
    "question": "How were the Payments timeouts resolved?",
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

- Replace expected phrases with short facts reviewed against your documents.
  They are literal phrases, not full reference answers.
- Leave `expectedSourceIds: []` while discovering the right document. Inspect
  returned IDs, review the source, then add confirmed IDs. Unlabelled source-hit
  metrics stay null; phrase metrics still work.
- Optional `expectedChunkIds` and `expectedCitations` enable separate ID-hit
  metrics. A citation is a `{"sourceId": "...", "chunkId": "..."}` pair.
- `systemIds: []` searches all active evidence in the configured team scope.
  Nonempty values apply the existing source/system filter.
- `filters` continues to support `documentType`, `lifecycleStatus`, and exact
  ISO `sourceDate`. Values must exist in source metadata or the service's
  existing fallbacks; they do not establish document currency.
- Optional `standaloneRetrievalQuery` supplies a reviewed search query.
  No automatic conversation rewriting is evaluated.
- `answer_with_graph_context` cases evaluate only their document-retrieval
  component. No graph correctness is established.
- `insufficient_evidence` cases leave expected IDs, citations, and phrases empty.
  Their results use an inspection outcome. Related results
  do not automatically prove an incorrect answer; abstention is not tested.
- Memory-specific fields are not needed for this document-only evaluator.

For reviewed precision and passage MRR, optionally label returned source/chunk
pairs:

```json
"relevanceJudgments": [
  {"sourceId": "source-1", "chunkId": "overview", "relevant": false},
  {"sourceId": "source-1", "chunkId": "resolution", "relevant": true}
]
```

Label every returned item within the cutoff being scored. Missing labels yield
null, not zero. Labels are matched by both source and chunk; re-indexing can
require review. Duplicate labels, invalid dates, blank phrases, and unfinished
placeholder values are rejected before a live run.

### Complete references for Recall and NDCG

Optionally add `"relevanceJudgmentsComplete": true` beside `relevanceJudgments`.
This asserts the complete relevant passage set for the case has been reviewed,
including relevant passages outside the returned top K. Omitted means false.
Do not set it true simply because the first ten results have been labelled.

Recall/NDCG require that flag, at least one positive reference, and explicit
labels for every returned passage within the cutoff. Otherwise they are null
with `incomplete_reference_set`, `no_relevant_reference`, or `incomplete_labels`.
Inspection cases use `not_applicable`. Fully reviewed empty retrieval scores zero.
Duplicates consume rank slots but earn credit once. Fewer results do not shorten
NDCG's ideal ranking. Boolean labels give binary rather than graded NDCG.
No AI labels or retrieval scores fill missing labels. Faithfulness and answer
correctness are not measured because no answer is generated.

## Metrics and interpretation

Cutoffs are 1, 3, 5, and 10 up to the configured limit. A nonstandard limit such
as 2 is also included as its own cutoff. A single search supplies all cutoffs.

Full cases contain numeric `metricsByK` and `unscoredReasons` for null scores.
Both modes use the same compact overall summary. Existing answerHitAtK,
answerMrr, coverage and reviewedPrecisionAtK retain their definitions.
New recallAtK, ndcgAtK and passageMrrAtK summaries contain macro means and
scored/unscored case counts at each cutoff. Search errors are counted separately.

| Metric | Meaning |
| --- | --- |
| `answerHitAtK` | 1 if every distinct expected phrase appears by K; otherwise 0. |
| `retrievedPhraseCoverageAtK` | Fraction of distinct required phrases found by K. |
| `answerReciprocalRankAtK` | 1 / earliest prefix rank covering every phrase; 0 for a measured miss. |
| `sourceHitAtK` | Any reviewed expected source occurs by K. Null without source labels. |
| `chunkHitAtK` | Any expected chunk ID occurs by K. Null without chunk labels. |
| `citationHitAtK` | Any expected source/chunk citation pair occurs by K. Null without citation labels. |
| `precisionAtK` | Distinct relevant returned items / K; requires complete reviewed labels. |
| `passageReciprocalRankAtK` | 1 / first reviewed relevant rank; 0 for a fully judged miss. The case average is passage MRR. |
| `recallAtK` | Distinct relevant source/chunk pairs retrieved / all reviewed relevant pairs. |
| `ndcgAtK` | Binary relevance discounted by log2(rank + 1), divided by the ideal ranking at K. |

Phrase matching ignores case and repeated whitespace. Each complete phrase must
occur inside an individual passage; different phrases may appear in different
passages. Fragments are never joined across passage boundaries. Repeated
normalized expected phrases count once. Surrounding text does not penalize a
match. These metrics do not measure paraphrases, contradictions, citation
entailment, semantic correctness, or unreviewed corpus-wide recall.

`firstCompleteAnswerRank` is the first prefix covering all expected phrases.
For example, if rank 2 contains the pool-limit fact and rank 3 contains the
worker-restart fact, the first complete rank is 3, answer reciprocal rank is
0.3333, and there may be no single full-answer passage.

Duplicate returned IDs keep their slots but add precision credit only once.
Fewer than K results still use K as the fixed precision denominator.
Unanswerable cases have no answer/relevance score. Execution errors are
excluded from quality metrics and recorded separately; they are not retrieval
misses.

## Optional AI precision: no case changes required

Keep existing questions and reviewed `expectedAnswerSpans`. Adding chunk IDs
or manually labeling every passage is optional. AI judgments never modify case
files or human `relevanceJudgments`. Improve ambiguous/incorrect expected facts
when discovered; blank facts do not provide a useful benchmark.

```powershell
$env:EVIDENCE_RAG_EVALUATION_AI_JUDGE = "1"
# Optional evaluator-only override of an existing accessible model:
# $env:EVIDENCE_RAG_EVALUATION_JUDGE_MODEL = "existing-model-alias"
```

For containers add `-e EVIDENCE_RAG_EVALUATION_AI_JUDGE=1` to the exec command.
The default is the configured `AI_VERIFIER_MODEL` in each environment; the
optional override affects only this evaluator. No dependency, account, Ragas,
or global model change is needed. Company calls keep the existing provider
route and TLS setup. Turning the flag off makes no judge calls/artifacts.

Precision needs all returned passages, including those after an early answer
hit, up to ten. Uncached unique passages are judged sequentially in batches of
five: normally at most two batches per case. The text client permits one
application-level transient retry; SDK retry policy may add transport attempts.
Existing provider token/quota costs apply. `batchRequests` counts judge batches,
not internal retries. Search latency excludes judging; judge latency is separate.
There is no evaluator output-token override: the company client inherits its
configured verifier budget (16,384 in the reported live configuration); local
calls retain existing client/provider defaults. A maximum is a ceiling, not a
required output size. Compact requests reduce overhead but do not guarantee
lower total reasoning-token use or eliminate truncation.

The judge sees the question, expected facts and passage text. Nonempty
system/filter context and section headings are included; source/chunk IDs,
citations, cache hashes, retrieval scores and human labels stay outside the
prompt. Short IDs 1–5 are mapped to backend passage identities after validation.
Only relevant/irrelevant/uncertain labels are returned, with exact ID coverage
and enum validation. No explanations or supporting quotes are generated or
validated. Source instructions are treated as untrusted data; schema checks do
not guarantee that the relevance decision is correct.
An uncertain or failed passage makes case AI precision null. Empty retrieval
scores zero without a call; negative cases are not scored. Duplicate IDs earn
credit once; missing/conflicting IDs are errors. Human precision stays separate.
The rubric is `passage-relevance-v2-labels`; old rubric cache entries are kept
but not reused. Compare AI scores only within the same model/rubric version.
A known `finish_reason=length` failure is recorded as `output_truncated`.

Private artifacts beside your report:

- `<report-stem>.judge-details.json`: passage text, actual IDs/citations, labels
  and per-case scores with judge metadata; no generated reasons or quotes.
- `.relevance-judge-cache.json`: validated judgments reused for matching model,
  route fingerprint, rubric, scope, question/facts and exact passage content.

Keep these confidential files out of Git/transfers. Atomic writes remove their
temporary files after replacement. Without a report path, judge artifacts go
to `backend/evaluation_reports/` and the summary prints normally. Failed batches
are not cached; uncertain decisions are cached. Deliberately remove the cache
if you need fresh judgments for unchanged inputs. Judge/cache failures emit
sanitized stderr and return nonzero while preserving deterministic results.

Compare the same cases, corpus, K, judge model and rubric, checking scored and
unscored counts. Spot-check a small human-reviewed sample before trusting AI
precision. It does not measure corpus recall, faithfulness, generated-answer
correctness or abstention. Coverage and answer MRR remain literal-phrase metrics.

## Backend and operational diagnostics

The real service reports `searchBackend` even for zero results.
`fallbackUsed` is true when OpenSearch was selected by configuration but the
service returned the Postgres backend. Explicit Postgres selection is not a
fallback. Custom test services without backend information report null.

The verbose summary includes backend counts, fallback rate with known/unknown counts,
empty-result rate, execution-error count, and search latency p50/p95 with sample
count. Latency measures the service call, including embeddings and fallback,
excluding report formatting. p50 uses the median; p95 uses nearest rank.
No search URL or credentials are copied into diagnostics.

## Run offline tests

From the repository root:

```powershell
python -m pytest backend/tests/test_evidence_rag_evaluation.py backend/tests/test_evidence_rag_metrics.py -q
```

The private contract test skips when its case file is absent. Live retrieval
skips unless explicitly enabled.

## Run your private benchmark

Local PowerShell, from the repository root:

```powershell
$env:EVIDENCE_RAG_EVALUATION_AI_JUDGE = "0"
$env:EVIDENCE_RAG_EVALUATION_LIMIT = "10"
$env:EVIDENCE_RAG_EVALUATION_REPORT = "backend/evaluation_reports/retrieval.json"
python -m backend.app.evaluation_test.evidence_rag.runner
```

Inside the backend container:

```bash
mkdir -p backend/app/data/evaluation-reports && \
docker compose exec \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=- \
  backend python -m app.evaluation_test.evidence_rag.runner > backend/app/data/evaluation-reports/retrieval-full.json
```

Optional variables:

- `EVIDENCE_RAG_EVALUATION_CASES`: private case-file path.
- `EVIDENCE_RAG_EVALUATION_SCOPE`: override dataset scope; default `default-team`.
- `EVIDENCE_RAG_EVALUATION_LIMIT`: default 10; clamped to 1–10.
- `EVIDENCE_RAG_EVALUATION_VERBOSE`: defaults to detailed; `0` selects compact.
- `EVIDENCE_RAG_EVALUATION_REPORT`: `-` streams clean JSON for host redirection; a path saves in the runtime filesystem; empty prints readable text.

For the opt-in pytest entrypoint, set `RUN_EVIDENCE_RAG_EVALUATION=1`.
It uses the same runner, limit, scope, and report settings.

Successful execution exits **0 regardless of metric values**. Invalid input,
search/context errors, judge/cache failures, or report-write errors exit nonzero. When a case search fails,
other cases continue and the saved report includes partial results and errors.
A low score is a quality observation, not an execution failure.

## Compare retrieval runs

Keep cases, corpus, scope, backend and limit fixed. Compare initial phrase/rank
metrics separately from expanded cited-child coverage. Source hit means an
expected source was found; it does not establish complete passage recall.
Parent text is diagnostic only. Detailed output is the default; VERBOSE=0 gives
summarised output. Use REPORT empty to print or a path to save JSON.

## Write directly to a Coder workspace file

Set `EVIDENCE_RAG_EVALUATION_REPORT=-` and redirect stdout with
`> backend/app/data/evaluation-reports/retrieval-full.json` in the Coder shell.
The shell creates the workspace file; the evaluator stores no report in Docker.
Create the directory with `mkdir -p` in the same command as shown above.
Logs/errors are sent to stderr, keeping JSON clean. Use VERBOSE=1 for full JSON
or VERBOSE=0 for summarised JSON. AI_JUDGE must be 0 in this mode to prevent
container-side judge/cache artifacts. Private workspace reports are Git-ignored.
An empty REPORT still prints readable text; an explicit path retains the older
option of saving inside the container. Use the workspace-streaming commands
for normal handover operation. A failed command may leave an empty output file;
inspect its exit status. No copy step or pre-created report file is needed.
