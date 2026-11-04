# Application features and user workflows

[Back to handbook](../README.md)

## What the platform helps operators do

The platform helps an operator answer four related questions: what systems exist, what could be affected by a change or failure, what operational evidence says about the situation, and what previous investigations taught the team. The graph provides structural context; documents and reviewed memory provide supporting knowledge. The AI coordinates approved lookups and explains their results.

This is useful for dependency reviews, change planning, incident investigation preparation, and preserving operational knowledge. Graph reachability describes possible impact. A recorded dependency does not by itself prove that a failure has propagated or identify a confirmed root cause.

## Features available today

| Area | Behavior |
| --- | --- |
| Graph workspace | Selection, inspection, filters, highlighting, downstream impact, and upstream analysis |
| Systems and CSV | Backend validation, row-level preview, target resolution, and explicit apply |
| AI investigation | Bounded LangGraph workflow, approved tools, writer/verifier roles, graph IDs, and citations |
| Sessions | Saved conversations, replay, normalized history, and bounded follow-up context |
| Evidence | Document review, section selection, asynchronous conversion/indexing, and job status |
| Retrieval | Hybrid document/memory search, parent context, Postgres validation, and citations |
| Memory | Durable reviewed knowledge, lifecycle rules, embeddings, and background jobs |
| Content quality | Grouped prose, heading recovery, bounded splitting, noise filtering, and deduplication |
| Refresh | Cached processing, transactional replacement, citation guards, and retryable indexing |
| Document review | Source-backed fields, summaries, FAQ pairs, and procedure representations |
| Ranking | Optional rank fusion, exact-term boosts, and bounded HTTP reranking |
| Evaluation | Document-only metrics, literal coverage/rank, and separate human/AI precision |
| Channels | Telegram adapter over backend services |

## How users complete the main tasks

### Explore dependencies

The browser loads the graph from FastAPI, which asks the graph service and Neo4j repository for structured data. The operator selects a system and switches analysis mode. Downstream analysis follows failure-impact direction. Upstream analysis identifies structural candidates that could affect the selected system. Returned IDs let the frontend highlight the same records used by chat.

### Import dependencies

The operator pastes/uploads CSV and requests preview. The service validates names, types, references, and propagation flags before any graph writes. Ambiguous or invalid rows must be corrected. The explicit apply action runs the validation path again and writes the accepted batch. Preview is not permission to apply.

### Investigate with AI

The operator asks a question. Routing resolves whether it is supported and may resolve real system IDs. The tool agent gathers approved evidence; the answer writer produces prose; the verifier checks the material claims and may request more evidence within the budget. The browser displays narrative, structured results, citations, and graph actions. A successful answer can use graph or memory without invoking document search.

### Upload a document and create reviewed reusable knowledge

The operator previews and confirms an uploaded document and its system associations. The evidence worker prepares text, creates chunks and embeddings, writes Postgres, and projects active chunks into search. Retrieved original passages remain the evidence. A generated memory draft is a proposal; explicit promotion and lifecycle rules determine whether durable reusable memory is created. Company multi-source selection must retain all selected source references.

## Planned features

Add live metrics/log/event/trace tools, Kubernetes discovery, continuous detection,
incident investigation, and evidence timelines. Extend these with controlled
notifications and remediation proposals. Consider prediction after collecting
reviewed incident and normal-operation examples.

See the [future plan](../roadmap/future-platform.md) for delivery order and
completion criteria.
