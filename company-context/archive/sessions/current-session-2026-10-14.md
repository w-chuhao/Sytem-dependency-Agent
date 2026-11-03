# Company RAG and chat diagnosis - October 14, 2026

> Historical diagnosis. The later October 16 R22 implementation makes
> OpenSearch the configured primary uploaded-evidence search path and adds
> parent/child passages. Keep the observations below as the pre-OpenSearch
> baseline; use [the October 16 handover](current-session-2026-10-16.md) for
> current rollout state.

## Observed state

- The user confirms a company evaluation report with `reportVersion: 19`.
  R19 is retrieval-only: it performs one evidence search per case and has no
  generated-answer score. This confirms that an R19 evaluator ran, but does not
  establish that all prepared transfers or the latest app images were deployed.
- The user reports two currently ingested documents, high Source Hit, literal
  phrase coverage of `0.0417` at an unspecified cutoff, and null remaining
  passage relevance metrics. The private report and per-case passages were not
  provided, so no exact failure rate or cause has been established. Source Hit
  is weak with two documents; null Precision/MRR means relevance judgments are
  absent or incomplete, not that retrieval scored zero.
- The user reports that several test questions get accurate answers in the app,
  while early evaluation questions appear to return similar results. No paired
  app response and R19 case has been supplied yet.
- A later app attempt showed no answer on the web page. The user reports that
  the browser Network panel showed no request, even after following the earlier
  inspection instructions. They intend to retry the prompt. No final HTTP
  status, complete tool trace, browser Console error, or completed answer has
  been shared.
- The partial backend log shows a new session with no stored history, a
  successful `resolveSystemReference` call for one system, and then
  `recallLongTermMemory`. The user says `searchUploadedEvidence` was absent from
  the trace; the pasted excerpt stops inside the memory result because later
  content is sensitive. Memory recall accepted one system-matched item. The
  Neo4j warning about an absent optional `displayName` property does not by
  itself identify the cause of the blank browser response.

## What the code establishes

- The evaluator uses `standaloneRetrievalQuery` when present, otherwise the
  question, plus fixed case systems/filters, and calls `EvidenceRetrievalService`
  once. It accepts but does not use conversation history for query rewriting,
  and it does not run graph, memory, answer generation, or verification.
- The app can route to LangGraph, choose several tools and search arguments,
  use memory/graph data, generate an answer, and verify it. R19 and the app share
  the underlying evidence retrieval service when the app actually calls
  `searchUploadedEvidence`; they do not share an end-to-end workflow. Agent R6
  has no mandatory document search for every question. An absent evidence tool
  call may therefore be a tool-selection issue, not a retrieval failure.
- R19 can search Docling-indexed chunks because Docling indexing writes into
  the same evidence store. It does not measure conversion quality. Docling's
  current normalizer creates chunks per element or table row, prefixes headings,
  and also creates a document-profile chunk. Literal phrase coverage requires
  expected text inside individual passages after case/whitespace normalization;
  it can miss paraphrases, split facts, or changed table formatting. Profile
  chunks receive a retrieval bonus for owner/version/effective-date queries.
- In the company snapshot Compose setup, backend and frontend source are built
  into images; only the private evaluator case file is bind-mounted. Source
  merges require rebuilding the affected image and recreating its consumers.
  First verify the actual checkout, branch and commit contain the desired merge;
  building an older `main` would deploy older code. Rebuilds do not guarantee a
  different model tool choice. Preserve named volumes and private configuration.
- The frontend sends `POST /api/ai/query-graph` and waits for its response
  before rendering an answer. If the observed server logs belong to this chat
  request, the request reached the backend. The missing browser output remains
  open until its final HTTP status or timeout and browser error are known.

## Next diagnosis in the following chat

1. For the blank response, obtain only non-sensitive facts: whether the page
   stays loading or shows an error, whether the backend logs the final
   `POST /api/ai/query-graph` completion and its status, and the completed list
   of tool names. If the Network panel is empty even during a page reload,
   troubleshoot browser recording separately. Do not request private tool
   arguments, memory contents, raw document text, or credentials by default.
2. Verify the live checkout/branch/commit and whether backend/frontend images
   were rebuilt after the latest merge. If backend source changed, rebuild the
   shared backend image and recreate backend, memory-worker and evidence-worker;
   rebuild/recreate frontend only if its source changed. Check the current
   Compose file before applying snapshot commands. Do not clear data or volumes.
3. For a completed app answer that *does* call `searchUploadedEvidence`, compare
   its tool query, system IDs, filters, limit, optional source ID and returned
   chunk IDs with the same R19 case's retrieval query/settings/top-K. If no
   evidence call occurs, first diagnose app tool selection or use of graph/memory.
4. For 5-10 representative R19 cases, inspect whether the answer-bearing fact
   is in top 5, ranks 6-20, indexed chunks outside top 20, or only the source
   document. This separates metric wording, rank limit/ranking, and Docling
   extraction/chunking failures. Repeated chunk IDs across distinct questions
   warrant comparison of their fixed retrieval queries.
5. Add manual `relevanceJudgments` in the private `evaluation_cases.json`, keyed
   by each returned `(sourceId, chunkId)` pair. Label every distinct identity
   inside a scored cutoff, then rerun R19; a small reviewed subset is enough to
   make its own Precision/MRR scored while other cases remain unscored. The
   snapshot Compose bind-mounts this host case file read-only into the backend,
   so host edits need no image rebuild if the live mount matches the snapshot.

At this checkpoint, the `0.0417` literal phrase coverage alone did not justify
an OpenSearch migration. The later implementation decision supersedes that
recommendation, but the need for reviewed baseline cases remains.
No retrieval, routing, frontend, Docling, or deployment change was made during
this diagnosis; this note is a handover of findings and open checks.
