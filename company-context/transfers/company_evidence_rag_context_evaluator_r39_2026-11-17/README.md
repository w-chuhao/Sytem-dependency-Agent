# Evidence R39: retrieval evaluator v23 with bounded context

Narrow additive, **non-cumulative** evaluator update prepared November 17, 2026.
Built from the reconciled company candidate, not the Windows application's model
implementation. One document search (default K=10), then up to three distinct
anchor expansions (window=1). Detailed output is now the default. Initial ranked
metrics stay separate from expanded cited-child coverage; parent-only matches
remain diagnostic. No ingestion, ranking, provider, prompt, schema or data change.

## Required existing baseline

Require evaluator **R25, R26, R27 and R28**, plus the company's **R32** retrieval
baseline and its prerequisites/equivalent merged source: evidence **R5-R19,
R22 (incorporating R20/R21), R23/R24, R29/R30/R31**, AI-agent **R1-R6**, and
compatible Docling **R9/R10**. These labels identify source contracts, not a
requirement to recover retired ZIPs. Compare the live implementation first.
R32 provides the current filtering/ranking/reranker path; R22 provides scoped
parent/child context. Existing parent-passage schema/data must already work.
This package does not migrate or repair an older baseline.

R33/R36 V5 and R37/R38 answer-presentation changes are not installation
prerequisites for this evaluator; preserve them when present. This update
neither installs nor removes any chat version, and includes no earlier app
release. R39 continues the evidence-family sequence after R38, even though
R25-R28 were the earlier evaluator-specific revisions.

Unchanged `retrieval.py` is the sole carried-forward Python file: the replaced
runner directly requires its lightweight company factory and filtered backend
adapter. It is included as a tightly coupled dependency. No other earlier
production files are carried forward. Existing metrics.py, diagnostics.py,
scoring.py, relevance/ and package __init__.py remain from the required baseline.
The context service/repository and configured embedding/reranker clients also
remain installed production dependencies, not files in this package.

## Copy individual files into remote NGINe Coder

1. **Locally:** unzip into a new folder outside all project checkouts. Keep the
   ZIP and this root README local; ZIP upload/remote unzip is not the workflow.
2. **In Coder:** inspect the actual live checkout and running Compose services.
   Stage loose files outside the live checkout when practical. Compare each
   listed destination with live source. Merge newer/conflicting edits instead
   of overwriting them; create new files at their exact paths.
3. Copy/paste only these seven destination files, with LF line endings:

- `backend/app/evaluation_test/evidence_rag/runner.py`
- `backend/app/evaluation_test/evidence_rag/cases.py`
- `backend/app/evaluation_test/evidence_rag/expansion.py`
- `backend/app/evaluation_test/evidence_rag/report_context.py`
- `backend/app/evaluation_test/evidence_rag/retrieval.py`
- `backend/app/evaluation_test/evidence_rag/README.md`
- `backend/app/evaluation_test/evidence_rag/context-evaluation.md`

The nested evaluator README is a destination guide; the root README is local
handoff instructions. No JSON members are included and no transport renames are
needed. Keep the existing private evaluation_cases.json and report destinations.
Do not copy a sample over private cases or change .env, credentials, model
routes, embedding dimensions, TLS/Nexus configuration, volumes or uploaded data.

## Rebuild and verify in Coder

All commands below run in the **verified live company repository root**, after
comparison/copy, never in the local extraction directory. Inspect the live
Compose file first. The snapshot has backend, memory-worker and evidence-worker
sharing one backend image. If a service is absent from the verified live file,
omit only that absent service from the recreation command.

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
docker compose ps
```

Use the existing storage/rebuild runbook in handover/code-changes.md if build
space is insufficient. Keep persistent volumes; no volume deletion or data
reset is part of this transfer. Do not replace company Dockerfiles or Compose.
No frontend rebuild, dependency installation, migration, backfill, document
refresh or re-embedding is required for this evaluator-only change.

Import/default smoke check (does not query databases or call models):

```sh
docker compose exec -T backend python -c 'import inspect; from app.evaluation_test.evidence_rag.runner import run_evaluation; p=inspect.signature(run_evaluation).parameters; assert p["context_anchors"].default == 3; assert p["context_window"].default == 1; assert p["verbose"].default is True; print("v23 evaluator imports/defaults OK")'
```

## Explicit opt-in private retrieval comparison

Use the existing private case file and team scope. If an override is required,
add EVIDENCE_RAG_EVALUATION_CASES and EVIDENCE_RAG_EVALUATION_SCOPE to **both**
commands below. Keep corpus, cases, scope, K and retrieval settings unchanged.
The existing Compose private-case mount/default path is retained.

These commands perform real retrieval: query embeddings and any configured
retrieval reranker may call their existing providers. AI_JUDGE=0 prevents
passage-judge calls; no agent, answer writer, memory search or query-rewriting
model is invoked. No new API credentials or model assignment is introduced.

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/retrieval-v23-baseline.json \
  backend python -m app.evaluation_test.evidence_rag.runner

docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/retrieval-v23-expanded.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

Use new report filenames if those paths already contain results you want to
retain. Reports persist in the configured evidence-upload volume and remain
private. File output is silent on success; check generatedAt, reportVersion=23,
case-file hash, actual backend/reranker diagnostics, initial metrics and separate
contextExpansion scores/errors. Corpus freshness is not verified automatically.
A low quality score exits 0; search/context/configuration/report-write failures
exit nonzero. Context failures preserve initial search scores and exclude partial
expanded scores from the aggregate. No live acceptance is implied by this ZIP.

## Local verification and delivery status

Company evaluator/compact/metrics/judge/adapter/context and V4 retrieval suites:
**157 passed, 2 skipped**, using controlled offline dependencies. Skips cover
absent private cases and opt-in live retrieval. Tests remain available in the
maintained company snapshot under backend/tests; none are shipped in this ZIP.
Syntax, source-byte agreement after LF normalization, archive CRC and exclusions
were checked locally. Prepared only: sending, live comparison, copying, rebuild,
provider compatibility, corpus freshness and quality improvement are unverified.
