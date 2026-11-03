# Verification, retrieval evaluation, and acceptance

[Back to handbook](../README.md)

For prerequisites and a reproducible first-use sequence, start with [setup instructions](../setup-instructions/README.md), then [functional tests](../setup-instructions/06-testing-and-first-use.md). [Personal local development](../setup-instructions/08-local-development.md) includes isolated databases, a Python environment, dev servers, and the current local AI-client compatibility limitation.

## Three levels of evidence

Offline unit tests show deterministic behavior with controlled dependencies. Integration checks show actual database/converter/model compatibility. Company acceptance shows that the deployed images, environment, data and browser flow work together. Passing one level cannot substitute for another.

This handover was prepared through documentation/source inspection. The application was not deployed or live-tested as part of creating these files. Historical test counts in source notes apply to their recorded revisions and environments, not to the current unverified company runtime.

## Development checks

From a configured local repository environment, use focused tests for the area changed:

```sh
python -m pytest backend/tests/test_neo4j_graph_repository.py backend/tests/test_csv_import_service.py -q
python -m pytest backend/tests/test_ai_agent_pipeline.py backend/tests/test_graph_chat_service.py -q
python -m pytest backend/tests/test_evidence_chunk_hierarchy.py backend/tests/test_opensearch_evidence_trial.py backend/tests/test_shared_knowledge_search.py -q
```

For broader changes, `python -m pytest backend/tests` is the full backend command. From `frontend/`, use `npm run typecheck`, `npm run test`, and `npm run build` as appropriate. Company source may have different tests/dependencies; inspect its matching files rather than copying a local provider-specific implementation merely to make tests pass.

Tests with dummy graph services or scripted models do not establish real Neo4j/model quality. Container tests may lack the repository-root `backend.app` import layout and tests themselves. Separate environment/import failures from application regressions.

## Current evidence evaluator: R25-R28 / report v22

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

## Interpret the metrics correctly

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

## AI judge, costs and failure interpretation

R28 uses compact relevant/irrelevant/uncertain labels and short IDs, in sequential
batches of five uncached unique passages. It judges all returned top-K passages,
including those after a deterministic literal hit. It defaults to the configured
verifier model, with an evaluator-only override available. Backend validation
checks IDs/labels; it cannot guarantee semantic relevance. Human labels and case
files remain unchanged and are never blended with AI labels.

R28 inherits the configured client output budget; it removed R27's forced 4,096
limit. The user-reported verifier budget was 16,384. Known length truncation is
`output_truncated`. The `passage-relevance-v2-labels` rubric keeps old cache entries
but does not reuse them. Model/route/rubric/scope/question/facts/passage inputs
identify cached judgments. Failed batches are not cached; uncertainty is cached.

The report-adjacent `.relevance-judge-cache.json` and
`<report-stem>.judge-details.json` contain private judgments/evidence. Search
latency excludes the separate judge duration. Start with the one-case smoke
procedure in the [R28 handoff](../../company-context/transfers/versions.md#company_evidence_rag_compact_judge_r28_2026-10-22).

Exit 0 means execution completed, not that quality passed; valid uncertainty can
also exit 0. Input, search, judge/cache or report-write failures return nonzero,
even when partial deterministic results were saved. Check `generatedAt` and error
counts. A shell copy guarded by `&&` can leave an old host report after failure.
The October 22 one-case smoke had literal hit rank 2, coverage 1, answer MRR 0.5,
AI precision 0.4 and no fallback/judge errors. A separate later full run failed
in judge/cache handling; its precise cause remains unresolved. Neither is a
full-corpus semantic accuracy claim.

## Practical quality investigation and R29/R30 acceptance

Freeze reviewed questions/facts, source corpus, scope, K, backend/model and judge
rubric. Inspect answer-bearing ranks and actual text alongside scores. High source
hit with weak answer coverage can mean the right document's wrong passage ranked
first. Reference sentences that paraphrase or combine source facts may fail literal
matching even if useful evidence is present. Source contradictions require review;
AI approval does not settle them.

Compare R29 retrieval filtering on unchanged chunks first. Then install R30 and
preview/apply one active source, inspect grouped prose/short facts/table rows and
citations, and review any changed chunk-ID labels before another benchmark.
R30 reference/section blockers leave that source unchanged. A failed projection
stays pending and is retried with the same command; no clearing is required.

The R30 reconstructed-company offline suite had 132 passes and six optional real
Docling skips, including 28 refresh tests. This is evidence of deterministic
contracts with doubles, not a live SQL/Docling/model/OpenSearch test. Company R29/R30
deployment, transactional acceptance and measured quality improvements remain pending.

If the answer is missing from extracted/chunked content, fix ingestion/source
coverage. If present in candidates but low-ranked, inspect query/filters/fusion
and separately evaluate a reranker. If retrieved evidence is adequate but the
app answer is wrong, inspect routing, memory/context scope, writer/verifier and
browser response. The current runner is capped at ten; a deeper candidate-pool
experiment requires a separate diagnostic, not an undocumented K=20 setting.

## Company functional acceptance matrix

| Area | Required evidence |
| --- | --- |
| Infrastructure | Actual checkout/images/versions, expected volumes, backend liveness and relevant dependency checks |
| Graph | Known stable-ID node, impact/upstream result, propagation boundary, inspect/highlight behavior |
| CSV | Valid preview, invalid/ambiguous row blocking, explicit apply and graph refresh |
| Evidence | One approved upload, confirmed selections, completed worker job, inspectable child text/citations |
| Conversion | Representative supported formats; OCR tested separately if required |
| Search | Postgres active counts, both configured index counts, direct scoped results and backend diagnostics |
| Shared memory | Draft not searchable, eligible promoted/reviewed memory retrievable, rejected/expired entries excluded |
| Chat | Graph-only, document-only, historical/shared, ambiguous and unsupported/write requests with actual traces |
| Browser | Nonblank answer, compatible structured results, citations, session replay, graph action, visible failure state |
| Recovery | Converter restart and an approved backup/restore demonstration without data deletion |

Keep acceptance evidence free of secrets and use approved private storage for sensitive passages. Record accepted source/image identities, completed checks, open gaps and owners using the [first-use procedure](../setup-instructions/06-testing-and-first-use.md). See the [current evaluator guide](../../company-context/company_code/backend/app/evaluation_test/evidence_rag/README.md) for the exact report-v22 contract.
