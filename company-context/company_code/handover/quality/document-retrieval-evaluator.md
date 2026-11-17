# Document retrieval evaluator

[Handbook](../README.md) | [Shortcut commands](../shortcut-command.md)

Run commands from the company Coder project root containing `compose.yaml`.
The evaluator searches existing documents and checks reviewed expected phrases.
It does not run the chat agent or generate an answer. Query embeddings and any
configured retrieval reranker still use their existing providers.

## Write the full test report to the workspace

Use `VERBOSE=1` and `REPORT=-`. The command writes an overall summary, per-case
metrics, then passage text with source/chunk IDs directly into your Coder workspace.
It creates the directory and file automatically; no container report is created.

```sh
mkdir -p backend/app/data/evaluation-reports && \
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=- \
  backend python -m app.evaluation_test.evidence_rag.runner > backend/app/data/evaluation-reports/retrieval-full.json
```

## Write the summarised report to the workspace

Use `VERBOSE=0`. This writes summary metrics and a short outcome per question.
Search and context settings are the same as the full-report command.

```sh
mkdir -p backend/app/data/evaluation-reports && \
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=- \
  backend python -m app.evaluation_test.evidence_rag.runner > backend/app/data/evaluation-reports/retrieval-summary.json
```

## File location

From the Coder project root, reports appear in:

```text
backend/app/data/evaluation-reports/retrieval-full.json
backend/app/data/evaluation-reports/retrieval-summary.json
```

`>` is handled by the Coder shell and creates the file in the checkout, not in
Docker. The evaluation still runs in the backend service, but its JSON is streamed
directly to that file. Embedding logs/errors remain in the terminal. Open the
file in Coder; no copy command or pre-created file is needed. These private
report files are Git-ignored. A failed run can leave an empty/partial output;
check the command exit status before using it.

For readable terminal output instead, use REPORT empty and remove `> ...`.

## Variables

All variables below use the prefix `EVIDENCE_RAG_EVALUATION_`. Add each `-e`
assignment before `backend` in the command.

| Variable suffix | Meaning |
| --- | --- |
| `VERBOSE` | `1`: full report. `0`: summarised report. Default is full. |
| `REPORT` | `-`: stream JSON for `> workspace-file.json`; empty: readable terminal output. An explicit path still means a path inside the container. |
| `LIMIT` | Number of initial passages requested per question; default/max 10, minimum 1. |
| `CONTEXT_ANCHORS` | Number of distinct retrieved passages to expand; default 3, allowed 0-10. Use 0 for search-only evaluation. |
| `CONTEXT_WINDOW` | Eligible neighboring children on each side of an anchor; default 1, allowed 0-2. Existing source/parent boundaries apply. |
| `AI_JUDGE` | Keep 0 for this retrieval test. Setting 1 separately enables model-based passage judging. |
| `CASES` | Private JSON case-file path **inside the container**. Default: `/app/app/evaluation_test/evidence_rag/evaluation_cases.json`. |
| `SCOPE` | Team override. Otherwise use dataset `scopeId`, then `default-team`. |

For another case file/team, insert these assignments with your actual values:

```text
-e EVIDENCE_RAG_EVALUATION_CASES=/app/app/evaluation_test/evidence_rag/evaluation_cases.json
-e EVIDENCE_RAG_EVALUATION_SCOPE=default-team
```

The existing Compose mount must make the private case file available inside the
container. Keep reviewed questions and `expectedAnswerSpans` in that file; see
[the case format](../../backend/app/evaluation_test/evidence_rag/README.md#existing-test-cases).

## Flow and scores

```text
Reviewed question/query and scope
  -> one document search -> initial ranked passages and metrics
  -> expand first distinct anchors -> additional cited children
  -> separate expanded coverage -> full or summarised output
```

Initial metrics measure literal phrase coverage, complete-answer hit/rank and
optional human-labelled precision, passage MRR, Recall and NDCG. Expansion adds cited children to
all initial passages; parent-only text never earns hit credit. Full output
shows both stages; summarised output keeps their outcomes separate.

Full cases show @1, @3, @5 and @10 metrics up to LIMIT, then initial passages
and deduplicated additional children. Passages have text/sourceId/chunkId only.
Summarised output omits passage text. LIMIT controls passages, not case count.

Optional `relevanceJudgments` labels enable precision and passage MRR. Recall
and binary NDCG additionally require `relevanceJudgmentsComplete: true`, a
complete relevant set and labels for all returned passages within the cutoff.
Missing labels show null with a reason; existing phrase scores still work.
See [label examples](../../backend/app/evaluation_test/evidence_rag/README.md#complete-references-for-recall-and-ndcg).

Report detail does not change the search policy. For a search-only comparison,
set CONTEXT_ANCHORS=0 and use the same cases, corpus, scope and ranking settings.
Do not refresh documents between comparison runs.

Exit 0 means execution completed, even when retrieval misses expected facts.
Execution errors return nonzero. Failed expansions preserve initial scores and
are excluded from expanded-quality averages. These scores do not measure final
chat-answer correctness. See [technical scoring details](../../backend/app/evaluation_test/evidence_rag/README.md#metrics-and-interpretation).
