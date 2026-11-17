# Document retrieval evaluator

[Handbook](../README.md) | [Shortcut commands](../shortcut-command.md)

Run commands from the company Coder project root containing `compose.yaml`.
The evaluator searches existing documents and checks reviewed expected phrases.
It does not run the chat agent or generate an answer. Query embeddings and any
configured retrieval reranker still use their existing providers.

## Print the full test report

Use `VERBOSE=1` and an empty `REPORT` value. This prints every question, retrieved
passage, citation, score and context-expansion step to the terminal.

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT= \
  backend python -m app.evaluation_test.evidence_rag.runner
```

## Print the summarised report

Use `VERBOSE=0`. This prints summary metrics and a short outcome per question.
Search and context settings are the same as the full-report command.

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT= \
  backend python -m app.evaluation_test.evidence_rag.runner
```

## Save a report instead

In either command, replace the empty REPORT assignment with:

```text
-e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evaluation-reports/retrieval-full.json
```

Keep `VERBOSE=1` for full JSON; use `VERBOSE=0` and a filename such as
`retrieval-summary.json` for summarised JSON. Saving a report is silent on
success. Choose a new filename to retain previous results.

Print a saved full report:

```sh
docker compose exec -T backend python -m json.tool /app/data/evaluation-reports/retrieval-full.json
```

The location is inside the backend container, outside the upload volume. To keep
reports across container recreation, copy them to the Coder checkout first:

```sh
mkdir -p backend/evaluation_reports
docker compose exec -T backend cat /app/data/evaluation-reports/retrieval-full.json > backend/evaluation_reports/retrieval-full.json
```

Check command success before using the copy. The checkout directory is Git-ignored;
report passage text is private.

## Variables

All variables below use the prefix `EVIDENCE_RAG_EVALUATION_`. Add each `-e`
assignment before `backend` in the command.

| Variable suffix | Meaning |
| --- | --- |
| `VERBOSE` | `1`: full report. `0`: summarised report. Default is full. |
| `REPORT` | Empty: print readable text. A file path: save JSON instead. Directories are created automatically. |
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
  -> expand first distinct anchors -> cited children and diagnostic parent text
  -> separate expanded coverage -> full or summarised output
```

Initial metrics measure literal phrase coverage, complete-answer hit/rank and
optional human-labelled passage precision. Expansion adds cited children to
all initial passages; parent-only text never earns hit credit. Full output
shows both stages; summarised output keeps their outcomes separate.

Report detail does not change the search policy. For a search-only comparison,
set CONTEXT_ANCHORS=0 and use the same cases, corpus, scope and ranking settings.
Do not refresh documents between comparison runs.

Exit 0 means execution completed, even when retrieval misses expected facts.
Execution errors return nonzero. Failed expansions preserve initial scores and
are excluded from expanded-quality averages. These scores do not measure final
chat-answer correctness. See [technical scoring details](../../backend/app/evaluation_test/evidence_rag/README.md#metrics-and-interpretation).
