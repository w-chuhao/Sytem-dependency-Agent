# Interview Preparation

These guides explain the application design, implementation choices, and
future extensions through detailed examples and interview questions.

The interview material includes six application-design guides and a companion
guide to AI-assisted development. Read the application guides in order for the
overall story, then use the development guide to prepare the resume discussion
about Codex, custom skills, and project context.

| Order | Guide | What it contains |
| --- | --- | --- |
| 1 | [Backend and frontend](backend-and-frontend.md) | Product mental model, React/TypeScript/Vite/Cytoscape choices, FastAPI layering, modular monolith trade-offs, Neo4j/Postgres ownership, user workflows, and project narrative |
| 2 | [API design and request flows](api-design-and-request-flows.md) | Typed contracts, frontend-to-backend request tracing, Neo4j driver and Postgres SQL calls, four user-journey walkthroughs plus shared search and document review, CRUD scenarios, actual code and model calls |
| 3 | [Agent design](agent-design.md) | LangGraph, configurable tool-agent routing, ReAct, shared document/memory search, conversational retrieval, evidence-sufficiency recovery, and writer/verifier roles |
| 4 | [RAG design](rag-design.md) | Ingestion, Bronze/Silver/Gold, extraction and Docling, enrichment, source-aware chunking, embeddings, lexical/vector/metadata indexes, hybrid retrieval, citations, memory, evaluation, and the implemented versus extended operational pipeline |
| 5 | [RAG evaluator](rag-evaluator.md) | How document retrieval searches once, scores literal answer coverage/rank, separates human and AI precision, caches judgments, reports failures, and distinguishes retrieval tests from conversational-agent tests |
| 6 | [Reliability and day-2 operations](reliability-and-day-2-operations.md) | Deployment versus document refresh, projection repair, retries, recovery, and broader production reliability design |
| 7 | [AI-assisted development](ai-assisted-development.md) | Codex collaboration, Agent-Skills and four custom skills, layered project context, developer responsibility, validation, and interview examples |

## What is implemented, company-specific, or still a design exercise

Use the source tree and entry point when explaining a feature. A checked-in
implementation is different from proof that it is running in company Coder.

| Area | Current source behavior | Evidence to inspect |
| --- | --- | --- |
| Graph and CSV | Stable system IDs, directed impact, protocol-compatible dependency fields, preview validation and explicit apply | [Graph queries](../../backend/app/repositories/graph_queries.py), [CSV fields](../../backend/app/services/csv_import/csv_import_fields.py) |
| Browser | Graph with Chat/Inspector dock, HTML saved-chat chooser, paginated CSV preview, document proposal review | [Mounted graph workspace](../../frontend/src/components/GraphWorkspace.tsx), [app routes](../../frontend/src/App.tsx) |
| AI investigation | One bounded tool loop with tool-agent, writer and verifier roles; follow-up query hints and structured coverage recovery | [Workflow](../../backend/app/services/ai_agent/langgraph_workflow/workflow.py), [nodes](../../backend/app/services/ai_agent/langgraph_workflow/nodes.py) |
| Document review and ranking | Optional source-backed representations, Postgres RRF, exact-term boosts and an HTTP reranker adapter; ranking experiments default off | [Review](../../backend/app/services/evidence/document_review.py), [retrieval](../../backend/app/services/evidence/retrieval.py) |
| Search and memory | OpenSearch candidates, Postgres authority/fallback, document and active-memory search, separate governed recall | [Shared search](../../backend/app/services/knowledge/service.py), [memory service](../../backend/app/services/memory/long_term/service.py) |
| Evaluator | report, one document search per case, literal metrics and separate optional AI precision; no agent replay | [Runner](../../backend/app/evaluation_test/evidence_rag/runner.py), [case scoring](../../backend/app/evaluation_test/evidence_rag/cases.py) |
| Company-specific behavior | Host Docling manager, stored-source refresh CLI, bounded graph reachability, and model-selected session-context loading | [Company source status](../../company-context/company_code/README.md), [source/update guide](../../handover/company/source-code-and-update-process.md) |
| Future controls | Live telemetry/discovery, supervisor/specialist investigations, claim-level grounding, production identity, versioned APIs, canaries and full readiness/SLO tooling | [Future architecture](../future-architecture.md), [agent roadmap](../ai/agent-roadmap.md) |

Local text and embedding clients use Google GenAI; the tool-agent client is
OpenAI-compatible. Company text/embedding clients use the approved compatible
gateway. A configured Qwen model name does not adapt the local SDK. Likewise,
local impact queries still use variable-length Cypher while the company
repository has a bounded edge-snapshot traversal. Explain the implementation
you actually inspected.

The company snapshot includes the conversational-retrieval candidate prepared
on November 4; its [source status](../../company-context/company_code/README.md)
and [revision ledger](../../company-context/transfers/versions.md) do not establish
sending, deployment, or live quality. These guides document code behavior,
not a claim of production acceptance.

## Where the previous material went

The original agent-and-RAG study guide and the newer resume/system-design guide
have been merged by topic, not replaced with short summaries. Shared sections
appear once; distinct explanations, examples, code excerpts, interview answers,
and detailed architecture explanations are retained. The original agent and RAG chapters now live
in **Agent design** and **RAG design**. System-design and application material
lives in **Backend and frontend**, and the newer endpoint/code walkthroughs
live in **API design and request flows**.

The current implementation includes asynchronous ingestion, Docling conversion
with an explicitly selected native alternative, parent/child passages, OpenSearch
hybrid document/active-memory search, authoritative Postgres records and fallback,
and a document-retrieval evaluator. Content processing includes chunk/result quality controls; stored-document refresh
supports refreshing stored documents without uploading again. Prometheus/Loki/Kubernetes and several production controls
remain extended design material.

An overview, a detailed explanation, and a short interview answer may discuss
the same concept in different ways. Those are retained where they provide
distinct context rather than being identical copies. API versioning is kept
with reliability because its explanation depends on compatibility and rollback;
the API guide links directly to it.

## Narrative scope

These guides retain detailed completed-architecture scenarios for study, but
separate them from implemented code and company deployment evidence. Do not
claim a scenario feature or personal achievement merely because it appears in
a diagram. In particular, dedicated exact-identifier indexing, an installed and
qualified cross-encoder model, generalized extraction-run lineage, live telemetry/discovery, API
version routing, canaries and full readiness/SLO tooling are not established by
the present implementation.

For deployment and operator context, see the [handover](../../handover/README.md).
