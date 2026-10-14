# Evidence RAG Evaluation Cases

## R18 precision and combined coverage

The existing command and private case file still work. R18 adds `metrics` to
each result and `summary.qualityMetrics.byK` to the saved JSON and console.
Generation and strict pass/fail still use Rank 1 only. No re-ingestion or new
model/dependency is required. This evaluates document retrieval, not the full
chat workflow or semantic answer correctness.

For reviewed passage precision, add optional `relevanceJudgments` to each
answer case (use actual returned IDs, and judge every returned passage):

```json
"relevanceJudgments": [
  {"sourceId": "reviewed-source-id", "chunkId": "useful-chunk-id", "relevant": true},
  {"sourceId": "reviewed-source-id", "chunkId": "wrong-passage-id", "relevant": false}
]
```

The same source may contain relevant and irrelevant passages. A high hybrid
score or matching source ID never automatically establishes relevance. Review
the passage against the question and expected answer. Labels use the pair of
source and chunk IDs; re-indexing may require relabelling. Duplicate label pairs,
non-boolean relevance values, and blank IDs are rejected.

| JSON field under `results[].metrics` | Meaning |
| --- | --- |
| `precisionAtK` | Relevant distinct passages in the first K positions / K; default K=5. Includes actual returned count, duplicate count, unjudged count, and status. |
| `precisionAtK.precisionAmongReturned` | Same numerator / actual returned count; null for no returned passages. |
| `retrievedPhraseCoverageAtK` | Distinct required phrases found across the retrieved passages / distinct required phrases. |
| `generationContextPhraseCoverage` | Required-phrase coverage of the Rank-1 passage supplied to generation. |
| `generatedAnswerPhraseCoverage` | Required-phrase coverage in the generated answer; null if generation fails. |
| `passageReciprocalRankAtK` | Reciprocal rank of the first reviewed relevant passage, zero for a fully judged miss. |

All score objects expose a numeric `score` from 0 to 1 or null when unavailable.
Coverage is explicitly `normalized_literal_phrase_match`, not semantic context
recall, correctness or faithfulness. A phrase must occur inside an individual
passage; joining fragments from unrelated passages cannot manufacture a match.
Different required phrases may occur in different passages. Repeated normalized
reference phrases count once in the new metrics.

Precision is null (`unlabelled` or `incomplete_labels`) until all returned
passages have reviewed judgments. The empty list `relevanceJudgments: []` means
labels were supplied but none exist: nonempty results remain unjudged; an empty
answerable search scores zero. Insufficient-evidence cases have no precision or
coverage score and continue to use the separate strict abstention metric.
Duplicate returned passages do not add precision credit. Fewer than K results
still use K as the Precision@K denominator. K follows the configured bounded
retrieval limit (1 to 20), so a run at K=3 is never described as Precision@5.

Summary metrics are macro averages per case, grouped by K, with explicit scored
and unscored case counts. Generation errors are counted separately. Existing
`answerSpanCoverage` remains the legacy micro-average generated-phrase score;
`answerSourceRecallAt1/3/5` remain compatibility keys for any-expected-source hit
rates, not multi-source recall. Existing pass rate is the Rank-1 phrase/source
assertion pass rate, not an overall semantic accuracy claim.

Each `retrievedTopK` entry preserves full text, citation, section, source/chunk
IDs, semantic/lexical/hybrid scores, reviewed relevance (null if unlabelled),
duplicate status, numeric phrase coverage, and `usedForGeneration`. Hybrid
scores are query-relative ranking values, not correctness probabilities, and
are not averaged into a quality score. Full retrieved text and scores also
print in the console report.

Suggested workflow: run existing cases; inspect all returned passages; add
reviewed judgments; rerun into a new report filename. Keep a held-out reviewed
set for comparisons. Never label only the first passage or silently mark new
unreviewed candidates irrelevant. No Ragas or LLM judge is added in R18.

Offline verification (no database/model calls):

```sh
python -m pytest backend/tests/test_evidence_rag_evaluation.py backend/tests/test_evidence_rag_metrics.py -q -k 'not filled_evidence_rag_cases_against_live_retrieval and not cases_have_a_valid_contract'
```

Use the existing live command below with a new filename such as
`/app/data/evidence_uploads/evaluation-reports/aps-baseline-r18.json`.

The evaluator reads the company-local `evaluation_cases.json`. Keep this filled
file outside source transfers and Git because it contains internal evidence
identifiers and expected answers. `evaluation_cases.sample.json` remains an
optional checked-in starting point, but the test suite does not require or load
the sample file.

Each case records the user question, the evidence expected to support it, and the
expected answer or abstention. This runner is deliberately **document-only**:
it retrieves up to five ranked chunks for retrieval metrics, gives only Rank 1
to the configured text model, and saves the generated answer beside it. It does not run graph,
dependency, memory, or other tools. Start with 75 to 150 direct-document,
identifier, follow-up, and insufficient-evidence cases.

Use `POST /api/evidence/search` with the question to find the real `sourceId` values.

For `answer` cases, `expectedAnswerSpans` are the short factual phrases that
must occur in the generated answer. Use a distinctive phrase such as `30
seconds`, not a whole evidence paragraph: the model may safely paraphrase the
source. Matching normalizes case and whitespace and checks substring presence,
not equality with the entire answer. Extra surrounding text does not fail a
case. Paraphrases such as `half a minute` versus `30 seconds` can still fail
literal phrase matching; use short required facts rather than whole paragraphs.
Do not use whole-text similarity as a pass threshold or loosen assertions just
to accept unrelated answers. Phrase coverage does not verify semantic correctness,
contradictions, or whether additional generated claims are supported.

For `insufficient_evidence` cases, leave `expectedSourceIds`, `expectedChunkIds`, and `expectedAnswerSpans` empty. These cases measure whether the system avoids confident but unrelated answers.

## Find the source ID

Usually, one uploaded document is one evidence source, so most cases need one
value in `expectedSourceIds`. The field is a list only because a future
multi-document answer can expect more than one source.

The simplest way to get the ID is from the upload-preview response. After
uploading a document through `POST /api/evidence/uploads/preview`, copy its
`sourceId` value:

```json
{
  "sourceId": "2a5d0000-0000-0000-0000-000000000001",
  "status": "draft"
}
```

After the source is confirmed and processed, you can also search it through
`POST /api/evidence/search`. Every returned result includes the same source ID:

```json
{
  "sourceId": "2a5d0000-0000-0000-0000-000000000001",
  "chunkId": "8c910000-0000-0000-0000-000000000001",
  "citation": "payment-runbook.docx · Mitigation actions"
}
```

`expectedSourceIds` is optional for answer cases. Start with `[]` when you do
not yet know which source should win; inspect the Rank-1 source in the report,
then add its ID back as a strict source assertion after review.
`expectedAnswerSpans` remains required for
answer cases. Keep `expectedChunkIds` and `expectedCitations` empty unless you
specifically need to measure exact-passage ranking; those values can change
after a document is re-chunked or re-indexed.

`systemIds` is passed to the current retrieval service as an optional filter.
Leave it as `[]` to search all active evidence. Retrieved results still report
their confirmed `systemIds` in the evaluation JSON as `returnedSystemIds`.
When `standaloneRetrievalQuery` is populated, retrieval uses that reviewed
query while answer generation still receives the original user question.
This makes conversational follow-up cases measurable without adding another
live model call. The runner also applies these optional structured filters:
`documentType`, `lifecycleStatus`, and ISO `sourceDate` (`YYYY-MM-DD`). Unknown
filter names and malformed dates are rejected. Document type and source date
must exist in source metadata (category slugs are also accepted as document
types); filters do not infer missing metadata.

The evaluator intentionally makes one retrieval call only. If a case returns
zero results with `systemIds`, investigate source-to-system associations in a
separate search rather than adding a fallback result to this top-one comparison.

## Run it

The contract check is safe and does not call Postgres or an embedding provider:

```powershell
pytest backend/tests/test_evidence_rag_evaluation.py -q
```

After filling in `evaluation_cases.json`, run the live retrieval evaluation explicitly:

```powershell
$env:RUN_EVIDENCE_RAG_EVALUATION = "1"
pytest backend/tests/test_evidence_rag_evaluation.py -q -rA
```

The same benchmark can run without pytest. On the company Linux/Coder machine,
run it inside the backend container so it uses the container's approved CA,
application environment, and persistent evidence-upload volume:

```bash
docker compose exec \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=5 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/r15-baseline.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

Do not use PowerShell's `$env:NAME = "value"` syntax in Bash. Avoid running
the company benchmark with host Python when `SSL_CERT_FILE` points to a
container-only certificate path; keep TLS verification enabled and use the
container command above. For a local Windows PowerShell checkout only, use:

```powershell
$env:EVIDENCE_RAG_EVALUATION_REPORT = "backend/evaluation_reports/baseline.json"
python -m backend.app.evaluation_test.evidence_rag.runner
```

The runner defaults to the existing `default-team` evidence scope. Set
`EVIDENCE_RAG_EVALUATION_SCOPE` only when evaluating a different scope; case
files do not need a `scopeId` field.

Inside a Docker/Podman backend container, the application package is rooted at
`/app`; run the same test as `python -m pytest tests/test_evidence_rag_evaluation.py -q -rA`.

The live runner calls the existing `EvidenceRetrievalService` through
`EvidenceService`, with a default retrieval limit of five, then calls the
configured application text model using Rank 1 only and an evidence-grounded
answer prompt. Set `EVIDENCE_RAG_EVALUATION_LIMIT` from 1 to 20 when a different
diagnostic depth is required. It requires
the normal Postgres, embedding, and text-model configuration. Source IDs,
chunk IDs, and citations remain optional strict retrieval checks;
`expectedAnswerSpans` now validate the generated answer.

For repeatable before/after comparisons, set
`EVIDENCE_RAG_EVALUATION_REPORT` to a writable JSON path. The report records
source Recall@1/3/5, mean reciprocal rank, generated-answer span coverage, and the strict
zero-result-and-abstention accuracy for `insufficient_evidence` cases. This is
a document-only answer benchmark; it does not measure graph dependencies or
multi-document synthesis.

The live pytest output prints one compact comparison per case: question,
expected answer, the returned source ID, the Rank-1 chunk used for generation,
its semantic, lexical, and hybrid scores, and the generated answer. When no
chunk is returned, the source and all three scores are explicitly unavailable.
A failure reason is shown only for failed cases. Every retrieved rank also
prints expected-phrase coverage (`none`, `partial`, `full`, or `unlabelled`),
matched/expected phrase counts, found and missing phrases, text character count,
and source/chunk IDs. Retrieval assertions and generated-answer phrase checks
are displayed separately. Lower-ranked hits remain diagnostic and do not turn
a Rank-1 failure into a passing case.

## Inspect a result

Each saved result exposes `returnedSourceId`, `semanticScore`, `lexicalScore`,
and `hybridScore` at the top level, including explicit `null` values when Rank
1 is absent. It also contains `caseId`, `passed`, `question`, `expectedAnswer`,
`retrievedRank1`, and `generatedAnswer`, plus `reason` or `generationError`
when applicable. `retrievedRank1` preserves the exact text, source ID, chunk
ID, filename, citation, section, and the same three scores. The hybrid score is
relative to that query's candidate set, not a confidence percentage. Keep the
report private because it contains internal evidence and model output.

`retrievedTopK` now preserves each passage's text, section, scores, and phrase
coverage. `firstFullAnswerRank` identifies the first individual chunk containing
all required phrases; it is `null` when none does, including no-answer cases
without phrase labels. This differs from `expectedSourceRank`: the right source
can return a passage that does not contain the answer. `generatedAnswerCoverage`
shows found/missing phrases in the model output; `retrievalPassed` reflects source,
chunk, and citation assertions, while `generationPassed` reflects model-call
success and generated-answer checks. Neither is a claim-level grounding verdict.

For example, `Rank 1: answer=full (2/2 phrases)` with a failed generation check
means the supplied text contains the required phrases but the generated answer
does not. Inspect the wording and omissions before changing chunking. A full
hit only at Rank 3 suggests an ordering issue. Partial hits across several ranks
suggest fragmented context, but the Rank-1 generator never sees those other
chunks. Character count makes long context visible; it is not a measured noise
ratio. Shorter chunking or bounded context extraction should be evaluated on
selected documents only after confirming that excess context is the problem.

The generated answer comes from a real configured-model call, and a failed
model call fails the case rather than being hidden. It uses no graph/dependency
information, so do not use this report as proof of an impact-analysis answer;
evaluate that separately when graph behavior matters.

Only cases with non-empty `expectedSourceIds` count toward source recall at
one. An answer case without a source assertion can still pass when its generated
answer contains the expected spans; inspect `retrievedRank1.sourceId` before
turning it into a strict source-labelled case.

The live benchmark is strict: any failed case makes pytest return exit status
`1`, even when the report was written successfully. This is a benchmark score,
not a Docker or embedding-provider crash. The configured report path is inside
the persistent `evidence_uploads` volume, not the Git working tree. To retain
an ignored repository copy after a run, use:

```bash
mkdir -p backend/evaluation_reports
docker compose exec backend cat /app/data/evidence_uploads/evaluation-reports/r15-baseline.json > backend/evaluation_reports/r15-baseline.json
```

`/backend/evaluation_reports/` is ignored by the repository because reports
contain internal evidence IDs and retrieved text excerpts.
