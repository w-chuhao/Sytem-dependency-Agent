# Evaluator AI judging and image lifecycle - October 22, 2026

## Later session: successful smoke, incident diagnosis and R29 candidate

The user supplied the expected R28 smoke report for one case: v22, compact,
K=10, literal hit rank 2, coverage 1.0, answer MRR 0.5, AI precision 0.4,
Qwen verifier/new label rubric, two judge batches, zero cache hits/errors,
OpenSearch and no fallback. This supersedes the earlier pending-smoke status
below for that one run. A later full benchmark reported judge/cache failure
and exit 1; the specific categories/counts remain unavailable.

An incident evaluator case and live app trace established different search
queries and evidence scope: evaluator documents only, app original wording
plus documents/active memory in a fresh session. The app got restoration
passages absent from the evaluator's top ten. The expected compound sentence
is not a verbatim source span. Heading/date-only retrieved chunks are a real
quality issue. The source itself has conflicting stability/closure durations.
No final app answer text was supplied for independent correctness grading.

The user authorized ingestion/retrieval improvements first. Prepared
[R29](../../transfers/company_evidence_content_quality_r29_2026-10-22/README.md)
implements a shared body-quality policy, coherent bounded Docling prose,
section recovery, sentence/word splitting and conservative same-location
deduplication. Company converter options and R23 OpenSearch behavior are
preserved in the five-file overlay. Tests/verification are recorded in its
VERIFICATION.txt; the older snapshot Postgres path is checked separately.
No live source, settings, data, images or volumes changed. No benchmark gain
is claimed. Filter-only rollout can use existing chunks; improved chunking
needs new preparation. Identical uploads reuse old sources; controlled
per-source reprocessing is a separate follow-up, as are semantic evaluation
and bounded reranking experiments.

## Authority and status

This checkpoint combines source changes and offline checks performed locally
with sanitized user-supplied company evaluator output. The company checkout was
not accessed or refreshed from live. R27 behavior is evidenced by a company run
and diagnostic request; R28 is prepared and tested offline, with company copying,
image rebuild, recreation and successful model judging still unconfirmed.
No database, index, uploaded file, private setting or volume was changed here.
This context-only refresh does not create a new transfer revision or modify
the prepared R27/R28 archives.

## Evaluator decisions and transfers

Keep the existing evaluator rather than introducing Ragas. It tests uploaded
document retrieval through the existing OpenSearch-first evidence path and
Postgres validation/fallback. It does not replay the complete graph-chat workflow
or evaluate generated answers, graph correctness, memory retrieval or abstention.

| Revision | Resulting behavior |
| --- | --- |
| R25 | Document-only answer-hit/rank metrics and backend/fallback diagnostics. |
| R26 | One search, default/maximum ten passages, compact hit rank or miss details; stop literal phrase checks on the first complete answer prefix. |
| R27 | Report v22 adds compact coverage, answer MRR, separate human precision and optional AI precision; private judge details/cache. |
| R28 | Label-only AI judgments, short batch IDs, concise prompts and inherited client output budget; no generated reasons or quote validation. |

R28 is an additive two-file overlay over R27 and its documented baseline. Use
the [R28 instructions](../../transfers/company_evidence_rag_compact_judge_r28_2026-10-22/README.md),
the [transfer ledger](../../references/transfer-revisions.md) and the
[transfer index](../../transfers/README.md). Stage outside the company
checkout, compare/merge only `FILES_TO_COPY.txt` paths, then rebuild the shared
backend image and recreate its consumers. Earlier ZIPs remain unchanged.

Existing private cases need no schema edits: retain reviewed questions and
`expectedAnswerSpans`. Human source/chunk labels are optional and are never
overwritten or blended with AI judgments. No opaque combined score was added;
use answer MRR alongside hit rate, coverage, precision and scored/error counts.
Coverage is literal phrase coverage, not corpus recall. Precision uses distinct
relevant returned IDs divided by K, including missing result slots in K.

## Confirmed company failure and correction

The supplied report was generated at `2026-10-22T06:57:54.257818+00:00`:

- model `qwen3-5-122b`, rubric `passage-relevance-v1`, five passages per batch;
- 46 batch requests, 30 errors, zero cache hits and zero cache-persistence errors;
- judge latency 479,547.604 ms, approximately eight minutes;
- errors were reported across 20 cases as `provider_error`.

A diagnostic retry of one five-passage batch for `maintenance-plan-owner`
confirmed `finish_reason=length` at a 4,096-token output limit, with 736 visible
response characters. The user reports the configured verifier budget is 16,384.
R27 explicitly passed 4,096 at the call site, overriding that setting. This proves
truncation for the diagnostic request; it does not prove the cause of all 30
errors. Reasoning-token consumption was discussed as a possible explanation
for the small visible response, but no token-usage breakdown was supplied.

R28 removes the evaluator override. The existing company client applies its
configured budget; local calls keep their existing client/provider defaults.
No private setting or model assignment is replaced. Known length failures now
appear as `output_truncated` instead of a generic provider error.

## Final token-saving choice

Keep **five passages per model call**, evaluating all top ten: normally two
uncached model batches per case. The earlier two-passage proposal was superseded
by the user's choice of five with compact labels to avoid repeated prompt context.
Batching groups judge requests; document retrieval still runs only once per case.
Stopping judgment at the first hit would not measure Precision@10 noise.

The prompt contains question, expected facts, passage text and populated
system/filter context and headings. Source/chunk IDs, citations, cache hashes,
retrieval scores and human labels remain backend-side. The model returns only
a short ID and relevant/irrelevant/uncertain label. Backend validation requires
one supported label per supplied ID and maps IDs to actual passages. It cannot
guarantee semantic relevance. Spot-check a small human-reviewed sample.

Rubric `passage-relevance-v2-labels` isolates new judgments from older cache
entries without deleting them. The first v2 run requires fresh judgments;
identical subsequent v2 inputs reuse them. Failed batches are not cached;
uncertain labels are cached and make their case AI precision null. The output
budget is a ceiling, not a required spend; compact prompts/labels reduce overhead
but do not guarantee less total reasoning-token use or eliminate truncation.

## Reports and next live check

With `EVIDENCE_RAG_EVALUATION_REPORT` configured, the report is written to the
file rather than printed; execution errors still go to stderr. The normal
company path is `/app/data/evidence_uploads/evaluation-reports/aps-baseline.json`,
copied to the selected host file `backend/evaluation_reports/aps-baseline.json`.
Its private `.judge-details.json` sidecar retains text, actual identities and
labels; `.relevance-judge-cache.json` stores reusable judgments. Keep them out of
Git/transfers. Atomic sidecar/cache writes and safe host copies use temporary
files that are renamed/removed after success.

Judge failure can save deterministic results and still exit 1. The success-only
host-copy shell block then skips copying, so the editor may still show an old
host report. Verify `generatedAt` before treating an existing file as a new run.
The diagnostic script's exit 0 only meant it caught and printed the exception;
its printed `finish_reason=length` still represented a failed model request.

Before the next full run, use the R28 README's one-case smoke command for
`maintenance-plan-owner`. Check the model/rubric, new timestamp, backend/fallback,
error counts and scored/unscored AI counts. Exit 0 alone does not prove a scored
AI result: valid uncertainty can also exit 0.

## Verification and deployment boundary

R28: **110 local and 116 company-focused tests passed**, with two private/live
checks skipped in each environment. Tests cover configured 16,384-token company
budget inheritance, compact schemas, reordered short-ID mapping, cache behavior,
truncation diagnostics, unchanged deterministic/precision scores and silent file
output. Standard-library preflight passed before/after a rehearsal using actual
R23–R27 source contracts. Transferred code scored mixed synthetic judgments and
reused all ten cached labels while preserving a legacy entry. ZIP integrity and
the exact two-file scope were checked; no live provider/database call was made.

The user discussed disk usage from rebuilds. Builds and container recreation
are separate: a build produces/reuses image content and updates the image tag;
recreation replaces the consumer container. Old image content/build cache can
remain, and `--no-cache` does not clean them. This is not evidence that every
rebuild must be preceded by deletion. See [image lifecycle and cleanup](../../environment/coder-environment.md#image-rebuilds-container-recreation-and-disk-usage).
No cleanup, rebuild, image deletion or deployment was performed or confirmed.
