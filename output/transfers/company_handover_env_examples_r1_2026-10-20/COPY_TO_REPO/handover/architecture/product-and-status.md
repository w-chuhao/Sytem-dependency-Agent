# Product, implemented features, and status

[Back to handbook](../README.md)

## Product purpose

The platform helps an operator answer four related questions: what systems exist, what could be affected by a change or failure, what operational evidence says about the situation, and what previous investigations taught the team. The graph provides structural context; documents and reviewed memory provide supporting knowledge. The AI coordinates approved lookups and explains their results.

This is useful for dependency reviews, change planning, incident investigation preparation, and preserving operational knowledge. Graph reachability describes possible impact. A recorded dependency does not by itself prove that a failure has propagated or identify a confirmed root cause.

## Status vocabulary

- **Implemented locally:** source exists in the current top-level application. This does not mean company rollout is complete.
- **Company reference/candidate:** code is present in the snapshot or a prepared transfer. Verify its live counterpart before relying on it.
- **Observed company behavior:** supported by the dated user-supplied runtime evidence. Observations apply to that captured interval.
- **Planned:** roadmap direction; do not demo or document it as a live integration.

## Capability inventory

| Area | Implemented behavior | Company qualification |
| --- | --- | --- |
| Graph workspace | Interactive graph, select/inspect, fit/highlight, downstream impact, upstream candidates, system filters | Present in company source; verify current data and graph authentication |
| System creation | Backend-validated systems and dependency input | Explicit application write path, separate from read-only chat |
| Dependency CSV | Preview, row errors, target resolution, explicit apply, graph refresh | Company field contract retains `protocol`; compare current parser with local simplified schema |
| Graph chat | Bounded LangGraph investigation, approved tools, reasoning, verification, graph references | AI-agent R6 was user-confirmed applied; live gateway/model behavior still needs targeted acceptance |
| Sessions | Postgres session history, state, and replay | Independent session JSON R1 fixes nested UUID/date serialization; verify inclusion |
| Evidence upload | Category selection, preview/confirm, asynchronous preparation/indexing, job status | Evidence worker and shared upload mount must both be configured |
| Conversion | Docling adapter, extraction normalization, native fallback paths | Company temporary host runtime differs from local Docling container; PDF/OCR remains unverified in recorded company checks |
| Document RAG | Filtered BM25/vector retrieval, RRF, Postgres recheck, cited child chunks, parent context | R22 packages company implementation; live index population/search remains unverified |
| Shared knowledge search | Documents plus active long-term memories through `/api/knowledge/search` and `searchKnowledge` | R23 prepared and some R23 paths observed live; R24 repairs an observed import cycle and worker settings gap |
| Memory | Session state, governed durable memory, review, jobs, pgvector recall | Historical context only; `default-team` is a visibility scope, not enterprise authentication |
| Evaluation | Retrieval-only report v19 with ranked passages and optional relevance judgments | A live v19 run was reported; quality needs labels and a reproducible baseline |
| Chat channel | Telegram adapter over backend services | Code exists; no company operational acceptance is established here |
| Live observability | Typed queries over uploaded events/metrics and ingestion metadata | These are not Prometheus, Loki, traces, or Kubernetes integrations |

## Main user journeys

### Explore dependencies

The browser loads the graph from FastAPI, which asks the graph service and Neo4j repository for structured data. The operator selects a system and switches analysis mode. Downstream analysis follows failure-impact direction. Upstream analysis identifies structural candidates that could affect the selected system. Returned IDs let the frontend highlight the same records used by chat.

### Import dependencies

The operator pastes/uploads CSV and requests preview. The service validates names, types, references, and propagation flags before any graph writes. Ambiguous or invalid rows must be corrected. The explicit apply action runs the validation path again and writes the accepted batch. Preview is not permission to apply.

### Investigate with AI

The operator asks a question. Routing resolves whether it is supported and may resolve real system IDs. The tool agent gathers approved evidence; the answer writer produces prose; the verifier checks the material claims and may request more evidence within the budget. The browser displays narrative, structured results, citations, and graph actions. A successful answer can use graph or memory without invoking document search.

### Turn a document into reusable knowledge

The operator previews and confirms an uploaded document and its system associations. The evidence worker prepares text, creates chunks and embeddings, writes Postgres, and projects active chunks into search. Retrieved original passages remain the evidence. A generated memory draft is a proposal; explicit promotion and lifecycle rules determine whether durable reusable memory is created. Company multi-source selection must retain all selected source references.

## What has not been completed

The current project is not yet a full monitoring product. It has no established live MELT pipeline (metrics, events, logs, traces), automatic Kubernetes discovery, continuous incident detection, full supervisor/specialist investigation workflow, approved remediation executor, or trained prediction model. It also has no configured cross-encoder reranker. The [future plan](../roadmap/future-platform.md) explains how to add these incrementally.

## Latest unresolved company findings

October 19 evidence establishes a running green OpenSearch node, repair of a CA path that was a directory, creation of `evidence-chunks-v1`, and a memory-backfill import failure. R24 is prepared; deployment and successful backfill are unconfirmed. The captured successful chat used system resolution and memory recall, so it cannot serve as an OpenSearch search acceptance test.

The October 14 blank browser answer remains a separate reproduction task. A later successful request does not prove that earlier symptom is resolved in every route. Capture response shape, trace, container version, and browser error state together.

Sources: [current application flow](../../docs/app/current-flow.md), [October 19 evidence](../../docs/company-context/current-session-2026-10-19.md), [company snapshot](../../company_code/README.md).
