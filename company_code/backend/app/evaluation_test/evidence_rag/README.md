# Retrieval-only evidence evaluation — report v19

This company evaluator measures document retrieval independently of answer
quality and live-chat tool routing. It searches once per case, makes embedding
calls, and never constructs an answer-generation client. Retrieval ranking,
chunking, ingestion, and chat behavior are unchanged.

## Run

From the company backend directory:

```sh
EVIDENCE_RAG_EVALUATION_CASES=app/evaluation_test/evidence_rag/evaluation_cases.json \
EVIDENCE_RAG_EVALUATION_REPORT=/tmp/evidence-retrieval-v19.json \
python -m app.evaluation_test.evidence_rag.runner
```

Existing environment variables remain supported:

- `EVIDENCE_RAG_EVALUATION_CASES`: private case file; defaults beside runner.py.
- `EVIDENCE_RAG_EVALUATION_SCOPE`: optional scope override; otherwise the case
  file scope, then `default-team`.
- `EVIDENCE_RAG_EVALUATION_LIMIT`: default 5, bounded to 1–20.
- `EVIDENCE_RAG_EVALUATION_REPORT`: optional output path. Use a new filename
  for v19 so historical R18 reports remain unchanged.

Exit code 0 means evaluation completed, including runs with zero-quality
metrics. Invalid input, provider/database errors, malformed retrieval results,
and report-writing failures return nonzero. Errors are never converted into
empty successful searches. A failed run does not write a new report; an existing
file at the output path is not evidence that the latest run succeeded.

## Existing case files

The existing case contract is retained: `caseId`, `question`, `expectedOutcome`,
`systemIds`, `filters`, `conversationHistory`, `expectedSourceIds`,
`expectedChunkIds`, `expectedCitations`, and `expectedAnswerSpans`.
`standaloneRetrievalQuery` is used when present. Filters remain limited to
`documentType`, `lifecycleStatus`, and ISO `sourceDate`. Placeholders must be
filled before live execution.

`answer_with_graph_context` remains readable and is measured as an answerable
retrieval case; no graph tools run. Conversation history remains accepted but
this benchmark does not evaluate conversational query rewriting.

For passage metrics, add optional manual `relevanceJudgments`:

```json
"relevanceJudgments": [
  {"sourceId": "document-id", "chunkId": "label-only", "relevant": false},
  {"sourceId": "document-id", "chunkId": "owner-update", "relevant": true}
]
```

Review relevance against the question. Matching a document ID, a retrieval
score, or expected phrases never automatically establishes relevance. Labels
use both source and chunk IDs; re-indexing can require relabelling. Missing
labels stay unscored rather than becoming implicit negatives. Duplicate label
pairs and malformed labels are rejected.

## Report and metrics

The JSON schema intentionally changes to report version 19, with
`evaluationMode: "retrieval-only"`. Run identity and retrieval limit occur once.
`results` contains answerable cases. `insufficientEvidenceResults` is a separate
inspection group showing result counts and passages without quality metrics.
No-result searches alone do not prove insufficient evidence.

Each case retains the question/query, filters, configured systems, expected
phrases, and `referenceLabels` (expected sources/chunks/citations and any manual
judgments). Each passage occurs once under `retrievedTopK`, in its original
rank position, with full text, IDs, citation, available location/system metadata,
reviewed `relevant`, identity `duplicate`, and `matchedPhraseIndices`.
Indices are zero-based positions in that case's `expectedAnswerSpans`.
Repeated normalized reference phrases use their first original index and count
once. Coverage and missing indices are derived in the console rather than
repeating phrases and counts throughout the JSON.

Passage ranking scores occur once under `scores.semantic`, `scores.lexical`,
and `scores.hybrid`. They are diagnostic ranking signals, not probabilities,
accuracy, or benchmark averages. Empty optional provenance fields are omitted.

Case `metrics.byK` contains supported cutoffs 1, 3, and 5, plus the configured
limit if different. For example, limit 4 reports 1/3/4 and limit 10 reports
1/3/5/10. A cutoff is still scored when fewer passages were returned.

| Case metric | Definition |
| --- | --- |
| `sourceHit` | 1 if any expected document appears within K; 0 for a miss; null without expected document labels. This is Hit@K, not multi-document recall. |
| `precision` | Reviewed relevant distinct passage identities in the first K positions divided by K. |
| `passageReciprocalRank` | 1 divided by the first reviewed relevant passage rank within K; 0 for a fully judged miss. |
| `literalPhraseCoverage` | Distinct normalized expected phrases found within individual retrieved passages, divided by distinct expected phrases. |
| `relevanceStatus` | `scored`, `unlabelled`, or `incomplete_labels` for that cutoff. |

Precision and passage reciprocal rank require all returned passages within the
cutoff to have manual labels. An explicitly supplied label list permits an
empty result set to score zero; an omitted label list stays unscored. Repeated
source/chunk identities receive no extra precision credit but retain rank
positions. Identical text with different identities is separately reviewable.

Different phrases can occur in different passages, but fragments cannot be
joined across passage boundaries to manufacture a match. Phrase matching is
case-insensitive and whitespace-normalized literal substring matching, not
semantic correctness or faithfulness.

`summary.qualityMetrics.byK` macro-averages each metric across answerable scored
cases. Passage reciprocal rank becomes `passageMRR` in the summary. Every
metric exposes `score`, `scoredCaseCount`, and `unscoredCaseCount`; null means
unmeasured. Inspection cases are excluded from both denominators.

Generated answers, generation/context metrics, combined pass/fail, source MRR,
legacy answer-span coverage, repeated Rank-1 views/scores, and insufficient-
evidence accuracy are removed. Recall@K needs a reviewed relevant-passage
reference set and is deferred; nDCG and MAP are also deferred. There is no
new model, migration, re-ingestion, or evaluation-library dependency.

## Verification

From the company snapshot root (or the live checkout with matching tests):

```sh
PYTHONPATH=backend python -m pytest backend/tests/test_evidence_rag_evaluation.py \
  backend/tests/test_evidence_rag_metrics.py -q
```

The live test is disabled unless `RUN_EVIDENCE_RAG_EVALUATION=1` is explicitly
set. Low metric scores do not fail it; input/retrieval failures do. Use the
standalone command above for a private live report without pytest.

Offline regressions cover cutoffs, label completeness, duplicates, fewer-than-K
and empty results, normalization, split evidence, schema/console repetition,
CLI errors, and client construction. The synthetic ABC owner case has a source
hit at rank 1, no expected phrase at rank 1, and full coverage at ranks 3 and 5;
all five passages remain visible. This does not establish live-company quality.
