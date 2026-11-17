# Retrieval and context expansion

The default report is detailed. Each answer case makes one document search
(K=10 by default), then expands the first three distinct retrieved source/chunk
pairs with the production context service, window=1. Expansion runs even when
initial retrieval already hits. This is a fixed benchmark policy, not an
agent decision or another search. No recursive expansion or evaluator retry occurs.
Production active-source/team checks, parent boundaries, limits and truncation
remain in effect. No refresh, re-ingestion, index rebuild or migration is needed.

`retrievedTopK` and `metricsByK` remain the initial ranked search only.
Full output shows the compact overall summary, per-case metrics, initial passages
and `expandedPassages`. Each passage has only sourceId, chunkId and text.
Additional cited children are deduplicated against initial and prior expanded IDs.
Parent text and verbose step payloads are omitted. Scoring still starts with
**all initial top-K passages** and adds only distinct cited children. Whole
phrases must occur within individual passages; fragments are never joined.
Parent-only facts never score.
`firstCompleteExpansionStep` is null when the initial search already hits or
expansion never completes the answer. Expansion steps are not search ranks
and have no MRR.

Per-case `expandedCoverage`, `expandedHit`, and `coverageGain` live inside
`contextExpansion`. `summary.contextExpansion` macro-averages only completed
answer expansions and exposes scored/unscored counts, completed steps,
execution errors and total expansion latency. Empty retrieval scores a
completed expanded miss without context calls. Negatives remain inspection-only.
Anchors=0 omits per-case expansion and leaves aggregate expanded quality unscored.
Failures preserve initial metrics and continue later steps/cases, marking
expansion `partial`, with short anchor/error entries in full output. Partial scores are diagnostic, excluded from expanded
averages, and produce a nonzero CLI exit. Low quality scores alone still exit 0.

`runContext` records the case-file SHA256 and non-secret settings: embedding
model/dimensions, configured backend/ranking/boost/reranker settings, K and
expansion policy. URLs and keys are excluded. Corpus freshness is explicitly
not verified. The clean view retains case backend/fallback and configured reranker settings;
internal per-passage ranking diagnostics are omitted. Search latency
includes reranking but excludes context and judging.

- `EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS`: integer 0-10, default **3**.
- `EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW`: integer 0-2, default **1**.
- `EVIDENCE_RAG_EVALUATION_VERBOSE`: unset or `1` selects detailed output;
  explicit `0` selects compact output with a small expansion outcome per case.
- Set `EVIDENCE_RAG_EVALUATION_AI_JUDGE=0` for the focused benchmark. Embeddings
  and the configured retrieval reranker are allowed; no agent, answer writer,
  judge, memory search or conversational rewriting runs. The older explicitly
  opt-in passage judge remains available separately.

## Explicit opt-in live comparison

Run from the **live company checkout root**, with matching evaluator files
installed after live comparison. These commands query private evidence; offline
pytest does not run them. Keep the same private cases, corpus, scope and settings.
Preserve existing model routes, TLS and credentials.

```bash
mkdir -p backend/app/data/evaluation-reports && \
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=0 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=- \
  backend python -m app.evaluation_test.evidence_rag.runner > backend/app/data/evaluation-reports/retrieval-baseline.json

docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=0 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS=3 \
  -e EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW=1 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=- \
  backend python -m app.evaluation_test.evidence_rag.runner > backend/app/data/evaluation-reports/retrieval-expanded.json
```

Add existing `EVIDENCE_RAG_EVALUATION_CASES` and
`EVIDENCE_RAG_EVALUATION_SCOPE` overrides to **both** commands when needed.
Inspect errors, hashes and settings before comparing baseline metrics and
expanded coverage. Repeated searches may differ if data or services change.
No corpus snapshot or quality gain is established by this implementation.
Private case files and reports stay outside Git and transfers.

For local PowerShell, run from the selected source root with its configured
Python environment, set the same variables and a Git-ignored report destination,
then run `python -m backend.app.evaluation_test.evidence_rag.runner`.
Use distinct destinations for the two anchor settings. Local embedding provider
behavior remains separate from the company adapter's provider-neutral clients.

## Write directly to a Coder workspace file

Set `EVIDENCE_RAG_EVALUATION_REPORT=-` and redirect stdout with
`> backend/app/data/evaluation-reports/retrieval-full.json` in the Coder shell.
The shell creates the workspace file; the evaluator stores no report in Docker.
Create the directory with `mkdir -p` in the same command as shown above.
Logs/errors are sent to stderr, keeping JSON clean. Use VERBOSE=1 for full JSON
or VERBOSE=0 for summarised JSON. AI_JUDGE must be 0 in this mode to prevent
container-side judge/cache artifacts. Private workspace reports are Git-ignored.
An empty REPORT still prints readable text; an explicit path retains the older
option of saving inside the container. Use the workspace-streaming commands
for normal handover operation. A failed command may leave an empty output file;
inspect its exit status. No copy step or pre-created report file is needed.
