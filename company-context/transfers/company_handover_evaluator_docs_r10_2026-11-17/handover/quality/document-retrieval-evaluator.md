# Document retrieval evaluator: operation and interpretation

[Back to handbook](../README.md) | [Shortcut commands](../shortcut-command.md) | [Application testing](testing-and-search-evaluation.md)

Use this evaluator to check whether uploaded-document search returns the facts
needed to answer reviewed questions, how early those facts appear, and whether
bounded context expansion recovers missing facts. It reads existing searchable
documents; it does not upload, convert, refresh or reindex them.

This guide describes report **version 23**. Verify the matching evaluator is
installed in the running backend before using the context commands. Copying this
documentation does not install application code. Installing evaluator source
requires the normal backend image rebuild; see [code changes](../code-changes.md).

## 1. Choose the report and retrieval scope

Two independent settings control report detail and context expansion:

| Choice | Setting | What changes |
| --- | --- | --- |
| Comprehensive / detailed | `EVIDENCE_RAG_EVALUATION_VERBOSE=1` | Saves questions, actual queries, every returned rank, text, citations, scores, cutoff metrics and each context-expansion step. Default when unset. |
| Non-comprehensive / compact | `EVIDENCE_RAG_EVALUATION_VERBOSE=0` | Saves a short initial hit/miss/error/inspection result per case, a small expansion outcome, summary scores and run metadata. |
| Search plus context | `EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3` | Expands the first three distinct initial passages, with window=1 by default. |
| Search only | `EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=0` | Disables expansion; use this as the initial-search baseline. |

Detailed and compact runs use the same search and expansion policy when their
other settings match. Compact output is shorter, not a smaller case set or an
automatic no-context test. Separate live runs can still return different results
if the corpus, services or provider behavior changes between them.

Both main commands below explicitly set `AI_JUDGE=0`. They do not invoke an
agent, answer writer, answer verifier, memory search or conversational rewriting.
Normal query embeddings and an already configured retrieval reranker may still
call their existing providers. Detailed output does not enable AI judging.

## 2. Check prerequisites in Coder

Run shell commands in the **remote company Coder terminal**, from the verified
project root containing `compose.yaml`. Keep the existing company Dockerfiles,
TLS/Nexus configuration, private model settings, database connections and volumes.

Before a benchmark:

1. Confirm the current backend container includes the matching evaluator source.
2. Confirm Postgres, the configured search backend, query embeddings and any
   enabled reranker are usable. Backend `/health` alone does not verify these.
3. Use already ingested, active documents in the intended team scope. Wait for
   relevant ingestion/refresh jobs to finish and keep the corpus stable during
   comparisons. The evaluator does not verify corpus freshness automatically.
4. Retain the private case file. The usual checkout path is
   `backend/app/evaluation_test/evidence_rag/evaluation_cases.json`; the company
   Compose setup mounts it at `/app/app/evaluation_test/evidence_rag/evaluation_cases.json`.
   Inspect the live Compose file rather than assuming that mount exists.
5. Choose a new report filename. Writing to the same path replaces the previous
   report. Keep cases, reports and optional judge sidecars outside Git/transfers.

Import/default check, with no database or model calls:

```sh
docker compose exec -T backend python -c 'import inspect; from app.evaluation_test.evidence_rag.runner import run_evaluation; p=inspect.signature(run_evaluation).parameters; assert p["context_anchors"].default == 3; assert p["context_window"].default == 1; assert p["verbose"].default is True; print("v23 evaluator imports/defaults OK")'
```

If this fails, compare the installed files and running image before running a
benchmark. The Python module entrypoint is `app.evaluation_test.evidence_rag.runner`
inside the backend container; it does not depend on pytest being installed there.

## 3. Prepare reviewed cases

Create or maintain the private case file in your approved private location. The
following JSON is an illustrative format example, not company ground truth:

```json
{
  "datasetName": "reviewed-document-retrieval",
  "datasetVersion": "1",
  "scopeId": "default-team",
  "cases": [
    {
      "caseId": "timeout-recovery",
      "question": "How were the Payments timeouts resolved?",
      "expectedOutcome": "answer",
      "systemIds": [],
      "filters": {},
      "conversationHistory": [],
      "expectedSourceIds": [],
      "expectedChunkIds": [],
      "expectedCitations": [],
      "expectedAnswerSpans": [
        "increased the pool limit",
        "restarted affected workers"
      ]
    }
  ]
}
```

Replace the question and expected phrases with facts reviewed against your actual
documents. Use short phrases that occur in source passages, not a paraphrased
reference answer. Matching ignores case and repeated whitespace but remains
literal substring matching. All normalized distinct phrases are required for a
hit. Blank phrases and unfinished angle-bracket placeholders are rejected.

| Case field | How to use it |
| --- | --- |
| `caseId` | Unique identifier used in reports and comparisons. |
| `question` | Reviewed question; also the default search query. |
| `standaloneRetrievalQuery` | Optional reviewed query override. It changes search wording, not the question or expected facts. |
| `expectedOutcome` | `answer`, `answer_with_graph_context`, or `insufficient_evidence`. Graph-context cases still test only their document portion. |
| `systemIds` | Empty searches across active evidence in the team; nonempty applies the existing document/system filter. |
| `filters` | Optional `documentType`, `lifecycleStatus` and exact ISO `sourceDate`. Values must match available metadata. They do not establish document currency. |
| `conversationHistory` | Required array, recorded only; no automatic conversational rewriting runs. |
| `expectedAnswerSpans` | Required nonempty phrases for answer cases. |
| `expectedSourceIds`, `expectedChunkIds`, `expectedCitations` | Required arrays; leave empty until source identities are reviewed. They enable separate ID-hit metrics, not extra conditions on the literal hit. An expected citation is a `{"sourceId": "...", "chunkId": "..."}` object. |

For `insufficient_evidence`, leave all expected source/chunk/citation/phrase arrays
empty. The result is retrieval inspection, not a test of a chatbot's abstention.
Required case arrays and objects must remain present even when empty.

Optional human relevance labels enable passage precision:

```json
"relevanceJudgments": [
  {"sourceId": "reviewed-source-id", "chunkId": "background-chunk-id", "relevant": false},
  {"sourceId": "reviewed-source-id", "chunkId": "resolution-chunk-id", "relevant": true}
]
```

This is a field to insert into a case, not a complete JSON document. Label every
returned source/chunk pair within the cutoff being measured. Missing labels
leave precision unscored; they do not mean irrelevant. Reprocessing can change
chunk IDs, so review affected labels before a comparison.

For a small smoke run, make a separate private case file containing one reviewed
case, rather than altering the main dataset between baseline comparisons.

## 4. Run a comprehensive report

This retrieves up to ten ranked passages per case, expands three distinct anchors
with window=1, and saves the full report in the persistent upload volume:

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/retrieval-v23-detailed.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

When a report path is set, successful execution writes the file silently.
Execution errors still appear on stderr; an empty terminal is not a missing
report. Inspect the file using section 7.

## 5. Run a non-comprehensive report

This uses the same retrieval/expansion settings but saves short per-case outcomes:

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/retrieval-v23-compact.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

An illustrative compact answer-case result is:

```json
{
  "caseId": "timeout-recovery",
  "status": "miss",
  "checkedRanks": 10,
  "missingAnswerSpans": ["restarted affected workers"],
  "contextExpansion": {
    "status": "completed",
    "expandedCoverage": 1.0,
    "expandedHit": true,
    "coverageGain": 0.5,
    "firstCompleteExpansionStep": 1,
    "errorCount": 0
  }
}
```

The original search missed a required phrase; the first context expansion found
it in a cited child. The initial `miss` remains correct and is not upgraded to an
initial hit. This example is a schema illustration, not a measured company run.

To print the selected readable report directly instead of saving JSON, replace
the REPORT assignment in either command with:

```sh
  -e EVIDENCE_RAG_EVALUATION_REPORT= \
```

That is a replacement command line, not a standalone shell command. Do not use
shell output redirection as a substitute for REPORT when you want structured
JSON: console output is readable text, not the report JSON schema.

## 6. Configure scope, cases, and a search-only baseline

Insert overrides **before `backend`** in either complete command. Paths passed
to `exec` must exist inside the container, not just in the Coder host checkout:

```sh
  -e EVIDENCE_RAG_EVALUATION_CASES=/app/app/evaluation_test/evidence_rag/evaluation_cases.json \
  -e EVIDENCE_RAG_EVALUATION_SCOPE=default-team \
```

Replace the sample scope/path with your approved ones. The explicit scope
override wins over dataset `scopeId`; otherwise the default is `default-team`.
If using another private case file, arrange its approved mount or in-container
location first; a host-only path cannot be opened by the container runner.

For a search-only baseline, change **only** CONTEXT_ANCHORS to 0 and choose a new
REPORT path in the comprehensive command:

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/retrieval-v23-baseline.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

Compare this with the comprehensive anchors=3 run. Use the same cases, corpus,
scope, K, embedding model and ranking settings. Search-only reports omit per-case
expansion; aggregate expanded metrics are unscored. Do not compare changed data
or different case hashes as if context expansion were the only variable.

| Environment variable | Default / meaning |
| --- | --- |
| `EVIDENCE_RAG_EVALUATION_VERBOSE` | Detailed when unset; explicitly use `1` or `0`. |
| `EVIDENCE_RAG_EVALUATION_LIMIT` | 10; integer values are clamped to 1-10. K controls final returned ranks, not the backend candidate-pool size. |
| `EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS` | 3; integer 0-10. Zero disables expansion. Fewer returned distinct anchors means fewer context calls. |
| `EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW` | 1; integer 0-2. Window 1 requests the anchor and up to one eligible neighboring child on either side within production boundaries. |
| `EVIDENCE_RAG_EVALUATION_REPORT` | Unset/empty prints readable console output; otherwise saves UTF-8 JSON and creates parent directories. |
| `EVIDENCE_RAG_EVALUATION_CASES` | Defaults beside runner.py to private evaluation_cases.json. |
| `EVIDENCE_RAG_EVALUATION_SCOPE` | Dataset scope, then default-team, unless explicitly overridden. |
| `EVIDENCE_RAG_EVALUATION_AI_JUDGE` | Off unless enabled; explicitly set 0 for this focused retrieval test. |

Do not change global model/ranking settings merely to switch report detail. The
existing reranker participates only when production configuration enables it;
the report distinguishes configured versus applied/fallback reranking.

## 7. Open or retain a report

Read the detailed report from the backend container:

```sh
docker compose exec -T backend python -m json.tool /app/data/evidence_uploads/evaluation-reports/retrieval-v23-detailed.json
```

Change the filename for compact or baseline output. To retain a checkout-local
comparison copy, run in the Coder checkout root:

```sh
mkdir -p backend/evaluation_reports
docker compose exec -T backend python -m json.tool /app/data/evidence_uploads/evaluation-reports/retrieval-v23-detailed.json > backend/evaluation_reports/retrieval-v23-detailed.json
```

The redirection writes on the **Coder host**, not inside the container. This
directory is Git-ignored. Check command success and `generatedAt`; a failed
read/redirection can leave an empty destination. Review private-storage rules
before downloading any report, because passage text can contain company data.
The original report persists in the configured evidence-upload volume; a report
under a container's `/tmp` is not an equivalent persistent destination.

## 8. Follow one case through the evaluator

```text
Private reviewed cases
  -> validate all cases, choose team scope and search query
  -> one EvidenceRetrievalService search call
       query embedding -> configured candidate search -> Postgres checks
       -> content filtering/deduplication -> ranking/optional reranker
       -> final top K passages (OpenSearch may fall back to Postgres)
  -> score the initial top K at supported cutoffs
  -> expand first 3 distinct initial source/chunk pairs, in original rank order
       -> scoped active-source child context + bounded parent payload
       -> score distinct cited children, retain parent-only diagnostics
  -> aggregate initial and expanded quality separately
  -> detailed/compact report; execution failures remain explicit
```

"One search" means one call from the evaluator to the retrieval service. The
service may make multiple embedding/search/database requests internally. There
is no evaluator search retry, alternate query, recursive expansion or agent loop.

An anchor must come from the initial results. Expansion still runs when the
initial answer already hits. Existing service/repository guards control active
team-scoped sources and parent boundaries. With no parent, the existing same-source
neighbor rules apply. Production truncation is retained in the report; a missing
phrase may require reviewing truncated text rather than assuming the full source
does not contain it.

After each expansion, cumulative coverage starts with **all initial K passages**
and adds the distinct returned children. It does not start with just the anchor
or only the first three ranks. Duplicate identities add no coverage credit. Full
phrases must occur in individual passages, although different phrases may occur
in different passages. Parent prose is visible but never turns a miss into a hit.

## 9. Understand the scores

| Metric | Meaning and example |
| --- | --- |
| Initial phrase coverage | Fraction of distinct expected phrases found. One of two = 0.5. Summary `coverage` is the mean across completed answer cases. |
| Answer Hit@K | 1 if all expected phrases occur within the first K passages; otherwise 0. Summary is the scored-case mean. |
| Answer MRR | Mean of 1 / earliest complete-answer prefix rank; miss = 0. A complete answer first accumulated by rank 3 contributes 0.3333. |
| Source/chunk/citation Hit@K | Whether any supplied expected identity was returned. Null without the corresponding reviewed labels. |
| Reviewed Precision@K | Distinct human-labelled relevant returned passages / K. Two relevant passages at K=10 score 0.2, even if only three were returned. Missing returned-item labels leave the metric null. |
| Precision among returned | Same numerator / actual returned count; separate from fixed-K precision. |
| Reviewed passage MRR | Reciprocal rank of first human-labelled relevant passage; separate from complete-answer MRR. |
| Expanded coverage | Expected-phrase coverage over initial K passages plus distinct cited children after expansion. |
| Expanded hit rate | Mean of expanded hits over completed answer expansions. |
| Coverage gain | Expanded coverage minus the initial coverage over the deduplicated initial passage set. Parent text never contributes. |
| Semantic/lexical/hybrid/reranker scores | Retrieval ranking diagnostics, not accuracy or confidence percentages. |

For example, phrase A at rank 2 and phrase B at rank 3 give initial complete rank
3 and reciprocal rank 1/3, even when neither single passage contains both.
`firstFullAnswerRank` requires one passage to contain every phrase.

If B is absent from the entire initial top K but appears in a neighboring child
from expansion 1, initial coverage stays partial while expanded coverage becomes
1. `firstCompleteExpansionStep=1` is an expansion step, not rank 1 or an MRR.
It stays null when the initial search already hits or expansion never completes
the answer.

Error cases and negatives do not enter initial answer-quality averages. Empty
answer retrieval is a measured miss. Empty retrieval causes no expansion reads
but contributes an expanded miss when expansion is enabled. Failed expansion
retains diagnostic partial scores but is excluded from expanded-quality averages.
Inspect scored/unscored counts before comparing averages; fewer scored cases can
make a score look better without improving retrieval.

## 10. Locate fields in the report

| Location | What to inspect |
| --- | --- |
| `reportVersion`, `reportDetail`, `generatedAt`, dataset fields, `scopeId` | Correct implementation, output mode, timestamp, dataset and scope. |
| `runContext` | Case-file hash, allowlisted non-secret settings, K/expansion policy and unverified corpus-freshness marker. |
| `results[].question`, `retrievalQuery`, `configuredSystemIds`, `appliedFilters` | Actual question/query and retrieval restrictions; detailed output. |
| `results[].retrievedTopK` | Every returned initial rank, source/chunk IDs, text, citation, scores, retrieval diagnostics, per-passage matches and optional human labels. Detailed output. |
| `results[].metricsByK` | Initial metrics at 1/3/5/10 up to the limit, plus a nonstandard selected cutoff such as 2. Detailed output. |
| `results[].contextExpansion.steps` | Each anchor rank/ID, window, status/error, latency, children, parent payload, truncation, cumulative coverage and parent-only matches. Detailed output. |
| `summary.qualityMetrics.byK` | Detailed initial macro metrics with scored/unscored denominators. |
| `summary.hitRate`, `answerHitAtK` | Compact initial hit summaries; detailed output instead exposes cutoff metrics under qualityMetrics. |
| `summary.coverage`, `answerMrr`, `reviewedPrecisionAtK` | Shared initial quality summaries; reviewed precision may be null. |
| `summary.contextExpansion` | Separate expanded averages, scored/unscored counts, completed steps, errors and total context latency. |

Initial search latency includes service work such as embedding, fallback and
configured reranking; it excludes expansion, report formatting and optional AI
judging. Detailed initial latency p50 uses median and p95 nearest rank. Context
has per-step latency and an independent aggregate total.

Compact cases use `hit`, `miss`, `inspection`, or `error`. Detailed successful
search cases use `completed`, even when phrase coverage is incomplete; inspect
their metrics. Expansion uses `completed` or `partial`. A completed expansion
does not itself mean all expected facts were found.

## 11. Diagnose failures and interpret limits

| Symptom | Next check |
| --- | --- |
| Missing case file / invalid JSON / placeholders | Verify the container-visible path, required fields and reviewed facts. Validation failures can stop the run before a report is written. |
| Import error or unsupported context parameters | Compare live evaluator dependencies and running image with the matching source; docs alone do not install it. |
| Embedding-dimension/model error | Verify the existing provider/vector contract. Do not regenerate stored embeddings merely to troubleshoot an evaluator command. |
| Empty search | Check team/system/date/type filters, active ingestion status and searchable content before changing the expected facts. |
| Unexpected Postgres results | Inspect actual backend and fallback diagnostics. Successful empty OpenSearch search does not itself trigger fallback. |
| Reranker fallback | Inspect per-passage diagnostics and existing endpoint readiness. Fallback results may still be scored, but are not an applied-reranker comparison. |
| Source hit but poor phrase coverage | Inspect answer-bearing child ranks, actual query and source wording; the right document can return the wrong passage. |
| Context errors / partial expansion | Read step errors. Initial scores are preserved; expanded partial cases are excluded from expanded averages. Other steps/cases continue. |
| No terminal output with REPORT set | Expected on success. Open the report and verify timestamp/version and error counts. |
| Report file cannot be written | Check the configured upload volume, container-user access and free space; do not delete volumes as a repair. |

Exit **0** means execution completed, not that quality met a threshold. Low
coverage or an ordinary miss still exits 0. Invalid input/configuration, search,
context, report-write or explicitly enabled judge/cache failures return nonzero.
Do not interpret `completed` or process success as an answer-quality guarantee.

This benchmark does not measure paraphrase correctness, unsupported extra claims,
contradictions, citation entailment, corpus-wide recall, graph accuracy, memory
retrieval, agent routing, final answer quality or real conversational behavior.
A phrase can appear inside a contradictory statement and still match literally.
No blended quality score is produced. Review representative source passages
alongside the metrics.

Legacy AI passage precision remains separately opt-in through AI_JUDGE=1 and
the existing verifier model. It adds provider calls, private judgment sidecars
and caching; it is not enabled by either report mode here. See the
[technical evaluator contract](../../backend/app/evaluation_test/evidence_rag/README.md)
if that separate experiment is explicitly needed. It is not the live answer
verifier and does not establish generated-answer correctness.

## 12. Handover acceptance record

Record the installed source/image identity, report paths and timestamps, case
hash/version, corpus/scope, K, embedding/ranking settings, actual backends,
reranker/fallback state, scored/error counts and representative reviewed misses.
Compare initial and expanded quality separately. Keep private passages in
approved storage; share aggregate findings without copying private reports into
Git or delivery ZIPs.

Offline tests exercise deterministic contracts with controlled dependencies:

```sh
python -m pytest backend/tests/test_evidence_rag_evaluation.py backend/tests/test_evidence_rag_compact.py backend/tests/test_evidence_rag_metrics.py backend/tests/test_evidence_rag_expansion.py backend/tests/test_evidence_v4_retrieval.py -q
```

Run this in a matching source checkout with a configured Python test environment;
tests are not assumed to be included in the runtime image. Private/live checks
skip unless their inputs/explicit opt-in are supplied. Passing offline tests
does not establish live provider readiness or retrieval improvement.
