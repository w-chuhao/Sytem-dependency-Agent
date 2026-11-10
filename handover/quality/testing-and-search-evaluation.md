# Test the application and evaluate document search quality

[Back to handbook](../README.md)

For prerequisites and a reproducible first-use sequence, start with [setup instructions](../setup-instructions/README.md), then [functional tests](../setup-instructions/06-testing-and-first-use.md). [Personal local development](../setup-instructions/08-local-development.md) includes isolated databases, a Python environment, dev servers, and the current local AI-client compatibility limitation.

## Distinguish unit tests, integration checks, and deployed acceptance

Offline unit tests show deterministic behavior with controlled dependencies. Integration checks show actual database/converter/model compatibility. Company acceptance shows that the deployed images, environment, data and browser flow work together. Passing one level cannot substitute for another.

## Run backend and frontend source checks

From a configured local repository environment, use focused tests for the area changed:

```sh
python -m pytest backend/tests/test_neo4j_graph_repository.py backend/tests/test_csv_import_service.py -q
python -m pytest backend/tests/test_ai_agent_pipeline.py backend/tests/test_graph_chat_service.py -q
python -m pytest backend/tests/test_docling_conversion.py backend/tests/test_evidence_service.py -q
python -m pytest backend/tests/test_evidence_chunk_hierarchy.py backend/tests/test_opensearch_evidence_trial.py backend/tests/test_shared_knowledge_search.py -q
```

For broader changes, `python -m pytest backend/tests` is the full backend command.
From a frontend checkout with dependencies installed, run the checks appropriate to the change:

```sh
npm run typecheck
npm run test
npm run build
```

Use the approved registry and matching manifest/lockfile when installing dependencies in Coder. Company source may have different tests/dependencies; inspect its matching files rather than copying a local provider-specific implementation merely to make tests pass.

Tests with dummy graph services or scripted models do not establish real Neo4j/model quality. Container tests may lack the repository-root `backend.app` import layout and tests themselves. Separate environment/import failures from application regressions.

For later changes, focus on company `test_graph_reachability.py`,
`test_graph_chat_follow_up.py`, `test_rag_refresh.py`, `test_document_review.py`
and `test_evidence_v4_retrieval.py`; browser tests include saved-chat selection,
chat history, CSV pagination, layout and evidence review. Check files in the
matched source tree before running: company-only tests are not available in
the top-level local test suite by assumption.

## Run the document search evaluator: report v22

The evaluator makes one **document-only** search per case through the configured
OpenSearch-first evidence service, including Postgres checks/fallback. It does
not run LangGraph, retrieve memories, expand parent context, generate an answer
or test abstention/browser behavior. Query embeddings still run. The optional
AI passage judge is a separate stage, not the live answer verifier.

Defaults: compact report, scope `default-team`, retrieval limit ten (maximum ten).
A reviewed `standaloneRetrievalQuery` overrides only search wording; otherwise
use the original question. Conversation history does not invoke a rewriting
model. Source/chunk/citation labels are optional; reviewed literal expected
phrases remain the deterministic reference. Full case/schema details are in the
[current company evaluator contract](../../company-context/company_code/backend/app/evaluation_test/evidence_rag/README.md).
For a worked explanation suitable for the incoming owner or an interview, read
[how the evaluator works](../../docs/interview/rag-evaluator.md).

From the company checkout with the matching evaluator installed:

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/retrieval-v22-baseline.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

Preserve your approved case path/scope settings. Add
`-e EVIDENCE_RAG_EVALUATION_AI_JUDGE=1` before `backend` to enable AI precision.
Use a distinct report name for each comparison. When a report path is set, the
CLI writes the file silently and sends errors to stderr. Without a path it prints
the selected report format. Private cases, report text, judge detail sidecars
and caches stay outside Git and transfers.

## Read retrieval metrics and their limitations

| Metric | Meaning | Limit |
| --- | --- | --- |
| Answer Hit@K | All distinct required phrases appear by K | Literal fact wording; not semantic correctness |
| Phrase coverage@K | Fraction of required phrases found | Not corpus-wide recall |
| Answer MRR | Mean reciprocal earliest complete-answer prefix rank; miss = 0 | Different facts may appear in different passages |
| Source/chunk/citation Hit@K | At least one expected identity appears | Source hit does not prove answer-bearing text was found |
| Reviewed Precision@K | Distinct human-relevant returned pairs / K, with complete returned-item labels | Missing labels are null, not irrelevant |
| Reviewed passage MRR | First human-relevant passage reciprocal rank | Different from complete-answer prefix rank |
| AI Precision@K | Separate model-relevant returned pairs / K | Model estimate; uncertainty/failure yields null |
| Semantic/lexical/hybrid scores | Ranking diagnostics | Not answer-confidence probabilities |

Each full phrase must occur inside one child passage; fragments cannot be joined
across boundaries. Separate phrases may occur in different passages. Matching
ignores case/repeated whitespace; duplicate normalized phrases count once.
`firstCompleteAnswerRank` is a prefix; `firstFullAnswerRank` requires one passage
to contain all phrases. If rank 2 has fact A and rank 3 has fact B, complete rank
is 3 and answer reciprocal rank is 1/3, even if no single passage has both.

At K=10, two relevant passages score 0.2 even if only four results were returned.
Duplicates consume slots but earn credit once. Null means unmeasured/incomplete;
zero is a measured miss. Macro summaries expose scored/unscored denominators.
Negatives are retrieval inspection; execution errors are separate from misses.
Cutoffs 1/3/5/10 and the selected bounded limit share the same single search.

## Use the optional AI passage judge and interpret failures

The passage judge uses compact relevant/irrelevant/uncertain labels and short IDs, in sequential
batches of five uncached unique passages. It judges all returned top-K passages,
including those after a deterministic literal hit. It defaults to the configured
verifier model, with an evaluator-only override available. Backend validation
checks IDs/labels; it cannot guarantee semantic relevance. Human labels and case
files remain unchanged and are never blended with AI labels.

The passage judge inherits the configured client output budget. Known length truncation is
`output_truncated`. The `passage-relevance-v2-labels` rubric keeps old cache entries
but does not reuse them. Model/route/rubric/scope/question/facts/passage inputs
identify cached judgments. Failed batches are not cached; uncertainty is cached.

The report-adjacent `.relevance-judge-cache.json` and
`<report-stem>.judge-details.json` contain private judgments/evidence. Search
latency excludes the separate judge duration. Start with one approved reviewed case
using case selection in the [evaluator contract](../../company-context/company_code/backend/app/evaluation_test/evidence_rag/README.md).

Exit 0 means execution completed, not that quality passed; valid uncertainty can
also exit 0. Input, search, judge/cache or report-write failures return nonzero,
even when partial deterministic results were saved. Check `generatedAt` and error
counts. A shell copy guarded by `&&` can leave an old host report after failure.
Use a small smoke case before a full run, then inspect aggregate scores,
execution errors, and representative passages separately.

## Compare search quality before and after a change

Freeze reviewed questions/facts, source corpus, scope, K, backend/model and judge
rubric. Inspect answer-bearing ranks and actual text alongside scores. High source
hit with weak answer coverage can mean the right document's wrong passage ranked
first. Reference sentences that paraphrase or combine source facts may fail literal
matching even if useful evidence is present. Source contradictions require review;
AI approval does not settle them.

Compare retrieval filtering on unchanged chunks first. Then
preview/apply one active source, inspect grouped prose/short facts/table rows and
citations, and review any changed chunk-ID labels before another benchmark.
stored-document refresh reference/section blockers leave that source unchanged. A failed projection
stays pending and is retried with the same command; no clearing is required.

If the answer is missing from extracted/chunked content, fix ingestion/source
coverage. If present in candidates but low-ranked, inspect query/filters/fusion
and separately evaluate a reranker. If retrieved evidence is adequate but the
app answer is wrong, inspect routing, memory/context scope, writer/verifier and
browser response. The current runner is capped at ten; a deeper candidate-pool
experiment requires a separate diagnostic, not an undocumented K=20 setting.

## Test document review, search ranking, chat history, and graph traversal

For document review, inspect accepted/rejected proposals, exact quotations, reported sampling
coverage, mixed-section inheritance, stale-edit rejection and ordinary ingestion
when the proposal model fails. Save an active-source review, trial stored-document refresh on that
child ID, and verify returned citations still expose source text. Neither save
success nor a completed refresh alone proves improved retrieval.

For optional ranking, keep a default-off baseline, then compare Postgres RRF, exact boosting
and an approved reranker separately. Inspect authorized candidate text, backend
and fallback diagnostics, ordering, latency and labels. The adapter's existence
does not establish an installed reranker model or quality gain.

For session context selection, test a real follow-up, a paraphrase in another language,
an explicit topic change, a standalone query and selector failure. Inspect
`routeDecision.sessionContext`, relevant history and final answer/tool IDs.
For saved-chat selection, exercise visible saved titles, keyboard selection, reload,
New chat, selected/disabled/loading states, errors, and outside-click/Escape closing. For bounded reachability, compare direct/transitive/upstream results and
propagation/cycle handling, and measure real Neo4j response time.

## Verify the deployed application before completing handover

| Area | Required evidence |
| --- | --- |
| Infrastructure | Actual checkout/images/versions, expected volumes, backend liveness and relevant dependency checks |
| Graph | Known stable-ID node, impact/upstream result, propagation boundary, selection/inspection, fit, and chat-driven highlight |
| CSV | Valid preview, invalid/ambiguous row blocking, explicit apply and graph refresh |
| Evidence | One approved upload, confirmed selections, completed worker job, inspectable child text/citations |
| Conversion | Representative supported formats; OCR tested separately if required |
| Search | Postgres active counts, both configured index counts, direct scoped results and backend diagnostics |
| Shared memory | Draft not searchable, eligible promoted/reviewed memory retrievable, rejected/expired entries excluded |
| Chat | Graph-only, document-only, historical/shared, ambiguous and unsupported/write requests with actual traces |
| Browser | Nonblank answer, compatible structured results, citations, session replay, graph action, loading/error states |
| Recovery | Converter restart and an approved backup/restore demonstration without data deletion |

Keep acceptance evidence free of secrets and use approved private storage for sensitive passages. Record accepted source/image identities, completed checks, open gaps and owners using the [first-use procedure](../setup-instructions/06-testing-and-first-use.md). See the [current evaluator guide](../../company-context/company_code/backend/app/evaluation_test/evidence_rag/README.md) for the exact report-v22 contract.

## Future answer-verification evaluation

V6 is a suggestion only; its separate full-investigation runner has been removed.
Continue using the existing document-only evaluator and V5 workflow tests.
If claim-level verification is reconsidered, evaluate correct paraphrases and
false rejections alongside supported claims, completeness, failures and latency.
Do not treat a verifier's own approval as an independent quality score.
See [the V6 suggestion](../../docs/ai/claim-grounding.md).
