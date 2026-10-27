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

## Current evidence evaluator: R19/report v19

The company evaluator is **retrieval-only**. It searches once per case, retains the ranked returned passages, and never creates an answer-generation client. Embedding calls still occur. It is independent of live LangGraph routing and browser rendering.

From the company `backend/` directory with approved private cases/settings:

```sh
EVIDENCE_RAG_EVALUATION_CASES=app/evaluation_test/evidence_rag/evaluation_cases.json \
EVIDENCE_RAG_EVALUATION_REPORT=/tmp/evidence-retrieval-v19.json \
python -m app.evaluation_test.evidence_rag.runner
```

Scope can be supplied through `EVIDENCE_RAG_EVALUATION_SCOPE`; otherwise use the case scope, then `default-team`. Limit defaults to five and is bounded to 1-20. Use distinct report names and retain the dataset/index/model identity with each baseline. Private cases and full reports can contain sensitive content and do not belong in a general source transfer.

Exit zero means the run completed, even if retrieval quality is zero. Invalid input or provider/database/report-writing failures return nonzero. An old output file is not evidence that a failed rerun succeeded.

## Interpret the metrics correctly

| Metric | Meaning | Common wrong conclusion |
| --- | --- | --- |
| Source Hit@K | At least one expected document appears in first K | The answer-bearing passage was found |
| Reviewed Precision@K | Distinct reviewed relevant passages in first K divided by K | Unlabeled passages are irrelevant |
| Passage MRR@K | Mean reciprocal rank of the first reviewed relevant passage | Same as source rank or phrase matching |
| Literal phrase coverage | Normalized expected phrases present within returned passages | Semantic correctness, factuality or answer faithfulness |
| Semantic/lexical/hybrid score | Ranking diagnostic from that search | Probability the answer is correct |

Precision and passage reciprocal rank need complete manual judgments for returned passage identities within the cutoff. Null means unmeasured or incompletely labeled; zero means a measured miss. Summary denominators expose scored/unscored case counts. Insufficient-evidence cases form a separate inspection group. Reindexing that changes child identities can invalidate previous labels.

The historical owner-question example retrieved the right document at rank one but the actual owner name in a lower-ranked chunk. That demonstrates why source hit is weaker than answer coverage. The October 14 reported phrase coverage `0.0417`, with unspecified cutoff and only two ingested documents, cannot establish Docling failure or semantic accuracy.

## Practical quality investigation

Choose 5-10 representative questions. Verify approved source text contains the expected answer. Inspect extraction output, then whether the answer survives chunking, then ranks 1/5/20, and finally the generated answer/citations in chat. Label a small returned-passage set manually. Compare Postgres and OpenSearch on the same corpus, scope, filters and model before changing multiple variables.

If the answer is absent from the corpus/chunks, fix ingestion or source coverage. If it is present in candidates but ranked too low, investigate query/filters/fusion and evaluate a reranker. If retrieved passages answer correctly but chat does not, inspect tool selection, context composition, writer/verifier behavior and UI response handling.

Answer Hit@K, first complete-answer rank and answer reciprocal rank are proposed retrieval diagnostics, not current R19 metrics. A future implementation should define how complete expected phrase coverage across passage prefixes is measured and keep that separate from reviewed semantic relevance.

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

Keep acceptance evidence free of secrets and use approved private storage for sensitive passages. Record accepted source/image identities, completed checks, open gaps and owners using the [first-use procedure](../setup-instructions/06-testing-and-first-use.md). See the [current evaluator guide](../../company_code/backend/app/evaluation_test/evidence_rag/README.md) for the exact v19 contract.
