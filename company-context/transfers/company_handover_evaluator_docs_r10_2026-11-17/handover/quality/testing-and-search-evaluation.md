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

## Run the document search evaluator: report v23

Use the dedicated [document retrieval evaluator guide](document-retrieval-evaluator.md)
for reviewed case setup, comprehensive/detailed and non-comprehensive/compact
commands, private report storage, scope overrides, execution flow and troubleshooting.
The [shortcut sheet](../shortcut-command.md) contains ready-to-copy commands.

Both report modes use one document search and the selected context policy; they
do not run the chat agent or answer writer. The default context policy expands
three distinct initial passages, window=1. Use anchors=0 for a search-only
baseline, independently of report verbosity. Set AI_JUDGE=0 for the focused path;
embeddings and any configured retrieval reranker may still use their providers.
Copying this guide does not install the evaluator in the running backend.

## Read retrieval metrics and their limitations

The dedicated guide explains [score formulas and examples](document-retrieval-evaluator.md#9-understand-the-scores)
and [exact report locations](document-retrieval-evaluator.md#10-locate-fields-in-the-report).
Initial Answer Hit/coverage/MRR and reviewed precision stay separate from expanded
cited-child coverage. Parent text is diagnostic only; partial expansions are
excluded from expanded-quality averages. Inspect errors and scored/unscored
counts before comparing results. No metric establishes final-answer correctness,
citation entailment or corpus-wide recall.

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
using case selection in the [evaluator contract](../../backend/app/evaluation_test/evidence_rag/README.md).

Exit 0 means execution completed, not that quality passed; valid uncertainty can
also exit 0. Input, search/context, judge/cache or report-write failures return nonzero,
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

Keep acceptance evidence free of secrets and use approved private storage for sensitive passages. Record accepted source/image identities, completed checks, open gaps and owners using the [first-use procedure](../setup-instructions/06-testing-and-first-use.md). See the [current evaluator guide](../../backend/app/evaluation_test/evidence_rag/README.md) for the exact report-v23 contract.

## Future answer-verification evaluation

V6 is a suggestion only; its separate full-investigation runner has been removed.
Continue using the existing document-only evaluator and V5 workflow tests.
If claim-level verification is reconsidered, evaluate correct paraphrases and
false rejections alongside supported claims, completeness, failures and latency.
Do not treat a verifier's own approval as an independent quality score.
See [the V6 suggestion](../../docs/ai/claim-grounding.md).
