# System Dependency Presentation Script

## Slide 1: Problem Statement

"This web app helps teams retrieve system dependency information quickly during incidents, when manual querying can be slow and inconvenient. It also provides controlled ways to create system nodes, add dependency relationships, and import dependency rows from CSV.

Users can ask questions to the chatbot in natural language. The backend translates those questions into safe, backend-owned graph tool calls, so non-technical staff can inspect dependency information without writing Cypher.

In the future, we can extend this by connecting additional data layers for logs, metrics, traces, alerts, and incidents. That would let us move from dependency lookup into broader observability and prediction, where the system can detect patterns and warn when a system may be at risk."

## Slide 2: Project Architecture Overview

"At a high level, the system has four parts.

First is the frontend. The React and Vite web app gives users a chat panel, a graph view, and CSV import tools.

Second is the backend. In the current codebase, the backend is implemented with FastAPI in Python. This gives us a clean path for LangGraph, LangChain tools, Neo4j, Postgres memory, and future AI or observability integrations.

Third is the graph truth source. The backend talks to Neo4j through `GraphService` and `Neo4jGraphRepository`. Neo4j stores `System` nodes and directed `AFFECTS` relationships. The relationship also stores fields like `protocol` and `propagate`, which help us understand how impact should travel through the dependency graph.

Fourth is the grounded response. Gemini helps classify ambiguous prompts, choose safe graph tools, propose session memory updates, and draft the answer, but all database access still happens through backend services. A verifier then checks higher-risk answers against the graph data and tool trace before the UI displays them."

## Slide 3: How The Web App Will Look

"This slide shows the main user workspace.

The user has a chat input for natural-language questions, a graph canvas for seeing systems and relationships, and supporting panels for the raw backend data or imported dependency rows.

The important design point is that this is not just a chatbot floating separately from the system map. The chat response can update the graph state. For example, if the user asks which systems are affected by a down service, the frontend can highlight the selected system and the related affected nodes.

The CSV import area supports adding or updating system dependency data in a controlled format, while the graph and chat area support exploration."

## Slide 4: Sample Prompt

"Here is an example of how the user interacts with the system.

The user does not need to write Cypher or know the graph schema. They can ask a plain-language question such as: which downstream systems are impacted if a particular system is down?

The frontend sends that prompt to the backend as JSON. The backend first decides whether the prompt should enter the graph-tool workflow. Clear graph questions go straight into the workflow; ambiguous prompts can be classified by Gemini; generic prompts can be answered without touching the graph.

If it is a graph question, the LangGraph agent decides which read-only graph tool is needed. For an impact question, that may become a tool call like `listAffectedSystems` or `getDownstreamGraph` with a resolved `systemId`.

After the backend receives the graph result, the answer is generated and returned to the UI together with structured data. That structured data is what lets the UI show the answer, render result cards, and update the graph highlight."

## Slide 5: What Is An AI Agent?

"Both generative AI and AI agents use LLMs such as GPT, Claude, or Gemini, but they are used differently.

Generative AI is mainly input-output based. The user gives a prompt, and the model generates a response from the information available in the prompt and its model knowledge. For example, a user can ask, “Generate a plan for my birthday party,” and the model will produce a suggested plan.

An AI agent goes further. It uses the LLM as a reasoning layer, but it can also call tools to complete a task. The agent reads the user’s request, understands the intent, decides which tools are needed, and uses them to gather information or take action. For example, for the same birthday party request, an agent could check the user’s calendar, create an event, open a notes app, add a grocery list, search online for supplies, or even purchase items if it has permission.

For our project, an AI agent is more suitable than basic generative AI because the system depends on live and structured operational data. With simple generative AI, we would need to constantly feed updated graph data, logs, metrics, incidents, and system information into the prompt. This is inefficient and unreliable as the platform grows.

With an AI agent, the data can remain in the proper systems: Neo4j for dependency graphs, Postgres for chat sessions, user preferences, and future application records, OpenSearch or Loki for future logs, and other tools later. The agent can decide which approved backend tool to use based on the user’s question. For example, if the user asks about affected systems, the agent can query the graph service. If the user later asks about recent errors or prediction, that can become a controlled log or metric tool.

This makes the agent approach more scalable and practical for our platform. The AI does not need to “remember” everything. Instead, it retrieves current information from the right source, uses controlled tools, and can combine multiple steps to answer complex operational questions such as impact analysis, root-cause investigation, incident explanation, and dependency troubleshooting."



## Slide 7: AI Agent Architecture

"This architecture view shows the same workflow as a system diagram.

On the left, the user prompt enters the frontend UI. The frontend has the chat panel, graph view, and CSV import UI. The browser does not call Gemini directly; this keeps the API key and prompt construction on the backend.

The request goes from the frontend to the backend API. In the current code, the route is `/api/ai/query-graph`. The backend then passes the request into `GraphChatService`, which coordinates session memory, safety checks, deterministic and model-assisted routing, agent execution, fallback handling, and verification.

Inside the service, the first important component is routing. It decides whether the prompt should enter the graph-tool workflow. This combines simple deterministic checks for obvious graph or generic prompts with Gemini classification for ambiguous prompts.

If the prompt enters the graph workflow, LangGraph becomes the main orchestrator. It controls the `prepare_request`, `agent`, `tools`, `normalize_evidence`, `finalize`, and `unsupported` states. The Gemini primary model chooses the next tool action, but it is connected to the LangGraph and LangChain tool layer, not directly to Neo4j.

LangChain provides the typed tool layer. Those tools go into Graph Services. Graph Services call the Neo4j repository, and the repository runs backend-owned Cypher queries. Neo4j sends back graph facts: systems, dependency edges, affected systems, root-cause candidates, protocols, and graph topology.

The graph facts flow back to the agent as tool results. The agent may call another tool, or it may produce a final answer. If the system reference resolver says a name is not found or ambiguous, the agent stops and asks for confirmation instead of guessing and continuing.

That final answer is then checked by the verifier model against the tool trace and graph data. This means we have a second model pass whose purpose is not to be creative, but to remove unsupported claims.

Finally, the frontend receives a grounded answer plus structured data. This is why the UI can display both the natural-language explanation and graph highlights. The safety boundary is that users only interact with the web app; all graph access goes through approved backend tools, and the chatbot cannot write directly to Neo4j."


## Closing

"In the future, easy to scale as we can just add more tools to achieve our objectives."







## Slide 6: Prompt Processing Flow

"This slide is the main workflow, so I will walk through it step by step.

Step 1: the prompt enters the frontend. In the code, the `ChatPanel` captures the user's question. When the user presses send, `App.jsx` calls `queryGraph` from `frontend/src/api/aiApi.js`.

Step 2: the frontend sends a JSON request to the backend. The body looks like `{ userId, sessionId, question, history }`. The history is a compact conversation log, while `userId` and `sessionId` let the backend resume Postgres-backed chat sessions and preferences.

Step 3: the backend receives the request at `POST /api/ai/query-graph`. This route is defined in `backend/app/api/graph_ai_routes.py`. FastAPI validates the request with the `GraphChatRequest` model, then calls `GraphChatService.answer_graph_query`.

Step 4: the backend checks safety first. If the user asks to delete or remove graph data, `DestructiveGraphRequestPolicy` blocks the request. This is why the chatbot is read-only for graph operations.

Step 5: before the agent runs, `GraphChatService` uses deterministic routing and a Gemini intent classifier for ambiguous prompts. The goal is not to choose the exact graph tool yet; the goal is to decide whether the prompt should enter the graph-tool workflow at all.

If the prompt is clearly generic, such as a greeting or a question about app capabilities, the backend can return a normal chat response without calling graph tools. If the prompt is clearly about systems, dependencies, impact, protocols, or root causes, it enters the graph workflow. For ambiguous prompts, the Gemini classifier returns a route decision such as `graph_query`, `generic_chat`, `needs_clarification`, or `unsupported`.

Step 6: if the route is a graph query, the LangGraph agent loop begins. The current implementation is in `backend/app/services/ai_agent/graph_chat_workflow.py`. LangGraph models the workflow as explicit states, including `prepare_request`, `agent`, `tools`, `normalize_evidence`, `finalize`, and `unsupported`.

Step 7: the LangGraph agent uses LangChain structured tools. Gemini is the primary model that decides the next tool action, but it does not directly call Neo4j. It can only request approved read-only tools exposed by the backend.

Step 8: before graph traversal tools run, the system may call `resolveSystemReference`. This is important because users may type display names, aliases, or slightly wrong system names. The resolver allows exact matches and very small typos, but it no longer jumps from a loose phrase like 'auth svc' to a different system automatically. If the system is not found or the match is ambiguous, the agent stops and asks the user to confirm the closest candidate.

Step 9: once the system ID is safe to use, the approved tool calls `GraphService`. `GraphService` exposes graph operations like `list_systems`, `get_downstream_graph`, `list_affected_systems`, `list_root_causes`, filtering by protocol, and looking up systems by type.

Step 10: `GraphService` delegates to `Neo4jGraphRepository`, which runs backend-owned Cypher queries against Neo4j. For example, downstream impact follows outgoing `AFFECTS` relationships, while root-cause analysis follows incoming paths to identify upstream candidates.

Step 11: Neo4j returns records. The repository maps those records into plain Python dictionaries or lists, such as affected system IDs, root-cause objects with `systemId` and `minHops`, or graph objects with `nodes` and `edges`.

Step 12: the backend records each tool result into a tool trace. The trace stores the step number, tool name, arguments, reason, and summarized result. This trace is important because it becomes the evidence trail for the final answer.

One AI-agent loop is basically: think, choose an action, observe the result. In one loop, Gemini either asks for one approved backend graph tool, or decides it already has enough evidence to answer. If it returns a `tool_call`, the backend executes that tool and adds the result to the trace. Then the next loop starts, and Gemini can now see the new graph evidence.

The agent knows it needs another loop when the current trace is not enough. For example, if the user says 'payment service' instead of an exact system ID, Gemini may first call `resolveSystemReference`. After that result comes back, it may do a second loop to call `listAffectedSystems` or `getDownstreamGraph` using the resolved ID.

The agent ends when the LangGraph workflow reaches the finalize state. That means it believes the tool trace already contains enough graph facts to answer safely, or it has hit a controlled stop such as unknown system reference, unsupported request, or clarification needed. There is also a hard safety limit, so the agent cannot keep calling tools forever.

Step 13: after the final answer is formed, the backend sends it to `GraphAnswerVerifier`. The verifier is another Gemini call, but its job is different: it checks whether the draft answer is fully grounded in the tool trace and graph data.

Step 14: if the verifier finds unsupported claims, it can revise the answer. If it is grounded, it approves it. The final response returned to the frontend includes the answer, data, route decision, possible candidates, tool trace, verification status, optional AI explanation, follow-up suggestions, session state, and memory references when available.

Step 15: the frontend receives that structured response. `ChatPanel` renders the answer, candidates, and verification status, while `buildChatGraphAction` maps the latest successful tool call into graph UI actions, such as selecting a system, switching to impact analysis mode, or fitting the graph to affected nodes."


## Slide 8: Overall Future Architecture Plan

"This final architecture view shows how the current dependency graph chatbot can evolve into a fuller observability and dependency intelligence platform.

On the left, the user still starts from the same frontend experience: chat, graph exploration, dashboards, and import tools. The important point is that the graph remains the center of the product. Whether the user is asking about impact, root cause, logs, metrics, alerts, or incidents, the answer should connect back to stable system IDs and visible graph highlights.

The backend API remains the boundary between the browser and the operational systems. It exposes routes for graph queries, AI chat, imports, and later observability or incident workflows. This keeps API keys, prompt construction, tool execution, and data-access rules on the server side.

In the middle, LangGraph is the workflow engine. Today it handles graph Q&A with explicit `agent`, `tools`, evidence normalization, and finalization steps. In the future, the same pattern can support longer investigations, such as checking dependency impact, pulling recent alerts, reviewing logs, summarizing metrics, and producing an incident timeline.

LangChain provides the typed tool layer around those workflows. Instead of allowing the model to write arbitrary database queries, the backend exposes specific tools: graph lookup tools, system reference resolution, incident tools, log summary tools, metric query tools, and runbook or document retrieval tools. This keeps the model useful while keeping execution controlled.

Gemini connects to the orchestration layer, not directly to Neo4j or the observability stores. It can classify the prompt, choose tools, draft explanations, and verify answers, but all real data access still goes through backend services.

On the right is the data layer. Neo4j remains the dependency graph source of truth for systems, relationships, protocols, propagation rules, and stable system IDs. Postgres now supports chat sessions, session state, events, and user preferences, and later it can expand into incidents, configuration, users, audit records, and richer memory. We can also integrate logs from Loki, OpenSearch, or ClickHouse; metrics from Prometheus or VictoriaMetrics; traces from Tempo or Jaeger; and alert data from the monitoring stack.

At the bottom is ingestion. Kubernetes discovery workers can populate runtime objects like namespaces, deployments, pods, services, and ingresses. Observability ingestion can link logs, metrics, traces, alerts, and incidents back to the same system IDs in the graph.

Finally, there is a tracing and governance layer. Tool calls, model inputs, model outputs, route decisions, verification results, and audit records should be logged. This is important because operational AI needs to be explainable. During an incident, users should be able to see not only the final answer, but also what tools were called and what evidence supported the answer.

So the final plan is not just a chatbot. It is a graph-first operations intelligence platform where AI helps investigate system behavior, while the backend still owns the tools, the data boundaries, and the evidence trail."
