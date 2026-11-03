# System Dependency Platform: company handover

Updated: **2 November 2026**. Latest supplied evaluator evidence: **22 October 2026**;
shared document/memory OpenSearch search observed **20 October 2026**.

This handbook is for the person taking ownership of the application in the company Linux/Coder environment. It explains the product, infrastructure, implemented behavior, source code, operational constraints, unfinished work, and intended direction. It is documentation in the current repository; it is not a deployment bundle, database backup, or new transfer revision.

To move the AI-assisted company workflow into OpenCode, use the
[workflow export guide](../.codex/skills/company-code-context/references/workflow-export.md).
The current bundle contains only the skill. Unzip locally, then copy/paste its
listed files into remote NGINe Coder; ZIP upload is unavailable. This handbook
and the reference hub are not bundled. Compare live source before code changes.

## What the project does

The project began as a system dependency viewer. It now combines an interactive dependency graph, controlled CSV import, AI-assisted investigation, uploaded-document retrieval, and reviewed operational memory. Its intended destination is an observability and dependency intelligence platform: understand what depends on a system, gather evidence about a problem, explain likely causes, and retain reviewed lessons for later investigations.

The dependency graph remains central. Today, the app can explain *potential dependency impact* from graph relationships. It cannot establish a live outage simply because a user asks whether a system is down. Kubernetes discovery, live metrics/log queries, continuous detection, and a full incident supervisor are future work.

## Infrastructure at a glance

```mermaid
flowchart LR
    User[Browser] --> UI[React / Vite / Cytoscape]
    UI --> API[FastAPI]
    API --> Graph[(Neo4j: dependencies)]
    API --> SQL[(Postgres + pgvector: authoritative application state)]
    API --> Search[(OpenSearch: rebuildable search indexes)]
    API --> AI[Approved company AI gateway]
    EW[Evidence worker] --> SQL
    EW --> Search
    EW --> Convert[Company host Docling runtime]
    EW --> AI
    MW[Memory worker] --> SQL
    MW --> Search
    MW --> AI
    API --- Files[Shared evidence upload volume]
    EW --- Files
```

This diagram describes implemented code and prepared company overlays. October
20 evidence shows one successful shared search using OpenSearch for documents
and active memory without fallback. Corpus completeness, exact live revision
composition and broader quality still need acceptance. R29 quality changes and
R30 refresh are prepared candidates; their company deployment is unconfirmed.
R31 document review adds a nine-file overlay; use the
[manual-copy update guide](future-changes.md#r31-manual-file-copy-update) and
[November 2 recovery checkpoint](../company-context/archive/sessions/current-session-2026-11-02.md).
Successful conversion recovery and R31 acceptance remain unconfirmed.

## Read in this order

For installation and testing, start with [step-by-step setup instructions](setup-instructions/README.md). They cover company Coder prerequisites, CA trust, private configuration, retained or empty test databases, temporary Docling and recovery, OpenSearch, functional tests, and a separate personal local-development path.

| Chapter | What it gives the new owner |
| --- | --- |
| [Setup instructions](setup-instructions/README.md) | Ordered installation, startup, testing, recovery, and setup history |
| [Initial setup commands](initial-setup.md) | Retained or empty test stores, schema order, Docling and first search population |
| [Future changes and recovery](future-changes.md) | Low-disk rebuild, RAG changes, search repair, workspace refresh and clearing |
| [Company environment examples](environment-examples/README.md) | Repository-shaped templates, private destinations, and generated Docling settings |
| [Product and implementation status](architecture/product-and-status.md) | Features, user journeys, completed work, and deployment uncertainty |
| [System architecture](architecture/system-design.md) | Components, storage ownership, request flows, and trust boundaries |
| [Frontend](development/frontend.md) | Pages, hooks, API clients, graph state, and UI contracts |
| [Backend](development/backend.md) | Routes, service domains, repositories, workers, and extension patterns |
| [Neo4j](data/neo4j.md) | Dependency direction, traversal rules, IDs, CSV, and company schema differences |
| [Postgres](data/postgres.md) | Sessions, evidence, memory, embeddings, schemas, and recovery boundaries |
| [RAG and OpenSearch](data/rag-and-opensearch.md) | Ingestion, parent/child passages, hybrid search, citations, and backfills |
| [AI investigation](ai/investigation-workflow.md) | LangGraph, model roles, tools, verifier, budgets, and response shape |
| [Memory](ai/memory-and-review.md) | Session continuity, durable knowledge, review, and evidence precedence |
| [Company environment](company/environment.md) | Coder, Podman, Nexus, TLS, configuration, ports, and data volumes |
| [Company operations](company/operations.md) | Safe update, restart, projection repair, and troubleshooting procedures |
| [Company source and revisions](company/source-and-revisions.md) | Snapshot provenance, R-series dependencies, and latest live evidence |
| [Verification and evaluation](quality/verification-and-evaluation.md) | Report-v22 retrieval metrics, optional AI precision, failures and live acceptance |
| [Future plan](roadmap/future-platform.md) | Ordered roadmap, design choices, non-goals, and acceptance criteria |
| [Glossary and source map](reference/glossary-and-source-map.md) | Terminology and links into maintained documentation |

## The most important handover distinction

There are three different references:

1. **Top-level `backend/` and `frontend/`:** current local development source. This environment can use provider code and deployment settings that must not go to the company machine.
2. **`company_code/`:** the company source reference, based on the September 1 snapshot with selected later updates. Its heading records October 13, with later explanatory notes. It has not been refreshed from the live checkout and predates the R22-R24 search overlays.
3. **The live company checkout and running containers:** the authority for what is actually deployed. It is not accessible or verified by this documentation task.

Transfers under `company-context/transfers/` bridge some of those gaps. A prepared ZIP is evidence of a candidate change, not proof it was copied, rebuilt, configured, or accepted. Read [source and revisions](company/source-and-revisions.md) before selecting code.

## Immediate priorities for the incoming owner

- Establish the actual company checkout, source revision, image versions, and named-volume mounts.
- Establish the exact R22-R30 merged state; a successful search trace does not prove every transfer was applied.
- Verify both search projections, direct search diagnostics, citations, and worker configuration.
- Reproduce a document question through browser chat and check the actual tool trace.
- Keep the R28/report-v22 evaluator baseline, investigate the separate full-run judge/cache error, and retain a small human-reviewed passage set.
- Compare R29 filtering on unchanged data, then trial R30 refresh on one stored source and review affected chunk/citation labels.
- Establish an approved backup/restore procedure; refresh and projection repair do not require clearing application data.

## Latest changes for the incoming owner

- **R25-R28:** document-only report v22, default/maximum ten passages, literal
  answer coverage/rank and separate human/optional AI precision. R28 judges in
  batches of five with compact labels and inherits the verifier output budget.
  One smoke succeeded; a later full run failed in judging/cache handling.
- **R29:** grouped document prose, recovered headings, sentence/word splitting,
  body-aware noise filtering and conservative same-location duplicate removal.
- **R30:** opt-in stored-document refresh with version tracking, cached work,
  transactional source replacement and retryable search reconciliation. Routine
  runs do not restart containers; installing new code still needs rebuilding
  and recreating the API and both workers. Citation/section ambiguity can block
  a source for review. See [company operations](company/operations.md#stored-document-refresh-r30).
- **Other retained changes:** CSV preview pagination is a separate frontend
  transfer; session UUID/date serialization and company field/provider contracts
  remain independent prerequisites. Preview/apply and memory review boundaries stay.
- **Transfer storage:** only the latest R30 ZIP remains. Older extracted transfer
  folders were retained after content/hash verification; use the [transfer index](../company-context/transfers/README.md).


For ongoing engineering, [AGENTS.md](../AGENTS.md), [the project README](../README.md), [documentation index](../docs/index.md), and current source remain the maintained references. This handbook provides an onboarding path through them.
