# Interview Study Guide: System Dependency Intelligence Platform

This is a teaching guide for explaining the system in an interview. It focuses on the ideas, workflows, and design choices behind the product rather than on individual files or implementation minutiae.

The product starts as a dependency-graph application and grows into an evidence-based investigation platform. Its purpose is to help an operator answer questions such as:

- What could be affected if this service fails?
- Which upstream systems are plausible causes?
- What does the available operational evidence say?
- Does this resemble a previous incident, and what was learned then?
- Which claim is supported by graph facts, current evidence, or historical memory?

## Contents

1. The product idea and mental model
2. Frontend, backend, API, and storage choices
3. How an investigation flows through the application
4. The agentic workflow: LangGraph, tools, ReAct, reasoning, and verification
5. RAG explained from first principles
6. RAG pipeline at a glance: ingestion, Bronze/Silver/Gold, chunking, embeddings, retrieval, and answers
7. The complete operational RAG pipeline: retrieval, evaluation, learning, and observability
8. Interview-ready explanations and glossary

---

# 1. The product idea and mental model

## The problem

When a service degrades, useful information is normally fragmented. One engineer knows the dependency map. Another knows a runbook. A previous incident report may contain the real fix. Logs and metrics may show the current symptom, but they do not automatically explain which systems are affected or what previous incidents teach us.

This platform brings those forms of knowledge together without pretending they are the same kind of truth.

```text
Dependency graph     -> current structural truth
Operational evidence -> documents, incident reports, runbooks, and signals
Long-term memory     -> reviewed lessons from earlier investigations
AI workflow          -> controlled way to gather, compare, explain, and verify
```

The key design principle is that each source has a different job.

| Source | What it answers best | What it must not be used to prove |
| --- | --- | --- |
| Neo4j dependency graph | Current topology, blast radius, upstream candidates | Historical cause or live operational health by itself |
| Current logs and metrics | What is happening now in a bounded time window | The whole dependency impact without graph context |
| Documents and RAG evidence | Runbook procedure, incident facts, deployment context, system documentation | A current outage unless current evidence supports it |
| Long-term memory | Reusable lessons, failure patterns, prior resolutions | Current state or current dependency topology |
| AI model | Tool selection, synthesis, ranking, explanation | Database truth or unrestricted query execution |

That separation is the difference between a useful operational assistant and a chatbot that sounds confident but mixes unrelated evidence.

## The product in one minute

> I built a dependency-intelligence platform for investigating service problems. The user sees a live dependency graph, can import and inspect systems, and can ask a governed AI assistant questions about impact, root-cause candidates, uploaded evidence, and previously reviewed incident knowledge. Neo4j owns dependency facts, Postgres owns sessions, evidence, memory, and audit state, and LangGraph coordinates a bounded tool-using workflow. The future design turns the evidence layer into a full operational RAG pipeline with staged ingestion, source-aware chunking, hybrid retrieval, evaluation, and observability integrations.

## Information versus authority

The system treats the graph, documents, memories, and models as evidence with different levels of authority.

For example, a previous incident memory can say, “Payment API timeouts were previously caused by a connection-pool exhaustion after a deployment.” That may be extremely useful. It should guide the investigation, suggest a check, and explain a possible pattern. It cannot prove that the current Payment API timeout has the same cause. The system still needs current graph, log, metric, deployment, or incident evidence.

This is why the platform is designed around grounded answers and citations instead of asking one model to “know everything.”

---

# 2. Frontend, backend, API, and storage choices

## Frontend: React, TypeScript, Vite, and Cytoscape

The frontend is an interactive workspace rather than a static dashboard.

React was chosen because the product has several connected but independently changing views: graph exploration, selected-node inspection, CSV import, AI chat, evidence upload, and memory review. React lets each feature remain a focused component while state changes can update the rest of the interface predictably.

TypeScript provides static type checking, which is especially important for graph data. It helps ensure that nodes, edges, system IDs, evidence references, and chat responses match the expected frontend contracts, reducing errors caused by missing or incorrectly shaped data.

Vite keeps development and production builds fast. It is a practical choice for a React application that benefits from rapid feedback while the graph and AI workflow evolve.

Cytoscape is used because service dependencies are naturally a graph problem. A graph library gives the user abilities that a table cannot provide: follow directed edges, select a system, highlight an impact path, inspect relationships, and see the shape of a dependency cluster.

The frontend is deliberately thin in its authority. It renders data and sends user intent to the API. It does not contain database credentials, construct Cypher, generate embeddings, or call model providers directly.

## Backend: FastAPI as the application boundary

FastAPI is a good fit because this product needs typed HTTP contracts, asynchronous request handling, validation, and clear API documentation. It also works naturally with Pydantic models, which helps make payloads predictable.

The backend is organized conceptually into three layers:

```text
Route layer
  Receives HTTP requests and returns HTTP responses.

Service layer
  Applies product rules and coordinates workflows.

Repository layer
  Owns database-specific reads and writes.
```

This separation is useful because an API route should not contain graph traversal logic, and an AI prompt should not contain database queries. It also makes the system easier to test: a service can be tested with controlled repositories and model clients, while a repository can be tested with known database results.

## API design: stable contracts over clever endpoints

The API uses normal REST and multipart upload patterns because the frontend needs familiar operations:

- retrieve graph data;
- preview a CSV import before applying it;
- create or resume an investigation session;
- submit a chat question;
- upload and review evidence;
- poll a long-running ingestion job;
- review or approve durable memory.

The important API idea is not the URL shape. It is that responses return stable identifiers. A graph answer can identify nodes and edges for the UI to select or highlight. An evidence result can identify a source and a precise chunk. A memory result can identify the reviewed record that influenced an answer.

Stable IDs make an AI answer inspectable and actionable. “Payments may be affected” is weaker than “these three systems and these two dependency edges were returned by the graph traversal.”

## Why two databases

The project deliberately uses different stores for different data shapes.

### Neo4j: dependency truth

A dependency network is a graph. A `System` node represents an application or infrastructure component. A directed `AFFECTS` relationship describes failure-impact direction: if the source degrades, the target may be affected.

Neo4j is useful because graph traversal is its natural workload. It can efficiently answer questions like “what is downstream of this system?” and “which upstream systems could contribute to this failure?”

### Postgres: application state, evidence, and memory

Postgres stores durable application information:

- chat sessions and session state;
- user and audit information;
- reviewed long-term memory;
- evidence source metadata and ingestion jobs;
- extracted chunks, full-text indexes, and embeddings;
- review status, lifecycle, and ownership rules.

Postgres is a strong fit because those records need transactions, explicit lifecycle states, relational links, filtering, and auditability. With pgvector and full-text search, it also provides a practical RAG baseline before a separate search platform becomes necessary.

## The storage boundary in one sentence

> Neo4j answers how systems relate. Postgres records what the application knows, what evidence it has processed, and what humans have approved. AI models can reason over bounded results but do not become the source of truth.

---

# 3. How an investigation flows through the application

This section teaches the workflow as an operator experiences it.

## Workflow A: explore a dependency graph

1. The user opens the graph workspace.
2. The frontend asks the backend for systems and directed dependency relationships.
3. The backend reads the graph from Neo4j and returns stable nodes and edges.
4. Cytoscape renders the topology.
5. The user selects a system, sees its properties, and can focus on downstream impact or upstream root-cause candidates.

The point is not merely visualization. The graph creates a shared operational model. It makes dependency direction explicit and prevents the assistant from treating a list of service names as if it were an impact analysis.

## Workflow B: import dependency data safely

Dependency data changes can alter investigations, so import is intentionally a preview-first workflow.

```text
CSV file
-> parse and validate each row
-> show systems, relationships, and row-level issues
-> user explicitly applies the valid result
-> graph is updated
```

This design avoids a common operational mistake: allowing an uploaded spreadsheet to silently rewrite the system of record. The user sees what will happen before the graph changes.

## Workflow C: ask an investigation question

Consider the question: “If Payment API is failing, what could be affected, and do we have any relevant previous evidence?”

The system handles it as a structured investigation:

```text
question
-> resolve “Payment API” to a real system ID
-> retrieve relevant dependency facts
-> retrieve relevant uploaded evidence or reviewed memory
-> build an evidence brief
-> write a readable answer
-> verify the answer against the evidence brief
-> return answer, citations, graph actions, and limitations
```

The answer can drive UI behavior: highlight the returned systems, fit the relevant graph region, and display evidence references. This is better than an answer that exists only as text.

## Workflow D: upload operational evidence and turn it into reusable knowledge

Uploaded documents are handled as evidence first, not as automatic truth.

```text
upload document
-> preview and classify it
-> review possible system associations
-> confirm the intended associations
-> process it into searchable evidence
-> retrieve it with citations when relevant
-> optionally draft a reusable memory
-> human reviews the memory before it becomes trusted long-term context
```

The review step matters. An uploaded report can be incomplete, outdated, or wrong. A model-generated summary can also omit important caveats. The product therefore keeps the original source and asks for human confirmation before promoting a lesson into durable memory.

---

# 4. The agentic workflow: LangGraph, tools, ReAct, reasoning, and verification

## Interview lens: explain the design before the implementation

When an interviewer asks about an agent, lead with the problem it solves rather than a framework name:

> An agentic workflow is a controlled way for an AI system to turn a question into an evidence-gathering process. Instead of guessing from one prompt, it can choose a small number of safe, typed tools, observe their results, and answer only after it has enough evidence.

That definition communicates four important ideas:

1. **Autonomy is bounded.** The model chooses the next approved action; it does not receive unrestricted database, infrastructure, or command access.
2. **Tools create grounding.** A good answer is assembled from authoritative observations, not merely generated from model memory.
3. **State makes investigations coherent.** The workflow remembers what has already been resolved, retrieved, and verified so it does not start over at every step.
4. **Stopping is a decision too.** The agent must know when it has enough evidence, when to ask a clarifying question, and when to say that the evidence is insufficient.

This is a useful distinction in interviews: an *LLM application* may generate text; an *agentic system* manages a bounded cycle of deciding, acting, observing, and validating.

## What “agentic workflow” means here

An agentic workflow does not mean giving a model unrestricted access to systems. It means the model can decide which approved step to take next in order to answer a question.

A basic chat completion receives a prompt and returns text. That works for general explanation, but it is weak for operational questions because the answer may require several observations: identify the system, traverse the graph, search evidence, check memory, and explain gaps.

An agent instead follows a controlled loop:

```text
understand question
-> decide what evidence is needed
-> call an approved tool
-> observe the structured result
-> decide whether another tool is necessary
-> produce an answer only when evidence is sufficient
```

The model chooses from a small menu. Backend code defines what every tool can do, validates its input, and executes the real query. The model never writes arbitrary Cypher, SQL, PromQL, search queries, or commands.

## Why LangGraph

LangGraph is a framework for modeling multi-step AI work as a stateful graph. Each node has a clear responsibility, and edges decide what happens next.

This is useful here because an investigation is not a fixed linear script. A simple question may need only one graph lookup. An ambiguous question may need system resolution first. A question about an uploaded report may need evidence search. A verifier may discover that the answer lacks support and request one additional evidence step.

LangGraph provides three useful qualities:

1. **State**: the workflow carries the question, resolved system IDs, tool outputs, citations, session context, answer draft, and verification result in one visible investigation state.
2. **Controlled branching**: the workflow can route to a tool, reasoning, clarification, or safe fallback based on structured conditions.
3. **Bounded loops**: an agent can use tools iteratively without running forever or repeatedly calling expensive services.

The conceptual workflow is:

```text
prepare request
-> agent chooses a tool or proposes an evidence-grounded draft
-> tool execution
-> agent decides whether more evidence is needed
-> reasoning model writes the operator answer
-> verifier approves, revises, or asks for one more bounded evidence pass
-> final answer with evidence and limitations
```

### The Kimi routing agent: how the loop is coordinated

It is useful to describe Kimi as the
**routing and evidence-planning agent**, not as an unrestricted fourth agent
with its own database access. The graph, RAG, and memory capabilities are
approved tool families inside one LangGraph workflow; Kimi decides which of
those tools should be requested next.

Kimi receives the user question together with the current workflow state: the
available tool schemas, evidence already collected, tool trace, session
context, unresolved gaps, and any additional-evidence request from the
verifier. It must return one structured action rather than arbitrary control
flow:

```text
tool call
  -> name one approved tool and provide typed arguments

answer draft
  -> declare that the evidence packet is ready for the reasoning model

clarification or unsupported result
  -> stop safely when the request cannot be answered with permitted evidence
```

The complete routed flow is:

```text
user question
-> LangGraph prepares state and applies any deterministic evidence-first rule
-> Kimi routing agent reads the question, available tools, and current evidence
-> Kimi requests the smallest useful next tool
-> backend guard validates the tool name and structured arguments
-> backend service executes the database or retrieval operation
-> structured observation and tool trace are added to state
-> LangGraph routes back to Kimi
-> Kimi sees what has already been tried and chooses:
   - another approved tool for a remaining evidence gap;
   - an evidence-grounded answer draft;
   - clarification or a safe unsupported result
-> backend-required checks prevent premature completion when a system still
   needs resolution, current graph evidence is missing, or required evidence
   and memory retrieval have not happened
-> reasoning model turns the completed evidence brief into operator-facing text
-> verifier compares the claims with authoritative tool results
-> if approved or safely revised: normalize evidence and finalize
-> if specific evidence is missing: route the request back to Kimi for one
   bounded repair loop, then reason and verify again
-> if the tool or review budget is exhausted: return a safe fallback
```

Kimi improves the agent loop in several ways:

1. **Adaptive routing:** a graph-only question does not have to follow the same
   fixed sequence as a runbook, memory, or combined incident question.
2. **Feedback-aware planning:** every tool result returns to the router, so the
   next choice is based on actual observations rather than the original prompt
   alone.
3. **Less unnecessary fan-out:** the router can choose the smallest tool that
   closes the next evidence gap instead of querying every source.
4. **Separation of responsibilities:** Kimi concentrates on tool selection and
   evidence coverage; the reasoning model concentrates on clear writing; the
   verifier concentrates on grounding.
5. **Targeted repair:** when verification finds one unsupported claim, Kimi
   receives that precise evidence request instead of restarting the entire
   investigation.
6. **Bounded safety and auditability:** Kimi may propose actions, but backend
   code validates and executes them. Step limits, review limits, tool traces,
   and safe terminal states keep the loop controlled.

For interview accuracy, do not describe this as four independent autonomous
agents. The implemented graph-chat path has three text-model roles: the Kimi
routing/evidence-planning role, the answer-writing reasoning role, and the
verifier role. Embeddings and graph, RAG, or memory tools are supporting
capabilities, not additional decision-making agents.

## ReAct: reason, act, observe, repeat

ReAct is short for “Reason and Act.” In practical terms, the model alternates between deciding what it needs and observing the result of an approved action.

For example:

```text
User: “Checkout is failing. What is affected, what should I check, and have we seen this pattern before?”

Agent reasoning: “I need the exact checkout system first.”
Action: graph tool resolves the system reference.
Observation: system ID is CHECKOUT-SVC.

Agent reasoning: “Now I need its downstream impact.”
Action: graph tool retrieves the downstream graph.
Observation: payment gateway and order service are downstream.

Agent reasoning: “The graph tells me what may be affected, but not the operating procedure or cause.”
Action: evidence-RAG database tool searches runbooks, uploaded reports, and incident evidence for CHECKOUT-SVC and the failure symptom.
Observation: a cited runbook section recommends checking Payment API timeout rate and the checkout connection-pool setting.

Agent reasoning: “The user also asked whether this happened before. I need reviewed historical context.”
Action: long-term-memory database tool retrieves approved failure patterns related to CHECKOUT-SVC and Payment API timeouts.
Observation: a previous incident describes a similar timeout pattern after a deployment, but it is historical evidence only.

Agent reasoning: “I now have graph facts, cited procedure evidence, and a relevant historical lesson.”
Action: build an evidence brief for the reasoning model.
Observation: the brief keeps current graph impact, document evidence, and historical memory in separate fields.

Reasoning model: “Write a clear answer that labels the downstream impact as graph-derived, cites the runbook, and presents the old incident as a pattern to investigate rather than a confirmed current cause.”
Action: generate the answer draft.

Verifier: “Check that every impact claim comes from the graph, every procedural claim has a citation, and the historical memory is not stated as the current root cause.”
Action: approve, revise, request one more bounded lookup, or return an evidence gap.
```

The purpose of this loop is not to expose private chain-of-thought. The purpose is to make the *actions* inspectable: which graph or database tool was selected, what type of evidence it returned, and why the final answer can distinguish current impact, documented procedure, and historical context.

### The decision policy behind a useful agent loop

ReAct is not valuable merely because it repeats. It is valuable because every cycle reduces a specific uncertainty.

| If the question is missing... | The agent should seek... | Example tool family | What it should not infer |
| --- | --- | --- | --- |
| Entity identity | The canonical system, document, or incident | Resolution / graph tool | That a loosely matching name is definitely the intended system |
| Structural impact | Upstream or downstream relationships | Graph traversal tool | That a related document proves a live dependency path |
| Procedure or explanation | Source-backed operational knowledge | Evidence-RAG tool | That the runbook proves the current root cause |
| Historical context | Reviewed prior lessons | Long-term-memory tool | That a prior incident is happening again now |
| Live state | A bounded time-windowed signal | Telemetry tool, when available | That static documentation describes the current condition |

An interview-quality way to describe this is: **the agent plans for missing evidence, not for more text.** It chooses the tool whose output can close the most important gap in the answer.

### Bounded autonomy, evidence sufficiency, and graceful stopping

An agent needs explicit stopping rules. Without them, it can repeatedly retrieve similar material, grow latency and cost, and still become no more certain. A robust workflow sets a maximum number of tool rounds, a time or cost budget, and a clear evidence-sufficiency check.

For example, the workflow can stop when it has a resolved entity, a graph result for impact, and cited evidence for any procedural claim. It can make one extra retrieval pass when the verifier identifies a specific gap. If the gap remains, it should return the useful partial result plus an explicit limitation: *“The dependency path is confirmed, but the available evidence does not establish the cause.”*

This is safer than treating every question as something the model must answer completely. In operational systems, a transparent no-answer or partial answer is often the correct outcome.

## Why tool use is better than generated queries

Natural language is flexible; database queries are powerful. Allowing a model to translate one directly into the other creates a risky and hard-to-audit execution path.

The platform instead defines tools such as:

- resolve a system reference;
- retrieve downstream impact;
- retrieve upstream root-cause candidates;
- search uploaded evidence;
- recall reviewed long-term memory.

Each tool accepts structured parameters. The backend checks the parameters, constructs the database query, applies limits, and returns a bounded result. This supports safety, predictable costs, stable tests, and future authorization rules.

## Why the agent has graph tools, evidence-RAG tools, and memory tools

The assistant needs several kinds of tools because no one database can answer every part of an operational question correctly. Giving it only graph tools would make it good at topology but unable to explain a runbook or prior incident. Giving it only document retrieval would make it good at finding text but unable to calculate current blast radius. Giving it only memory would make it prone to treating old lessons as current facts.

The tools complement one another.

| Tool family | What the agent asks for | Why it improves the answer | Authority boundary |
| --- | --- | --- | --- |
| Graph tools | System resolution, downstream impact, upstream candidates, relationships | Grounds the answer in the current dependency topology and turns a vague service name into stable IDs | Graph results are authoritative for current dependency structure |
| Evidence-RAG tools | Relevant runbook sections, uploaded reports, incident evidence, deployment notes, and later operational summaries | Adds the explanation that topology alone cannot provide: procedures, symptoms, known changes, and cited source material | Evidence supports document and historical claims; it does not prove live health by itself |
| Long-term-memory tools | Reviewed failure patterns, prior resolutions, and reusable investigation summaries | Lets the agent recognize useful historical context without forcing the user to rediscover past lessons | Memory is advisory historical knowledge, never proof of current state |
| Session-context tools | Recent question context, selected systems, user preferences, and prior tool results | Makes follow-up questions coherent without repeatedly asking the user to restate the investigation | Session context is convenience state, not operational evidence |
| Future observability tools | Bounded log, metric, alert, incident, and deployment evidence | Adds direct evidence about what is happening now when Prometheus, Loki, and related systems are connected | Current telemetry is authoritative for the observed time window, with source status and limits shown |

Think of the agent as an investigator assembling an evidence packet. The graph gives it a map. RAG gives it the documents. Long-term memory gives it past lessons. Current telemetry, when added, gives it present symptoms. The reasoning model then turns that packet into an explanation, while the verifier makes sure the final answer did not confuse one type of evidence with another.

### How the Kimi routing agent chooses the right tool

Kimi should request the smallest number of tools needed to answer the question safely. It does not search every database for every prompt, and the list below is a routing policy rather than a fixed pipeline. After every structured observation, LangGraph returns the updated state to Kimi so it can reassess the remaining evidence gap.

```text
Question about current impact?
-> Kimi checks whether the system is resolved
-> request system resolution if needed
-> request graph traversal

Question about what a runbook or uploaded report says?
-> Kimi requests evidence-RAG search
-> return a citation

Question about a similar earlier incident or previous fix?
-> Kimi requests reviewed long-term-memory recall
-> label it as historical context

Question that combines these ideas?
-> Kimi chooses the next tool from the most important remaining gap
-> observe the result and route back to Kimi
-> repeat only while another evidence type is necessary
-> keep their roles separate in the final answer
```

For example, consider: “Payment API has timeouts. What may be affected, and have we seen this before?”

```text
1. Kimi inspects the question and state.
   Decision: Payment API must be resolved before impact can be checked.

2. System-resolution tool executes through the backend.
   Observation: returns the stable system ID for Payment API.

3. LangGraph routes the updated state back to Kimi.
   Decision: request downstream graph traversal for the resolved system.

4. Graph tool executes through the backend.
   Observation: identifies the services that may be affected according to the
   current dependency topology.

5. LangGraph routes back to Kimi.
   Decision: the user also asked about previous occurrences, so request a
   focused evidence-RAG search next rather than stopping.

6. Evidence-RAG tool searches incident reports or runbooks for Payment API
   timeouts.
   Observation: returns cited procedures, deployment notes, or incident facts.

7. LangGraph routes back to Kimi.
   Decision: current topology and cited evidence are present, but the requested
   historical comparison still needs reviewed memory.

8. Long-term-memory tool retrieves approved failure patterns involving the same
   system or symptom.
   Observation: returns a reviewed historical lesson, such as a prior resolution.

9. LangGraph routes the combined observations back to Kimi.
   Decision: the important evidence requirements are covered, so produce a
   structured evidence-grounded draft and route to the reasoning model.

10. Reasoning model writes one operator-facing answer that says:
   - which systems the current graph identifies as potentially affected;
   - what the cited evidence recommends checking;
   - which past pattern is relevant but still unproven for this incident;
   - what evidence is missing.

11. Verifier checks that historical memory was not presented as the current root
    cause and that graph claims match the traversal result.
    - If grounded, approve or safely revise and finalize.
    - If one fact is missing, send a precise evidence request back to Kimi for a
      bounded repair loop.
    - If the limits are reached, return a transparent partial answer or fallback.
```

This combination improves answer quality in four ways:

1. **Coverage**: the answer can include structure, procedure, and history instead of only one view.
2. **Grounding**: every claim can point to the evidence type that supports it.
3. **Precision**: graph scope narrows document and memory search, reducing irrelevant retrieval.
4. **Honesty**: the assistant can say “the graph shows possible impact” and “the memory suggests a previous pattern” without pretending either proves the live cause.

### Why graph scoping should happen early

In a large platform, a broad search for “timeout” can return thousands of unrelated documents. Resolving a system and using the graph early narrows the search to the affected service, its neighborhood, relevant owner domain, and relevant evidence sources. This improves retrieval quality and avoids expensive blind fan-out across logs, documents, and memory.

The future workflow extends the same idea to observability:

```text
resolve system and graph scope
-> collect only the relevant log, metric, incident, and document evidence
-> normalize partial results
-> reason and verify
```

This is why graph tools are not just a feature next to RAG. They are the structural context that makes RAG and future telemetry retrieval more precise and useful.

## Why use separate routing-agent, reasoning, and verifier roles

The workflow separates three cognitive jobs so that one model is not asked to plan, investigate, write, and judge its own answer all at once. The work begins as an **agent-and-tool loop**. Kimi, configured through `AI_AGENT`, repeatedly examines the current evidence, routes to the next approved tool when needed, and updates the evidence brief. The reasoning model is called once the routing agent judges that it has a ready answer; it is called again only if a verifier-requested evidence pass changes the brief.

The complete interaction is therefore a short feedback loop, not three unrelated steps:

```text
user question
-> agent identifies the most important missing evidence
-> approved tool call and structured observation
-> agent decides: gather another fact, ask for clarification, or draft an answer
-> repeat the agent-and-tool loop only while a meaningful evidence gap remains
-> ready evidence brief: graph facts, retrieved documents, memory, and gaps
-> reasoning model writes a useful, evidence-labelled draft
-> verifier compares draft claims with the evidence brief
-> approve final answer
   OR send one specific missing-evidence request back to the agent
   -> agent gathers the requested evidence, reasoning creates a revised draft, verifier checks again
   OR return a transparent partial / insufficient-evidence answer
```

The handoffs are intentional. The agent passes **evidence, not an answer** to the reasoning model. The reasoning model passes a **draft plus claim-to-evidence links** to the verifier. The verifier does not freely redo the investigation; it either accepts the draft or identifies a narrow, actionable gap for one bounded additional pass.

### The Kimi agent model: router and evidence planner

The Kimi agent decides which approved tool to use next. Its job is routing and coverage: make sure the workflow has the facts needed to answer. It begins with the question and the current workflow state, then asks: *What important evidence is still missing, and which permitted tool can close that gap most directly?*

For example, it may resolve a system first, traverse its dependencies next, and only then search the evidence corpus using that graph scope. It produces a structured evidence brief containing tool results, citations, source status, and unresolved questions. It should not be responsible for beautiful prose or unconstrained execution.

### How the agent decides that the evidence loop can end

The loop should end when the question’s important evidence requirements have been met, not simply because a tool has returned something. For a dependency investigation, that may mean the system reference is resolved, the relevant graph relationship has been checked, and any procedural or historical claim has a source-backed result. The agent can then form a ready evidence brief and hand it to the reasoning model.

The loop should also end safely when more retrieval is unlikely to help. Examples are an unresolved or ambiguous system name, no permitted evidence matching the question, a repeated result, or the configured tool-step/time budget being reached. In those cases, the correct outcome is a clarification request or a partial answer that states the evidence gap. This prevents the agent from retrieving indefinitely just to produce a more confident-sounding answer.

### The reasoning model: operator-facing communicator

The reasoning model receives the ready evidence brief rather than raw unrestricted tool access. Its job is to turn that packet into a clear answer: distinguish facts from hypotheses, state uncertainty, recommend sensible next checks, and attach the right citations or evidence labels. It does not decide which database query to run; it communicates from the evidence the agent gathered.

This separation is useful because it gives answer writing a deliberate boundary. The reasoning model cannot quietly gather unrelated information while writing, and it cannot turn a historical memory into current proof without that distinction being visible in the brief.

### The verifier model: grounding and quality control

The verifier compares the draft with the authoritative evidence and the workflow rules. It checks questions such as:

- Did the answer claim an affected system that the graph did not return?
- Did it state a previous incident as if it proves the current cause?
- Did it cite the uploaded document accurately?
- Is a key claim unsupported or missing a limitation?

If the draft is grounded, the verifier approves it for delivery. If not, it sends the agent a specific request such as “retrieve the parent runbook section for this procedure” or “confirm whether this claimed system is in the graph result.” The agent performs at most a bounded additional evidence pass, the reasoning model creates a revised draft from the updated brief, and the verifier checks that revised draft.

If the workflow cannot complete safely within its limits, it returns a concise fallback instead of inventing certainty. This creates a practical control loop: the agent gathers, the reasoning model explains, and the verifier ensures the explanation stays within what was actually found.

## Why this workflow fits a dependency platform

An operational assistant must balance flexibility with safety. A fully scripted workflow becomes brittle because questions vary. A fully autonomous agent becomes hard to trust because it can take too many actions or mix evidence sources carelessly.

LangGraph plus typed tools sits between those extremes. The model can adapt its next step, but the product still controls the data sources, query construction, limits, output contract, and audit trail.

---

# 5. RAG explained from first principles

## Interview lens: RAG is a knowledge lifecycle, not a vector database

The clearest interview explanation is:

> RAG is the system that turns changing source material into answers a user can inspect. It preserves the source, prepares it for search, retrieves the right evidence for a question, and constrains generation to what that evidence supports.

This framing is stronger than saying “I used embeddings.” Embeddings solve only one matching problem. A production-quality RAG design also answers: Which source is trustworthy? Is it current? How was it extracted? Which exact passage supports the answer? What happens when retrieval is weak? How do we measure whether a change made the system better?

The full lifecycle is therefore:

```text
source governance
-> ingestion and provenance
-> document-aware preparation
-> lexical, semantic, and metadata indexes
-> context-aware retrieval
-> evidence-grounded generation
-> verification, evaluation, and human feedback
```

## What RAG is

RAG means Retrieval-Augmented Generation.

Instead of asking a model to answer only from its general training, the system first retrieves relevant project knowledge, then gives that bounded evidence to the model to answer from.

```text
question
-> find relevant evidence
-> give evidence to the model
-> generate a cited answer
```

RAG is valuable for this platform because operational knowledge changes. Runbooks change, services are renamed, incident reports accumulate, and a current investigation needs references that the user can inspect.

## RAG is more than embeddings

An embedding is a numerical representation of meaning. It helps find text that is semantically similar to a question. But embeddings alone do not solve the product problem.

A reliable RAG system also needs:

- source ownership and visibility;
- ingestion and extraction;
- document version and lifecycle handling;
- chunking that keeps evidence citeable;
- exact keyword retrieval for IDs and error codes;
- vector retrieval for semantic similarity;
- metadata filters for system, time, environment, and source type;
- answer grounding and citations;
- evaluation to prove that a change helped;
- human review before raw evidence becomes trusted institutional memory.

The target architecture treats RAG as an evidence pipeline, not as “put documents into a vector database.”

## Two knowledge paths in the product

The platform uses two related but distinct retrieval paths.

### Evidence RAG

Evidence RAG retrieves original or extracted operational material: uploaded reports, runbooks, incident summaries, deployment notes, tickets, and later log or metric summaries. It should return citations because the source itself matters.

### Long-term memory retrieval

Long-term memory stores compact, reviewed lessons such as a failure pattern, resolution note, or investigation summary. It is faster to reuse than a whole report, but it remains historical context. It should point back to supporting evidence where possible.

The distinction prevents an accidental shortcut: a compact memory can guide the investigation, while original evidence remains available for verification.

---

# 6. RAG pipeline at a glance

This section introduces the complete RAG pipeline before the next chapter explains each stage in depth.

```text
Operational documents, incident reports, tickets, logs, metrics, deployments
-> Bronze: preserve raw source and immutable reference
-> Silver: extract, normalize, classify, and attach provenance
-> Gold: create searchable chunks, embeddings, summaries, and labels
-> hybrid retrieval: filters + keyword + vector + reranking
-> LangGraph evidence gathering and answer synthesis
-> claim verification, citations, review, and feedback
-> approved long-term memory for future investigations
```

## Ingestion strategy

Ingestion means turning external knowledge into trustworthy, searchable application evidence.

The system should not directly index every uploaded file. It should treat ingestion as a durable job with stages, status, counts, retryable failures, and source references. This makes the process observable and recoverable.

```text
validate source
-> record source identity
-> extract text and structure
-> normalize metadata and system references
-> enrich only where useful
-> chunk the content
-> generate embeddings
-> index for lexical and semantic search
-> mark source active, partially processed, or failed
```

For future large documents, processing should be asynchronous. A user should receive a job ID and see progress rather than waiting for OCR, embeddings, or summaries in a single HTTP request.

## Bronze, Silver, and Gold

Bronze/Silver/Gold is a way to manage data quality and lineage. It does not mean “three copies of the same document.” Each layer has a different purpose.

Think of the layers like processing an incident report:

- **Bronze is the original evidence.** It is the unopened original package.
- **Silver is the cleaned, structured version.** It is the package contents unpacked and clearly labelled.
- **Gold is the search-ready version used by the AI.** It is a set of index cards that helps the system find the right evidence quickly.

Suppose someone uploads `payment-outage.pdf`:

| Layer | Simple example |
| --- | --- |
| Bronze | The exact original PDF, plus its filename, checksum, uploader, upload time, visibility, lifecycle status, and storage location. |
| Silver | Extracted text such as “Payment API returned 504 errors,” with page 3, the heading `Root Cause`, incident time, and system ID `payment-api`. |
| Gold | A searchable chunk such as “The outage was caused by database connection-pool exhaustion,” with lexical and vector representations and a citation back to page 3 of the PDF. |

### Bronze: raw, original, reproducible

Bronze stores the original source or an immutable reference to it. Examples include an uploaded runbook, incident export, deployment note, log-query reference, or metrics-query reference.

Bronze should preserve:

- original filename and source ID;
- checksum or version identity;
- upload or collection time;
- storage URI or source query reference;
- source owner, visibility, and lifecycle status.

Why it matters: if extraction improves later, the system can reprocess the source. If an answer is challenged, the team can inspect what the source originally said. If a parser fails, the raw source has not been lost.

### Silver: extracted, normalized, traceable

Silver converts raw input into consistent, model-independent information. It may contain extracted text, headings, pages, tables, timestamps, system IDs, document type, environment, severity, and source references.

For a PDF, Silver can preserve page numbers and layout structure. For a DOCX, it can preserve heading paths and tables. For an incident report, it can identify summary, symptoms, impact, root cause, resolution, and affected systems. For logs and metrics, it should preserve compact findings and the query/time window rather than copying a raw firehose into the application database.

Why it matters: Silver creates stable provenance. Later enrichment can change, but the extracted evidence remains inspectable.

### Gold: retrieval-ready knowledge

Gold contains records optimized for finding and using information:

- source-aware chunks;
- vector embeddings;
- lexical search representations;
- short summaries and labels;
- normalized system associations;
- citations and source pointers;
- parent-child chunk relationships;
- authority, freshness, version, and lifecycle metadata.

Gold is where retrieval becomes fast and precise. However, Gold should never sever its link to Bronze and Silver. A retrieved chunk must still lead the user back to a source and location.

### Sample records for one incident report

These shortened records show the conceptual data shape. Production records may use different field names, and an embedding contains many more numbers than the abbreviated example.

Bronze preserves the original file and the metadata needed to identify, govern, locate, and reprocess it:

```json
{
  "sourceId": "source-123",
  "originalFilename": "payment-outage.pdf",
  "contentType": "application/pdf",
  "checksum": "sha256:a7f6c9...",
  "storageUri": "evidence://uploads/source-123.pdf",
  "uploadedAt": "2026-09-22T10:30:00Z",
  "uploadedBy": "user-42",
  "scopeId": "default-team",
  "category": "incident_report",
  "status": "active"
}
```

Silver preserves a stable, model-independent extraction with its location and normalized identifiers:

```json
{
  "sourceId": "source-123",
  "extractionId": "extraction-456",
  "text": "Payment API returned 504 errors during checkout.",
  "pageNumber": 3,
  "headingPath": ["Incident Review", "Root Cause"],
  "incidentTime": "2026-09-21T14:05:00Z",
  "systemIds": ["payment-api"],
  "documentType": "incident_report",
  "extractorVersion": "document-processor-v2"
}
```

Gold turns that traceable extraction into a retrieval unit optimized for search and citation:

```json
{
  "chunkId": "chunk-789",
  "sourceId": "source-123",
  "extractionId": "extraction-456",
  "chunkText": "The outage was caused by database connection-pool exhaustion.",
  "systemIds": ["payment-api"],
  "labels": ["504", "connection-pool", "root-cause"],
  "embeddingModel": "configured-embedding-model",
  "embedding": [0.021, -0.184, 0.337],
  "citation": {
    "filename": "payment-outage.pdf",
    "pageNumber": 3,
    "heading": "Root Cause"
  },
  "status": "active"
}
```

### How the layers fan out

The complete RAG plan uses one-to-many lineage. One Bronze source can produce several Silver extraction records, and each Silver page or section can produce several Gold retrieval chunks:

```text
1 Bronze source
    ├── Silver page or section 1
    │      ├── Gold chunk 1
    │      └── Gold chunk 2
    └── Silver page or section 2
           ├── Gold chunk 3
           └── Gold chunk 4
```

The same lineage can be shown with the document structure and the Gold
parent-child retrieval hierarchy made explicit:

```text
Bronze source
payment-outage.pdf
│
├── immutable original bytes
├── checksum
└── source identity
    │
    ▼
Silver extraction
│
├── document
│   ├── section
│   │   ├── paragraph
│   │   ├── list
│   │   └── table
│   └── section
│       ├── paragraph
│       └── figure
│
└── faithful source locations
    │
    ▼
Gold retrieval hierarchy
│
├── document summary chunk
│
├── section parent chunk
│   ├── focused child chunk
│   ├── focused child chunk
│   └── table-row child chunk
│
└── section parent chunk
    ├── procedure-step child chunk
    └── procedure-step child chunk
```

Parent-child chunking belongs to Gold. A Silver section may provide the source
material for a Gold parent chunk, but the two records have different jobs:
Silver preserves the faithful extracted structure, while the Gold parent and
child chunks add retrieval-specific text, indexes, embeddings, metadata, and
links for context expansion. Every Gold chunk still points back to the Silver
elements and ultimately to the Bronze source.

This is primarily **row fan-out**, not column fan-out:

```text
Bronze: one governed source record
Silver: potentially many extracted page, section, table, or signal records
Gold: potentially many retrieval chunks and enrichment records
```

The number of records does not have to increase at every layer. The pipeline may discard empty extractions, merge related Silver units, or create parent and child Gold chunks according to the source-specific chunking strategy. The important property is traceable lineage, not a guaranteed record count: every Silver record keeps its Bronze `sourceId`, and every Gold record keeps both its source identity and the Silver extraction or source location from which it was derived.

Gold also does not need more database columns than Silver. The layers keep different fields because they serve different purposes:

- **Silver emphasizes faithful extraction:** text, pages, headings, tables, timestamps, system IDs, and source locations.
- **Gold emphasizes retrieval:** chunks, lexical indexes, embeddings, labels, summaries, system associations, parent-child context, and citations.

Gold is therefore not automatically more accurate than Silver. Silver stays closer to the extracted evidence, while Gold is more focused and optimized for finding that evidence. A Gold chunk is trustworthy only when it can be traced back through Silver to the Bronze source.

## Extraction strategy: create faithful Silver evidence

Extraction answers a narrow question: **what information is actually present in the source, and where is it located?** Its output should be model-independent Silver evidence that can be inspected, reprocessed, and cited before optional AI interpretation is added.

### Extraction flow

The architecture uses the least expensive reliable extraction path for each source, then escalates only when the source requires richer understanding:

```text
inspect file type and source metadata
-> preserve the Bronze source and checksum
-> attempt native structure/text extraction
-> measure whether usable text and structure were recovered
-> apply OCR or layout analysis only where needed
-> identify ordered document elements and their locations
-> normalize them into typed Silver records
-> record extraction method, version, warnings, and provenance
```

This staged approach avoids sending every clean DOCX or searchable PDF through an expensive vision model. It also avoids the opposite failure: treating a scanned or visually complex document as if plain text extraction were sufficient.

### Recognizing different forms of information

The extractor should not treat a page as one undifferentiated string. It should recognize typed elements while retaining their relationship to the original page or document structure.

For every element, the pipeline performs three connected operations:

1. **Identify it:** determine whether the region is a paragraph, heading, list, table, figure, chart, code block, formula, header, or footer.
2. **Normalize it into Silver:** preserve its content, element type, hierarchy, reading order, page or bounding box, extraction method, and link to the Bronze source.
3. **Make it searchable in Gold:** produce suitable chunk text, exact-search terms, an embedding when semantic search is useful, filterable metadata, and a citation back to the Silver element.

The search representation is allowed to differ from the visual representation. For example, a table remains a structured table in Silver, but Gold may also contain header-aware row text so that a user can search for a value without losing which column it belonged to.

- **Paragraph text**
    - **Recognition:** Prefer native DOCX structure or the PDF text layer. Use OCR when characters exist only as pixels or the embedded text is unusable.
    - **Normalize in Silver:** Store the exact text, page number, bounding region when available, heading path, reading-order position, language, and extraction method.
    - **Make searchable in Gold:** Create a paragraph or section-aware chunk, add the heading and relevant system IDs to its search text, generate an embedding, index exact terms through full-text search, and retain a citation to the paragraph location.

- **Titles and headings**
    - **Recognition:** Use native heading styles first. For PDFs, combine layout position, font characteristics, numbering, bookmarks, and layout classification.
    - **Normalize in Silver:** Store the heading text, level, section path, parent section, page number, and references to the body elements governed by it.
    - **Make searchable in Gold:** Use the heading as parent context and filterable section metadata. Include it in descendant chunk text and embeddings so a query for `Root Cause`, `Rollback`, or `Payment Recovery` retrieves the content beneath that heading rather than an isolated title.

- **Lists and procedures**
    - **Recognition:** Detect native list structure or repeated bullets and numbering while preserving item order and nesting.
    - **Normalize in Silver:** Store each item with its sequence number, nesting level, governing heading, parent list, and source location.
    - **Make searchable in Gold:** Create a parent procedure chunk plus focused child chunks for individual steps or small step groups. Index command names and configuration keys lexically, embed the step text semantically, and retain step order so retrieval can expand to the complete procedure.

- **Tables**
    - **Recognition:** For DOCX, read the native rows, columns, headers, merged cells, and captions. For PDFs or images, detect the table region and reconstruct its grid instead of concatenating cells as prose.
    - **Normalize in Silver:** Store the table ID, caption, headers, rows, cell coordinates and spans, page number, bounding box, footnotes, and links from each cell to its row and column headers.
    - **Make searchable in Gold:** Produce several complementary views: a table-level summary, a header-aware text serialization, and row or row-group chunks such as `System: payment-api | Error code: 504 | Status: degraded`. Index exact cell values and identifiers lexically, embed meaningful row text, and keep the table, row, page, and caption citation on every result.

- **Images and figures**
    - **Recognition:** Detect picture or figure regions, retain the original crop or reference, associate nearby captions and surrounding sections, and classify the image type before optional interpretation.
    - **Normalize in Silver:** Store the figure ID, type such as diagram, chart, screenshot, or photograph, page number, bounding box, caption, surrounding heading, OCR text when present, and an immutable link to the original pixels.
    - **Make searchable in Gold:** Combine the human caption, nearby section context, extracted visible text, and an explicitly labelled generated description into a figure chunk. Index visible labels lexically, embed the description for semantic retrieval, and return the original image crop or page region as the citation.

- **Charts**
    - **Recognition:** Preserve the chart as a figure first. When an approved chart extractor can reliably recover labels, legends, axes, and values, store them as derived structured data with confidence and provenance.
    - **Normalize in Silver:** Store the chart image reference, title, axes, units, legend text, extracted series or values, page location, extraction method, confidence, and warnings.
    - **Make searchable in Gold:** Build searchable text from the title, axis labels, legends, time range, notable values, and a bounded chart summary. Keep structured numeric values separately for deterministic filtering or aggregation; do not replace the chart with a model summary or embed a large raw time series as prose.

- **Architecture diagrams**
    - **Recognition:** Preserve the image and nearby explanation. A vision model may propose a searchable description of visible systems and connections, but it must not silently create authoritative Neo4j dependencies.
    - **Normalize in Silver:** Store the figure reference, visible labels, generated description marked as derived, mentioned candidate systems, page and section citation, extraction/model version, and review status.
    - **Make searchable in Gold:** Index the visible system names and labels for exact retrieval, embed the derived description for conceptual queries, and filter by confirmed `systemId` associations. Return the diagram and source page with the result. Any detected connection remains document evidence until a controlled process validates it against Neo4j.

- **Headers and footers**
    - **Recognition:** Use native document roles or repeated-position and layout patterns to separate page furniture from the main content.
    - **Normalize in Silver:** Retain page position and provenance when the content contains useful document identity, classification, version, or date information.
    - **Make searchable in Gold:** Promote useful document-level values into source metadata and filters, but exclude repeated boilerplate from ordinary chunks or heavily down-weight it so every page does not produce the same noisy search hit.

- **Code and formulas**
    - **Recognition:** Detect dedicated blocks or layout regions instead of mixing them into ordinary prose. Use specialist recognition when the corpus requires it.
    - **Normalize in Silver:** Store exact code-block text or a structured formula, language or type when known, whitespace and line order where meaningful, page and section location, and extraction provenance.
    - **Make searchable in Gold:** Index exact commands, function names, configuration keys, error strings, and formula symbols lexically. Pair the original block with surrounding explanatory text for semantic embedding, while citing the exact source block rather than only a generated explanation.

- **Reading order and document structure**
    - Reading order is as important as character recognition. Correct words in the wrong order can corrupt a procedure or table.
    - **Normalize in Silver:** Preserve a hierarchy such as `document -> section -> paragraph/list/table/figure`, parent and child element IDs, reading-order positions, adjacency, and page coordinates where available.
    - **Make searchable in Gold:** Use the hierarchy to build parent and child chunks. Retrieve the focused child first, then fetch its parent section or adjacent window when more context is needed, while keeping the child's precise citation.
    - Produce explicit warnings for empty pages, uncertain ordering, failed OCR regions, and partially reconstructed tables rather than allowing them to disappear silently.

#### Common searchable record produced from the elements

Regardless of element type, Gold records follow one retrieval contract:

```text
source_id and chunk_id       -> stable lineage and citation
chunk_text                   -> text returned to the retriever and answer model
search_tsvector              -> exact/full-text search in Postgres
embedding                    -> semantic similarity through pgvector
system_ids                   -> graph-scoped filtering
source_type/document_type    -> runbook, incident, ticket, profile, and so on
environment/severity/status  -> deterministic metadata filters
version/effective dates      -> freshness and lifecycle filtering
section/page/table/figure    -> precise source window
parent_chunk_id              -> bounded context expansion
visibility_scope             -> access control before ranking
```

In the Postgres plan, these representations are stored in source/chunk records with full-text and `pgvector` indexes. If the platform later uses OpenSearch for larger evidence collections, the same logical contract becomes a rebuildable search projection with lexical fields, vector fields, metadata filters, and source pointers. The retrieval service remains the stable backend boundary, so LangGraph asks for operational evidence without depending on which search engine stores the Gold projection.

### Docling conversion layer

[Docling](https://github.com/docling-project/docling) provides the document-understanding layer because it can represent text, tables, pictures, document hierarchy, layout bounding boxes, reading order, and provenance in a unified `DoclingDocument`. Its PDF pipeline also offers OCR, layout detection, table-structure recognition, picture classification or description, and structured exports. It improves the pipeline in several concrete ways:

- replace separate ad hoc outputs with one typed representation across PDF, DOCX, images, and other supported formats;
- recover text from scanned PDFs and image-only regions through OCR;
- preserve page layout and reading order instead of relying only on raw PDF text order;
- reconstruct table structure so rows, columns, headers, captions, and cells remain searchable as a table;
- identify and crop pictures, charts, and diagrams while retaining their page coordinates and surrounding context;
- export lossless structured JSON for Silver storage and create hierarchy-aware chunks for Gold indexing;
- retain provenance so a retrieved paragraph, table cell, or figure description can lead back to the exact page region.

#### Intended database shape after Docling conversion

```text
rag_sources                         Bronze source identity
    └── rag_extractions             Docling conversion run
            └── rag_elements        Silver document elements
                    └── rag_chunk_elements   element-to-chunk lineage
                            └── rag_chunks    Gold retrieval records
```

The tables have different responsibilities:

- `rag_sources` stores the stable source ID, original filename, checksum, storage URI, owner, visibility, version, and lifecycle status.
- `rag_extractions` records one Docling conversion run, including the extractor and model versions, configuration, status, page and element counts, warnings, and timestamps. A source can have multiple extraction runs without losing its identity.
- `rag_elements` stores the typed Silver output: headings, paragraphs, list items, tables, figures, captions, code blocks, formulas, headers, and footers.
- `rag_chunks` stores the Gold representations used for retrieval: source-aware chunk text, full-text search vector, embedding, metadata filters, parent-child context, and citations.
- `rag_chunk_elements` is a bridge table linking every Gold chunk to the exact Silver elements used to create it. This supports many-to-many lineage because one chunk may combine several elements, while one element may appear in both a focused child chunk and a larger parent chunk.

Page position and document order are preserved explicitly in `rag_elements`, not only inside an opaque conversion payload. Useful fields include:

```text
source_id          -> original Bronze document
extraction_id      -> Docling conversion that produced the element
element_id         -> stable Silver element identity
element_type       -> paragraph, heading, table, figure, and so on
parent_element_id  -> containing section, list, table, or figure
page_number        -> original one-based source page
reading_order      -> element position in the human reading sequence
section_path       -> document > chapter > section hierarchy
bounding_box       -> element coordinates on the original page
text_content       -> extracted text when the element has text
structured_content -> table cells, list structure, figure metadata, and so on
provenance         -> extraction method, source region, model/version, warnings
```

For example, a `Root Cause` heading may have `reading_order = 11`, followed by its paragraph with `reading_order = 12` and a supporting table with `reading_order = 13`. Their shared `parent_element_id` and `section_path` preserve the hierarchy. When chunking creates a Gold record, `rag_chunk_elements` retains those element IDs in order, while the chunk citation retains the page number and bounding region.

This produces the intended retrieval behavior:

```text
retrieve a focused Gold child chunk
-> identify its contributing Silver elements
-> cite the exact page and region
-> fetch the parent section or adjacent reading-order window when needed
-> display or open the original Bronze document at that location
```

The conversion adapter should validate page ranges, parent references, bounding boxes, and reading-order continuity before committing an extraction. Uncertain reading order or partial page conversion should be stored as warnings so later processing does not silently treat an unreliable sequence as authoritative.

The restricted company platform does not provide the required Docling runtime and model artifacts directly, so the integration requires collaboration with the platform team. The architecture supports either of these approved deployment shapes:

1. an internally hosted, authenticated Docling Serve endpoint reachable only by the backend; or
2. a versioned offline model and dependency bundle installed in the backend/worker environment without public runtime downloads.

That work must cover model-artifact hosting, private-registry packages, CPU/GPU and memory requirements, conversion timeouts, file-size limits, authentication, malware/untrusted-file handling, audit logging, and persistent model storage. Browser code should never call Docling directly; a backend-owned conversion client should submit the file, validate the structured response, and translate it into the application's Silver contract.

Docling should remain replaceable and evidence-tested. It can improve extraction, but it is not guaranteed to interpret every complex table, diagram, or reading order correctly. The conversion boundary therefore retains a lightweight native-parser fallback, enables Docling through configuration, compares conversion paths on a representative evaluation set, and selects defaults based on answer-span coverage, table fidelity, reading order, citation quality, latency, and failure rates.

## Enrichment strategy: create retrieval-ready Gold knowledge

Enrichment begins only after extraction has produced traceable Silver evidence. It answers a different question: **what additional representations will help the system find and use this evidence safely?** Enrichment must not overwrite the extracted source or turn a model inference into an uncited fact.

### Silver to Gold example

Silver contains the faithful extracted element:

```json
{
  "elementId": "element-101",
  "text": "Payment API returned 504 errors because the database connection pool was exhausted.",
  "pageNumber": 3,
  "heading": "Root Cause"
}
```

The enrichment pipeline performs derived operations:

```text
Resolve "Payment API" -> systemId: payment-api
Classify paragraph     -> root_cause
Add labels             -> 504, connection-pool
Create chunk           -> heading + paragraph
Create lexical index   -> exact-term search
Generate embedding     -> semantic search
Attach citation        -> page 3, Root Cause
```

Gold stores the resulting retrieval record:

```json
{
  "chunkId": "chunk-789",
  "elementIds": ["element-101"],
  "chunkType": "root_cause",
  "chunkText": "Root Cause: Payment API returned 504 errors because the database connection pool was exhausted.",
  "systemIds": ["payment-api"],
  "labels": ["504", "connection-pool"],
  "pageNumber": 3,
  "searchTsvector": "generated from chunkText and exact metadata",
  "embedding": [0.021, -0.184, 0.337]
}
```

Enrichment does not overwrite or delete the Silver element:

```text
Silver remains unchanged and inspectable.
Gold is derived from Silver and stored separately.
```

It is understandable to describe this as “changing Silver into Gold,” but the more precise description is:

> Enrichment reads Silver evidence and creates Gold retrieval records from it while preserving the original Silver records and lineage.

### What enrichment adds

The enrichment pipeline can derive:

- normalized and confirmed `systemId` associations;
- document type, environment, incident time, severity, version, authority, freshness, and lifecycle labels;
- source-specific parent and child chunks;
- short document, chapter, table, or incident-section summaries;
- lexical search representations for exact IDs, error codes, exception names, commands, and configuration keys;
- embeddings for semantic similarity and paraphrase matching;
- image or figure descriptions linked to the original crop and page;
- incident facets such as symptoms, impact, root cause, resolution, and affected systems;
- citations and parent-child pointers that let retrieval expand from a focused child chunk to wider context.

Different sources need different enrichment. A runbook should preserve ordered procedures and heading parents. An incident report should expose summary, symptoms, impact, cause, and resolution as separately searchable facets. An FAQ should keep its question paired with its answer. A table should support retrieval through its caption, headers, relevant rows, and surrounding section without losing the original grid. A diagram description should help discovery but remain labelled as model-derived evidence rather than graph truth.

### Governed enrichment flow

```text
validated Silver elements
-> resolve candidate systems against stable graph IDs
-> propose classifications, labels, summaries, and figure descriptions
-> build source-aware parent and child chunks
-> generate lexical and embedding representations
-> validate dimensions, provenance, access scope, and lifecycle
-> write Gold records and citations
-> run retrieval and grounding evaluation
-> activate, warn, quarantine, or retry
```

Deterministic transformations should be preferred when possible. Heading paths, page numbers, table coordinates, checksums, and exact identifiers should come from backend code. Models are useful for bounded tasks such as classification, summarization, candidate system detection, or figure description, but their outputs should retain the model/version, source IDs, supporting Silver element IDs, and review status. A generated summary must never become more authoritative than the evidence from which it was derived.

### Asynchronous and bounded processing

Enrichment should run as durable background work because a large document may produce hundreds of chunks, tables, and figures. The API should return a job ID while a worker advances through explicit stages such as classification, chunking, captioning, embedding, indexing, and evaluation.

Independent tasks may run concurrently, but concurrency must be bounded globally and per model/provider. A queue or semaphore keeps only a controlled number of OCR, captioning, summarization, and embedding calls active at once. This prevents rate-limit spikes, memory exhaustion, runaway cost, and a single large report starving other jobs.

Each stage should be idempotent and record input identity, configuration/model version, attempted count, succeeded count, skipped count, failure details, and retry state. A failed figure description should not force successful text extraction to run again. Because Bronze and Silver remain intact, the system can re-run only the affected enrichment when a chunking strategy, embedding model, classifier, or captioning model changes.

### Quality and trust boundary

Gold is optimized for retrieval, not automatically more truthful than Silver. Before a new enrichment strategy becomes the default, evaluate it on representative documents and questions. Useful checks include extraction coverage, table-cell fidelity, figure-caption usefulness, answer-span coverage, retrieval precision/noise, expected-source rank, citation specificity, unsupported-claim rate, latency, and partial-failure behavior.

The final trust rule is simple: every Gold record must identify the Bronze source and the Silver element or location that supports it. If an enrichment cannot provide that lineage, it should not be used as evidence in a generated answer.

## Chunking strategy

### Why chunk documents

Models and vector indexes work better with bounded units of text. A whole 100-page report is too broad for precise retrieval. A single sentence may be too small to explain context. Chunking chooses the useful unit between those extremes.

### The central trade-off: coverage versus precision

Small chunks tend to improve precision: a returned passage contains less unrelated text, so citations are focused.

Large chunks tend to improve coverage: a procedure, explanation, or answer span is less likely to be split across a boundary.

Overlap helps preserve meaning near boundaries. If one chunk ends halfway through a sentence or procedure, the next chunk repeats a small amount of text. The cost is duplicate index content and potentially repetitive retrieval results.

The correct chunk size is therefore an evaluation decision, not a universal rule.

### Source-specific chunking

Different source types need different structures.

| Source type | Good chunking approach | Why |
| --- | --- | --- |
| Runbook or manual | Heading-aware parent sections plus focused child chunks | Retrieve the exact step, then expand to the procedure context |
| FAQ | Keep question and answer together; embed the question separately | User wording often resembles the question more than the answer |
| Incident report | Separate summary, symptoms, impact, root cause, resolution, and affected systems | Each part answers a different investigation question |
| Long architecture document | Document and chapter summaries with detailed child chunks | Supports broad orientation and precise citations |
| Logs and metrics | Store compact time-bounded findings, not raw streams | Keeps retrieval useful and avoids treating telemetry as prose |

### Adaptive retrieval: use the right amount of context for the question

“Dynamic chunking” is often used loosely. The useful idea is not to randomly re-split a document for every question. It is to store a sensible hierarchy during ingestion, then retrieve different levels of that hierarchy according to the question.

- A broad question such as “What does this service do?” benefits from a document or chapter summary and a larger parent section.
- A precise question such as “Which timeout setting is recommended?” benefits from a small, focused child chunk and a narrow citation.
- A procedure that crosses a boundary benefits from adjacent chunks or a parent-section expansion.

This gives the system both global meaning and local precision without putting an entire document into every prompt. Chunk size and overlap remain tunable evaluation parameters: increase context when answer coverage is poor; reduce it when retrieval becomes noisy.

### Parent-child chunking and context expansion

The most useful future strategy is **hierarchical retrieval**: store a document at more than one useful level of detail, then retrieve the smallest useful piece first and expand only when the answer needs broader context.

This parent-child hierarchy is created within Gold, not by treating Silver as
the parent layer. Silver sections and elements are the traceable inputs from
which both Gold parent chunks and Gold child chunks are built.

```text
document
-> chapter or section parent
-> focused child chunk
-> precise citation
```

Think of the parent as the full section of a runbook, such as “Recovering from Payment API timeouts.” Its children are smaller passages within that section: the symptom, the first diagnostic step, the configuration check, and the rollback procedure. Each child retains a link to its parent, its position in the document, and its source citation.

The retrieval flow is deliberately two-stage:

```text
user asks a specific question
-> retrieve the best-matching child chunk
-> inspect whether that child contains enough evidence
-> if yes: answer with its focused citation
-> if no: retrieve its parent section and/or immediate neighbouring children
-> answer with the precise claim and the necessary surrounding context
```

For example, a search for “Which setting should I check when Payment API times out?” may first find a small child chunk containing the exact connection-pool setting. That is excellent for precision. If the setting has an important warning two paragraphs earlier, or the next recovery step immediately after it, the system expands to the parent procedure or adjacent chunks before answering. The final answer can cite the specific step while still giving the user enough context to use it safely.

This solves the main chunking trade-off:

- **Small child chunks** improve retrieval precision. They contain less unrelated text, embed a clearer idea, and give the user a specific citation.
- **Larger parent sections** preserve meaning. They keep prerequisites, warnings, exceptions, and multi-step procedures together.
- **Selective expansion** controls prompt size and noise. The system brings in more text only when the first result is incomplete, ambiguous, or requires explanation.

It is better than indexing only very large chunks, where a good sentence can be diluted by unrelated content, or only very small chunks, where the model may see an instruction without the conditions that make it safe. In an interview, describe it as: *“Retrieve for precision, then expand for completeness.”*

The design still needs guardrails. Expansion should remain bounded: fetch the direct parent and a small adjacent window, not an entire document by default. The evaluation set should test whether the answer span is found, whether required context is preserved, whether citations remain easy to inspect, and whether expansion improves answer quality enough to justify the extra latency and token cost.

## Embedding strategy

Embeddings convert text into vectors so semantically related ideas can be found even when the words differ.

For example, a question about “connection exhaustion” may retrieve a report that says “database pool saturation.” Keyword search alone may miss that relationship. Vector search can connect them.

Embeddings should be generated by backend-owned services, not by a browser or a database trigger. The backend can then record:

- embedding provider and model;
- vector dimensions;
- embedding time and purpose;
- failure and retry information;
- source and chunk identity.

This makes later model changes manageable. If the embedding model changes, the system can re-embed the source corpus in a controlled job rather than leaving an unexplained mixture of vectors.

Embedding text should be meaningful and compact. For an incident record, it can include the summary, symptoms, affected systems, cause status, and resolution notes. For a raw log stream, it should use a backend-generated finding instead of embedding thousands of repetitive lines.

## Indexing strategy

An index is a purpose-built lookup structure that helps the system find relevant evidence without reading every document from beginning to end. In the same way that a book can have a table of contents, a keyword index, and page numbers, a RAG system keeps several representations of the same evidence because users ask different kinds of questions.

Operational questions usually mix two forms of intent:

- **Exact language:** “What does `ERR_CONNECTION_RESET` mean on `PAYMENT-API`?” The system must preserve the literal identifier. A semantically similar phrase is not necessarily correct.
- **Meaning-based language:** “Why are checkout requests failing after the database becomes saturated?” The source may describe the same issue as “connection-pool exhaustion” and share none of the user’s exact wording.

One index is rarely best at both jobs. The retrieval layer therefore keeps complementary indexes over the same Gold-level chunks, along with the metadata that says where each chunk came from and when it is valid. The indexes produce candidates; they do not replace source citations or decide the final answer on their own.

```text
one source chunk
-> lexical representation for exact words and identifiers
-> vector representation for semantic similarity
-> metadata fields for scope, freshness, access, and source type
-> filtered and combined candidates for the final retrieval step
```

### Lexical index

The lexical index is the “find these words or identifiers” view of the corpus. It should not be described as another copy of the chunk table sorted differently. An index is a separate lookup structure that points to matching rows or search documents. The fuller design has three related but distinct parts:

1. **Search representation:** normalized searchable content derived from the chunk text, headings, visible table or figure labels, and selected identifiers.
2. **Access index:** a structure such as a Postgres GIN index or an OpenSearch inverted index that locates matching candidates without scanning every chunk.
3. **Ranking method:** a function such as Postgres `ts_rank_cd` in the Postgres path or BM25 in the OpenSearch evidence projection that orders those candidates by relevance.

In the Postgres path, each Gold chunk has a generated `tsvector`. PostgreSQL tokenizes and normalizes the chosen text, and a **GIN (Generalized Inverted Index)** maps tokens back to the chunks that contain them. GIN is effective for containment-style questions such as “which chunks contain these terms?” It accelerates candidate lookup; it is not itself the relevance-scoring algorithm. A query is converted into a `tsquery`, matching rows are found through the GIN index, and the matching candidates can be ranked with `ts_rank_cd`.

The fuller OpenSearch evidence projection uses an inverted text index with **BM25 (Best Matching 25)** ranking. BM25 gives a chunk more credit when it contains distinctive query terms, gives less additional credit for excessive repetition, and compensates for chunk length. This usually gives stronger corpus-aware lexical ordering than a simple term-match score as the evidence collection grows.

```text
Gold chunk text and selected searchable fields
-> tokenize and normalize terms
-> inverted lookup structure finds matching candidates
-> BM25 or Postgres full-text ranking orders those candidates
-> citation still points to the original Silver element and Bronze source
```

The OpenSearch index is a rebuildable Gold projection, not the authority for the source or its lifecycle. Postgres retains source identity, lineage, access and lifecycle state. If OpenSearch is unavailable, Postgres full-text search remains a practical retrieval path over the same logical Gold chunks.

#### Exact operational terms

Ordinary language analysis can split, stem, lowercase, or discard characters in ways that are undesirable for identifiers such as `PAYMENT-API`, `ERR_CONNECTION_RESET`, `INC-1042`, Kubernetes resource names, commands, and configuration keys. The Gold design therefore keeps a separate normalized `exact_terms` field in addition to analyzed prose.

During enrichment, the pipeline extracts approved identifier types, preserves the displayed value for citation, and stores a canonical comparison form. In Postgres, `exact_terms` can be a text array protected by a GIN array index. In OpenSearch, it is mapped as a non-analyzed `keyword` field. Query processing extracts the same identifier forms from the question and retrieves or boosts exact matches deterministically.

```text
Question: "Did PAYMENT-API report ERR_CONNECTION_RESET in prod?"

exact terms -> payment-api, err_connection_reset
prose terms -> report, connection reset
filters     -> environment = prod
```

Exact matching should be a separate high-confidence signal rather than something left entirely to BM25 or embeddings. BM25 remains valuable for the surrounding language, while the exact-term channel protects operational precision.

Lexical retrieval is strongest when the user knows the exact thing they are looking for, such as:

- system IDs;
- incident IDs;
- exception names;
- error codes;
- configuration keys;
- Kubernetes object names;
- command names.

For example, a query containing `ERR_CONNECTION_RESET` should strongly favour chunks that contain that exact error. A vector search may find text about a similar network failure, but it cannot guarantee that the exact error code was present. Lexical search also makes results easier to explain: “this passage was retrieved because it contains the named system ID and error.”

Its limitation is vocabulary mismatch. A user may ask about “requests getting stuck,” while the source calls the same issue “queue backlog.” Because the literal words differ, lexical search can miss a relevant passage. That is the gap the vector index fills.

### Vector index

The vector index is the “find similar meaning” view of the corpus. During ingestion, an embedding model converts each chunk into a vector: a list of numbers representing aspects of the chunk’s meaning. At query time, the system embeds the user’s question in the same way and finds vectors that are close to it in this meaning space.

This helps when the source and the user describe the same idea with different words. For example, a question about “connection exhaustion” can retrieve evidence that says “database pool saturation”; “checkout is slow” can retrieve a report about elevated payment latency. It is particularly useful for symptoms, paraphrases, conceptual questions, and historically similar patterns.

The embedding and the vector index perform different jobs:

- the **embedding model** creates the numeric representation;
- **cosine similarity** measures how closely the directions of two vectors align;
- **HNSW (Hierarchical Navigable Small World)** is the approximate-nearest-neighbour index that finds likely nearby vectors efficiently.

HNSW builds a multi-layer graph of vector neighbours. A query begins in the sparse upper layers to move quickly toward the right area, then searches denser lower layers for close candidates. It avoids comparing the query with every stored vector, which makes semantic retrieval practical as the corpus grows. HNSW does not create embeddings and it is not an alternative to cosine similarity: HNSW is the search structure, while cosine is the distance or similarity rule used within that search.

The index has deliberate quality, memory, build-time, and latency trade-offs. More graph connections and broader search improve recall but require more memory and work. The project should choose HNSW construction and query settings through retrieval evaluation rather than copying arbitrary defaults. It should also record the embedding provider, model, dimensions, purpose, and version on every vector-bearing record. Vectors from incompatible models or dimensions must not be silently mixed.

The Postgres plan stores embeddings with `pgvector` and creates an HNSW index using cosine-distance operator semantics. The OpenSearch Gold projection can hold the corresponding vector field for unified hybrid evidence retrieval. These are rebuildable search representations: the source text, Silver extraction, model identity, and citation remain sufficient to regenerate them.

Vector similarity is not the same as truth or exact matching. It can return a passage that is topically plausible but operationally wrong for the relevant system, environment, version, or error code. For that reason, the system constrains the search with mandatory scope and access filters, keeps exact identifiers as a separate signal, and lets a reranker and verifier inspect the final evidence. A vector hit is a candidate to examine, not proof to state in an answer.

An interview-friendly summary is: *“Embeddings turn meaning into a searchable numeric representation. They solve the wording-mismatch problem, while lexical search protects exact operational language.”*

### Metadata filters

Metadata filters are the “search only the correct and permitted shelf” part of retrieval. They are structured constraints, not vague relevance hints. Mandatory access fields are applied before evidence can become a candidate; relevance filters are applied as early as the search backend permits.

The searchable Gold contract includes fields such as:

- tenant or scope and visibility policy;
- normalized `systemIds` and graph-derived search scope;
- source type, document type and authority;
- environment, region and cluster when applicable;
- incident ID, severity and operational status;
- source version, effective date, supersession state and lifecycle status;
- event time or evidence time range;
- owner, labels and source-specific tags.

Fields used frequently for equality, range or ordering should be promoted from opaque JSON into typed columns or explicitly mapped OpenSearch fields. In Postgres, B-tree or composite indexes support fields such as scope, lifecycle, environment, version and time; GIN indexes support multi-valued fields such as `system_ids`, `tags` and `exact_terms`. In OpenSearch, identifiers and categories use `keyword` mappings, time fields use `date` mappings, numeric fields use their native numeric types, and analyzed prose remains separate from filter fields.

Filtering and ranking must remain conceptually separate. A document from another tenant is rejected by authorization, not merely ranked lower. A superseded runbook is normally excluded or explicitly requested, while freshness and authority can also become ranking signals among otherwise valid candidates. If a vector backend cannot apply a selective filter efficiently during approximate search, the retriever should over-fetch safely, apply the filter, and continue until it has enough valid candidates rather than returning an under-filled or unauthorized result set.

Filtering first matters for both quality and security. A highly similar chunk from the wrong environment, an expired runbook, or an inaccessible workspace should not become an answer candidate. In an interview, the concise explanation is: *“Lexical search finds the exact term, vector search finds the same idea expressed differently, and metadata makes sure we search only the correct, current, and permitted evidence.”*

### How the indexes work together

The target Gold retrieval layout can be summarized as follows:

| Need | Stored representation | Access/index strategy | Retrieval role |
| --- | --- | --- | --- |
| Exact identifiers | Normalized `exact_terms` plus original display values | Postgres GIN array index or OpenSearch `keyword` field | Deterministic exact retrieval and strong boosts |
| Words and phrases | Weighted searchable text or mapped text fields | Postgres `tsvector` with GIN; OpenSearch inverted index | Lexical candidate generation |
| Corpus-aware lexical relevance | Term statistics and document-length information | OpenSearch BM25 | Order lexical candidates by distinctive query evidence |
| Similar meaning | Versioned embedding vector | `pgvector` HNSW with cosine distance or OpenSearch vector index | Semantic candidate generation |
| Scope and validity | Typed metadata fields | B-tree/composite/GIN indexes or OpenSearch keyword/date/numeric mappings | Authorization, lifecycle and relevance filtering |
| Traceability | Source, extraction, element, page, heading and bounding-box references | Relational keys and stored source pointers | Cite and inspect the underlying evidence |

GIN, HNSW and BM25 are therefore not competing choices. GIN accelerates token or array membership lookups in Postgres, HNSW accelerates approximate vector-neighbour search, and BM25 ranks lexical matches in the OpenSearch path. They solve different parts of the retrieval problem.

## Hybrid retrieval strategy

The target retrieval process is intentionally staged.

```text
question + session context
-> derive a bounded retrieval intent
-> resolve related systems where needed
-> apply scope and metadata filters
-> retrieve exact-term candidates
-> retrieve BM25 lexical candidates
-> retrieve HNSW vector candidates using cosine distance
-> combine rankings with reciprocal-rank fusion
-> apply explicit authority, version and freshness rules
-> cross-encoder rerank a bounded candidate set when useful
-> decide whether context is sufficient
-> fetch parent or adjacent context if needed
-> generate answer with citations
```

### Why hybrid search

Keyword retrieval and semantic retrieval fail differently.

- Keyword retrieval is excellent for `ERR_CONNECTION_RESET` or `PAYMENT-API`, but weak when the user uses different wording.
- Vector retrieval understands broader meaning, but can return a plausible yet irrelevant semantic match.

Hybrid retrieval combines them without pretending their raw scores are directly comparable. The retriever independently obtains exact-term, BM25 lexical and vector candidate lists after applying the required filters. **Reciprocal-rank fusion (RRF)** then combines their positions rather than their raw scores:

```text
RRF(document) = sum(1 / (k + rank_in_result_list))
```

Here, `k` is a smoothing constant, commonly around `60`, and each retrieval list in which the document appears contributes to its fused score. For example, a chunk ranked first by lexical search and third by vector search receives `1 / (60 + 1) + 1 / (60 + 3)`. This rewards evidence that ranks highly through more than one retrieval route without requiring a BM25 score and a cosine-similarity score to share the same numeric scale. A strong result from only one route can still rank well, while agreement between routes gives a result an additional boost.

Deterministic boosts can then favour exact identifier matches, authoritative sources, applicable versions and fresh evidence, provided every boost is visible in retrieval diagnostics. A **cross-encoder reranker** receives the complete question and each of only the best fused candidates together, scores their relevance more carefully than independent embeddings can, and returns a smaller final set. Because cross-encoding is more expensive, it reranks tens of candidates rather than searching the entire corpus. If no reranker is used, the RRF score determines the final retrieval order; when a reranker is used, RRF is the candidate-fusion score and the reranker determines the final ordering.

```text
authorized and metadata-filtered search space
-> exact-term candidates
-> BM25 lexical candidates
-> HNSW semantic candidates
-> reciprocal-rank fusion
-> explicit authority, version and freshness rules
-> cross-encoder reranking of a bounded candidate set
-> parent or adjacent context expansion
-> cited evidence for generation
```

The exact fusion constants, candidate counts, HNSW search breadth, boosts and reranker threshold are evaluation parameters rather than permanent truths. They should be selected using representative questions and measured with retrieval hit rate, identifier accuracy, citation usefulness, latency and answer-grounding results.

### Conversation-aware retrieval and sufficiency checking

Users often ask follow-up questions such as “What about the one before that?” A retrieval system should not send that fragment directly to search. It first uses the conversation state to form a **standalone retrieval query**, while retaining the original wording for the answer and audit trail.

```text
recent conversation + current question
-> resolve references and rewrite only the retrieval intent
-> search with the standalone query
-> retain original question, rewritten query, and chosen scope in the trace
```

After retrieval, the system asks a narrow question: *Do these results contain enough evidence to answer this request?* If not, it can expand deliberately: retrieve a parent section, adjacent chunks, another permitted source type, or ask the user for the missing scope. This is more reliable than silently generating from incomplete top-k results.

## Answer generation, citations, and verification

The retrieval system should not stop at “top five chunks.” It must decide what can safely be said from them.

The answer workflow should:

1. distinguish graph facts, current telemetry, document evidence, and historical memory;
2. attach citations to factual document claims;
3. label hypotheses and gaps clearly;
4. ask for more evidence or abstain when the retrieved context is insufficient;
5. verify important claims against the supporting chunk, graph result, or signal;
6. avoid turning an old incident into a claim about the current incident.

For higher-stakes operational modes, a future policy can fail closed: if a factual claim lacks support, remove it or return “insufficient evidence.” Lower-risk modes can preserve an unverified advisory response, but they should label it clearly.

## From evidence to long-term memory

Not every document should become permanent memory. The useful pattern is:

```text
source evidence
-> retrieved or reviewed finding
-> proposed summary, resolution note, or failure pattern
-> validation and grounding checks
-> human approval
-> durable long-term memory
```

Long-term memory should keep its source references, scope, lifecycle status, confidence, and expiration or review rules. The goal is to build institutional learning without allowing raw model summaries to rewrite operational truth.

---

# 7. The complete operational RAG pipeline

This section explains the full, production-ready RAG design as one connected system. It combines the current evidence ideas, the planned maturity work, and the architectural lessons adapted from the IPOS Final Sharing into a single workflow for dependency investigations.

```text
Documents, incident reports, runbooks, deployment notes, logs, metrics, and tickets
-> controlled ingestion and source ownership
-> Bronze raw source
-> Silver extracted and normalized evidence
-> Gold retrieval-ready knowledge
-> graph-scoped hybrid retrieval
-> LangGraph evidence gathering
-> grounded answer, citations, and verification
-> reviewed long-term memory
-> continuous evaluation and operational feedback
```

## Step 1: collect trustworthy sources

The pipeline begins with an evidence source, not with a model prompt. Sources can include runbooks, incident reports, deployment notes, ticket exports, architecture documents, uploaded evidence, bounded log findings, and metric summaries.

Every source needs an identity before it becomes searchable. The system records where it came from, who can access it, which systems it relates to, its time range, environment, version, lifecycle status, and whether it is active or superseded. This is important because the most semantically similar document is not necessarily the right one. An old runbook, a production incident from another environment, or an expired policy should not quietly become the basis of an answer.

The user-facing workflow remains reviewable:

```text
submit source
-> validate type and scope
-> preview extracted content
-> confirm relevant systems and category
-> queue ingestion
-> expose progress, errors, and citations
```

This creates traceability from the first interaction. The source is never reduced to an anonymous vector with no owner or origin.

## Step 2: preserve Bronze evidence

Bronze is the raw, immutable starting point. It preserves the original uploaded document or a stable reference to an external source such as a log query, metric query, or ticket export.

Bronze records preserve:

- original content or immutable source reference;
- source ID, checksum, filename, and collection time;
- source owner, scope, access rules, and retention state;
- source URI or query plus the original time window;
- parser and ingestion version when relevant.

Bronze exists so the system can reprocess evidence when extraction improves, audit an answer later, and prove what the original source said. A model summary can change. The raw source must remain available.

## Step 3: create Silver evidence

Silver is the clean, normalized, traceable representation of Bronze. It turns a document or operational result into structured evidence while retaining provenance.

For documents, Silver can preserve extracted text, headings, sections, page numbers, tables, figure references, timestamps, document type, system mentions, environment, version, severity, and author or owner metadata. For incident reports, it can identify the summary, symptoms, impact, root cause, resolution, affected systems, and incident time. For logs and metrics, Silver should contain compact bounded findings and the original query reference instead of copying raw high-volume telemetry into the knowledge store.

Silver is deliberately model-independent. It captures what the source contains before optional AI enrichment. This matters because an enrichment model may be changed, retried, or corrected without losing the original extraction and provenance.

## Step 4: create Gold retrieval knowledge

Gold is the retrieval-ready layer. It transforms Silver evidence into units that can be searched, ranked, cited, and used in answers.

Gold contains:

- focused chunks with precise source locations;
- embeddings for semantic similarity;
- lexical search representations for exact matching;
- summaries, labels, and normalized system associations;
- source version, freshness, authority, and lifecycle fields;
- parent-child context relationships;
- citations back to the original source and the Silver location.

Gold does not replace Bronze or Silver. A returned chunk must still lead back through its transformation history to the original document, report, log query, or metric window. That lineage makes the answer auditable.

## Step 5: extract and enrich without losing trust

The extraction strategy begins with the simplest reliable technique for the source. Text-first PDFs and DOCX documents can provide paragraphs, headings, tables, and pages. When the evidence corpus contains scanned reports, complex visual tables, screenshots, or architecture diagrams, the pipeline adds OCR, layout analysis, and figure/table understanding.

Figure enrichment follows a controlled pattern:

```text
figure or table
-> retain page and surrounding section context
-> generate a structured caption or explanation
-> attach the caption to the original figure reference
-> make it searchable without losing provenance
```

The goal is not to ask a model to invent a description. The goal is to make visual operational information retrievable while retaining the page, figure, and source that support it.

Extraction and enrichment run as durable background jobs. Large reports may contain hundreds of chunks or many figures. A queue and bounded concurrency keep processing predictable: work can happen in parallel, but the system caps simultaneous model and embedding calls to avoid rate limits, runaway cost, or opaque failures. Each task records its status, count, errors, and retry path.

## Step 6: use source-aware chunking

Chunking determines the unit that retrieval returns. The goal is to return enough context to answer a question, while keeping the citation focused enough for a human to inspect.

### Coverage and precision

Chunking has a real trade-off:

- Short chunks usually give precise, low-noise citations.
- Long chunks preserve broader context and reduce the chance that an answer is split across a boundary.
- Overlap repeats a small amount of neighboring text so a procedure or answer that crosses a boundary remains retrievable.

There is no universal ideal chunk size. The system measures the trade-off on real questions. It compares whether the expected answer is fully represented in a chunk, how much unrelated text surrounds it, whether the right source appears near the top, and whether users can follow the citation.

### Chunk by document meaning, not only by token count

The pipeline uses different chunking strategies for different sources.

| Source | Chunking strategy | Retrieval benefit |
| --- | --- | --- |
| Runbook or manual | Heading-aware parent sections with focused child chunks | Finds the exact instruction and can expand to the complete procedure |
| FAQ | Keep each question and answer paired; embed the question too | Matches how users ask questions while preserving the answer |
| Incident report | Separate summary, symptoms, impact, root cause, resolution, and affected systems | Lets the agent retrieve the exact incident aspect needed |
| Architecture document | Document and chapter summaries plus detailed child chunks | Supports broad orientation and precise technical citations |
| Logs and metrics | Compact time-bounded findings with representative evidence | Avoids treating raw streams as prose while preserving current signal context |

### Parent-child context expansion

The strongest design uses hierarchical chunks:

```text
source document
-> chapter or section parent
-> focused child chunk
-> exact citation
```

The retriever first finds the small child chunk because it is precise. If the answer requires more context, it retrieves the parent section or neighboring chunks. This is better than making every chunk large, which would reduce citation quality and introduce unnecessary noise.

## Step 7: generate embeddings and indexes

An embedding turns a piece of text into a vector that represents meaning. This lets the system connect related language even when exact words differ. A query about “connection exhaustion” can retrieve evidence that uses the phrase “database pool saturation.”

Embedding generation stays in backend services so the application can validate vector dimensions, record the model and provider, batch work, retry failures, and re-embed the corpus deliberately when the model changes.

The pipeline stores more than embeddings:

| Retrieval representation | Best at finding |
| --- | --- |
| Exact-term index | Canonical system IDs, exception names, error codes, ticket IDs, configuration keys, commands, and Kubernetes object names without analyzer ambiguity |
| Full-text or lexical index | Words, phrases, headings and surrounding operational language, ranked through Postgres full-text search or OpenSearch BM25 |
| Vector index | Similar concepts, paraphrases, symptoms, and historical patterns found through HNSW approximate search using cosine distance |
| Metadata indexes and filters | Correct scope, system, environment, time range, source type, version, lifecycle, visibility, freshness and authority |
| Lineage keys and source pointers | The Silver elements, page or region, extraction run and Bronze source needed for an inspectable citation |

The system indexes the source and its chunks with their relationship to the graph. This means a question can search “timeout” within the systems related to Payment API rather than across every document in the organisation.

## Step 8: retrieve evidence with graph-scoped hybrid search

Retrieval is a controlled decision process, not a single vector lookup.

```text
question and session context
-> rewrite conversational references into a standalone retrieval intent
-> resolve systems and graph scope where relevant
-> apply access, lifecycle, version, environment, and time filters
-> retrieve exact operational identifiers
-> retrieve BM25 lexical candidates
-> retrieve HNSW semantic candidates using cosine distance
-> combine independent rankings with reciprocal-rank fusion
-> apply explicit exact-term, authority, version, and freshness rules
-> rerank a bounded candidate set with a cross-encoder when useful
-> check whether the evidence is sufficient
-> expand parent or adjacent context when needed
```

### Why graph scope comes first

Dependency questions often contain vague words such as “timeout,” “slow,” or “failure.” Searching a whole corpus for those terms creates noise. The graph provides the structural scope: the system itself, nearby dependencies, possible upstream causes, and possible downstream impact.

That scope improves both retrieval quality and cost. It reduces irrelevant candidates before vector search or document expansion. It also creates a better answer because the agent can distinguish a document about a similar symptom in an unrelated service from evidence about the relevant dependency neighborhood.

### Why hybrid retrieval is stronger than one method

Lexical search, commonly implemented with **BM25**, is excellent when a user names `PAYMENT-API`, an exact error code, or an incident ID. BM25 scores documents by the distinctive query terms they contain while avoiding a simple bias toward very long documents. Vector search is excellent when the user describes a symptom in different words from the document. Neither is enough alone.

Hybrid retrieval obtains candidates from exact-term, BM25 and vector channels, filters them by metadata, and combines their rankings with reciprocal-rank fusion. Fusion is useful because BM25 and cosine scores are not naturally on the same scale: it combines result positions rather than assuming that one raw score is directly comparable to the other. A cross-encoder can then compare the complete question against each item in a small fused candidate set more carefully. The system uses it only when evaluation shows that it improves accuracy enough to justify its latency and cost.

### Rewrite, retrieve, inspect, expand

For multi-turn conversations, the pipeline first resolves references such as “that service,” “the previous incident,” or “the one before it” into a standalone retrieval query. It records both the original question and the rewritten search intent so the process remains inspectable.

Retrieval then has a sufficiency gate. If the top chunks answer only part of the question, the system does not fill the gap with fluent speculation. It expands in a controlled order: first parent or adjacent chunk context, then another allowed source type, then a clarification request or an explicit evidence gap. This is the retrieval equivalent of an agent loop: obtain evidence, assess whether it is enough, and take the smallest justified next action.

## Step 9: let the agent gather evidence, not guess

The LangGraph workflow uses the RAG pipeline through approved tools. It does not simply dump every retrieved chunk into a prompt.

For a dependency investigation, the agent may:

1. resolve a user reference to a stable system ID;
2. use graph tools to establish current impact or root-cause candidates;
3. retrieve relevant evidence chunks using the graph scope and metadata filters;
4. recall reviewed historical memories only when they add useful context;
5. request parent context when the retrieved child is not enough;
6. build an evidence brief that keeps graph facts, current signals, documents, and historical lessons distinct.

The agent chooses the smallest sufficient set of tools. It does not fan out across every source on every request. When several sources are independent, the platform can query them in bounded parallel, with limits per investigation, session, backend, and model provider.

## Step 10: compose a grounded answer

The reasoning model receives a bounded evidence packet. Its job is to answer in a way an operator can use:

- state graph-derived current impact separately from document evidence;
- explain what the relevant runbook, incident report, or deployment note says;
- identify useful prior patterns as historical context;
- state the confidence and evidence gaps;
- recommend the next approved check where evidence is incomplete;
- attach citations that lead the operator to a source, page, section, chunk, or time window.

The verifier then checks that factual claims map back to the evidence packet. It can reject unsupported claims, request one more bounded retrieval step, soften an uncertain conclusion, or require an “insufficient evidence” answer.

This prevents a common RAG failure: retrieving a relevant passage, then allowing the model to add plausible but uncited details around it.

## Step 11: promote durable learning carefully

An investigation can produce a valuable reusable lesson. For example, a confirmed incident may show that a database connection-pool setting caused a specific timeout pattern after deployment.

The system promotes that lesson through a governed path:

```text
cited evidence and investigation result
-> draft failure pattern, resolution note, or investigation summary
-> validate system association, source references, and confidence
-> run grounding checks
-> human review and approval
-> active long-term memory
```

Long-term memory makes future investigations faster, but it remains historical context. It never overrides a current graph result or a current telemetry signal.

### Keep temporary context and durable knowledge separate

A mature knowledge design separates three lifetimes:

| Knowledge layer | Purpose | Retention and authority |
| --- | --- | --- |
| Session context | Keeps the current conversation coherent: selected system, recent tool results, and user references | Short-lived convenience state; not evidence by itself |
| Evidence corpus | Stores source-backed documents and retrieval-ready chunks | Searchable while the source is valid; every result must cite its origin |
| Reviewed long-term memory | Stores reusable lessons, patterns, and resolutions | Durable but governed historical knowledge; points back to evidence and never proves live state |

This separation prevents a common failure mode: treating a transient chat message or an unreviewed model summary as institutional truth.

## Step 12: evaluate, monitor, and improve the whole pipeline

A full RAG pipeline must prove that it works. The evaluation set contains real questions, expected source IDs, expected answer spans, graph associations, source constraints, and true no-answer cases.

| Measurement | Why it matters |
| --- | --- |
| Answer-span coverage | Shows whether chunking preserved the evidence required to answer |
| Precision/noise | Shows whether the retrieved context is focused enough to cite |
| Recall@K and reciprocal rank | Shows whether the right source appears early enough |
| Citation usefulness | Shows whether an operator can inspect the claimed evidence |
| Abstention accuracy | Shows whether the system avoids inventing an answer when evidence is missing |
| Unsupported-claim rate | Shows whether generation adds claims beyond retrieved support |
| Answer acceptance rate | Shows whether users found the final answer useful enough to accept or use |
| Manual-correction rate | Reveals where users repeatedly have to repair answer content, scope, or citations |
| Hallucination / grounding-failure rate | Tracks answers that assert claims the available evidence cannot support |
| Latency and cost | Shows whether the design remains usable in incident response |

The evaluation set can be bootstrapped from real questions and carefully reviewed synthetic question-answer pairs generated from trusted sources. Synthetic cases help widen coverage, but representative human-reviewed cases and genuine no-answer cases remain essential; a model should not be graded only against its own invented answers.

The team changes one strategy at a time: chunk size, overlap, embedding model, metadata filters, lexical/vector fusion, reranking, query rewriting, or context expansion. The new strategy is adopted only when it improves the same reviewed evaluation cases without unacceptable cost or latency. Usage feedback and correction patterns then close the loop: they show not only whether a source was retrieved, but whether the answer was actually useful and trustworthy.

## Step 13: use current observability signals responsibly

The complete pipeline also supports ongoing detection and investigation.

```text
metrics, logs, deployment events, and platform signals
-> deterministic threshold and baseline checks
-> normalized abnormal-signal packet
-> graph-scoped evidence and historical retrieval
-> agent ranks hypotheses and suggested checks
-> verifier checks the explanation
-> human reviews incident candidate and proposed learning
```

The system starts with cheap deterministic checks such as rising error rate, latency spikes, restart changes, readiness gaps, timeout counts, and baseline multipliers. It calls RAG and models only after a signal is abnormal. This keeps expensive AI work out of the healthy-system path.

The final output should describe risk and supporting evidence, not promise a future outage. For example: “Checkout is at elevated risk because Payment API timeout counts are rising, Payment API is upstream of Checkout in the graph, and a previous reviewed incident had a similar pattern.” The first two are current evidence. The last is historical context.

## The core RAG philosophy

The complete design follows one rule:

> Preserve the source, transform it traceably, retrieve it precisely, explain it with the right authority, verify the claims, and turn only reviewed lessons into durable memory.

The IPOS Final Sharing shaped the way this pipeline is explained: staged ingestion, controlled enrichment, chunking trade-offs, semantic retrieval, exact source context, bounded asynchronous processing, and evaluation. This project applies those ideas to operational dependency intelligence, where graph scope, historical memory, and current signals must all remain distinguishable.

---

# 8. Interview-ready explanations and glossary

## Why did you use a graph database?

> Service dependencies are relationships, not just rows. A graph database makes downstream impact and upstream root-cause traversal direct and explainable. It also gives the AI workflow stable graph facts instead of asking a model to infer topology from text.

## Why did you use LangGraph?

> An investigation may require several steps and conditional routing. LangGraph lets me model that work as explicit state and nodes: prepare the request, gather evidence through approved tools, reason over the results, verify the answer, and safely stop. It gives me flexibility without allowing uncontrolled agent behavior.

## Why use a ReAct-style loop?

> A single model answer is unreliable when the question requires several observations. The ReAct pattern lets the agent decide what it needs, call a narrow tool, observe structured evidence, and decide whether another step is necessary. The product records actions and limits the loop, so it stays auditable and bounded.

## What does the Kimi routing agent do?

> Kimi is the separately configured `AI_AGENT` model that coordinates the evidence-gathering loop. It reads the question, approved tool schemas, evidence already collected, tool trace, and any gap reported by the verifier. It then returns a structured decision: request one approved tool, declare the evidence brief ready, ask for clarification, or stop safely. After each tool result, LangGraph routes back to Kimi so the next action reflects the new observation. This makes the loop adaptive and avoids blindly calling every data source. Kimi proposes the route, but backend guards validate the arguments and backend services execute the real queries. The reasoning model writes the answer and the verifier checks it, so routing, communication, and quality control remain separate.

## Why separate the agent, reasoning model, and verifier?

> Each role has a different job. The Kimi routing agent plans evidence gathering, the reasoning model communicates clearly from a bounded evidence brief, and the verifier checks whether the answer overclaims. Separation reduces role confusion and prevents the answer-writing model from gaining tool authority.

## Why use RAG instead of only model memory?

> Operational knowledge changes and must be inspectable. RAG retrieves current project documents or reviewed historical evidence at answer time, so the response can cite a runbook, report, or source location. It also makes the knowledge base updateable without retraining a model.

## What is hybrid retrieval?


> Hybrid retrieval combines BM25-style keyword search, which is strong for exact identifiers and error messages, with vector search, which is strong for meaning and paraphrasing. Metadata filters narrow the scope first, rank fusion combines candidates fairly, and a reranker can improve ordering only after evaluation proves that it helps.

## How does an agent decide between graph, RAG, and memory tools?

> I treat them as different evidence authorities. The graph answers structural questions such as upstream and downstream impact. RAG retrieves source-backed procedures and reports. Long-term memory provides reviewed historical patterns. The agent chooses the tool that closes the current evidence gap, then labels the result according to what it can and cannot prove.

## How do you make a multi-turn RAG conversation reliable?

> I first convert ambiguous follow-ups into a standalone retrieval intent using the relevant conversation context, while keeping the original question for traceability. After retrieval, I check whether the evidence is sufficient. If not, I expand to a parent section, adjacent chunks, or another allowed source, or I ask for clarification rather than generating around a gap.

## How do you know whether RAG is improving?

> I evaluate retrieval and answer quality separately. Retrieval metrics include answer coverage, precision/noise, Recall@K, and ranking quality. Answer metrics include citation usefulness, abstention correctness, unsupported-claim rate, acceptance rate, and manual-correction rate. I change one variable at a time and keep only improvements that hold on reviewed cases within the latency and cost budget.

## What are Bronze, Silver, and Gold?

> They are staged data-quality layers. Bronze preserves the original source. Silver extracts and normalizes traceable content. Gold creates retrieval-ready records such as chunks, embeddings, labels, and citations. The separation makes reprocessing, auditing, and retrieval quality easier to manage.

## Why do chunks need overlap?

> An answer or procedure can cross the point where one chunk ends. A small overlap repeats nearby context in the next chunk, reducing the chance that retrieval returns only half the evidence. The trade-off is duplicated content, so overlap must be measured rather than chosen arbitrarily.

## Why not let the model write database queries?

> Generated queries are difficult to validate, authorize, test, and audit. Instead, the model selects from typed tools with structured arguments. Backend code owns query construction and execution. That keeps operational access predictable and prevents a language model from becoming an unrestricted database client.

## Final project narrative

> My project is an evidence-based dependency investigation platform. It starts with a graph model of services because topology is the foundation for impact analysis. I use a React graph workspace for operators and a FastAPI backend to keep UI, services, and data access separate. Neo4j owns dependency truth, while Postgres owns session state, evidence, memory, and audit lifecycle. A LangGraph workflow turns a user question into a bounded investigation: resolve entities, call approved graph or evidence tools, synthesize an answer, and verify that the answer is supported. The RAG roadmap extends this with staged Bronze/Silver/Gold ingestion, source-specific chunking, hybrid retrieval, measured evaluation, and observability evidence. The consistent principle is that models can plan, summarize, and rank, but deterministic backend services own identity, query execution, lifecycle, and trust.

## Source material for this study guide

This guide is based on the current root application, its architecture and RAG documentation, and the explanatory patterns in `C:\Users\86159\Documents\HTX\IPOS Final Sharing.pptx`. The IPOS deck informed the discussion of ingestion, chunking, retrieval, asynchronous enrichment, and evaluation. Its patent-specific components are treated as reference concepts rather than claims about this application.
