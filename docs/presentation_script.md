# System Dependency Presentation Script

## Slide 1: Project Overview

"This project is about giving operations teams a faster and safer way to to query the systems dependency database directly during an outage or service degradation, teams want quick answers to questions like: what breaks downstream, what depends on this system, and what is the likely upstream root cause.

The goal of this project is to put an AI agent on top of that dependency graph, allowing users to ask questions in plain language, and the application returns grounded answers based on approved backend graph tools rather than free-form database access.

In the longer term, this same pattern can be extended beyond dependency lookup. We can connect additional operational signals such as logs, metrics, alerts, or incidents, so the platform can move toward broader observability and prediction."

## Slide 2: Project Architecture Overview

"At a high level, the current system has four main parts.

First is the frontend. The React and Vite TypeScript web app gives users a chat interface, a graph view, a memory review screen, and CSV import tools.

Second is the backend. FastAPI receives the request, validates it, and passes it into the graph chat workflow. This is where the LangGraph orchestration, LangChain tools, Gemini integration, and backend safety logic live.

Third is the graph database. Neo4j is the source of truth for dependency data. It stores `System` nodes and directed `AFFECTS` relationships, together with node metadata like tier, component kind, and owner domain, plus relationship metadata like protocol, interaction type, impact, propagation, and reason.

The postgres database stores chat sessions, short-term session memory, user preferences, governed long-term memory records, memory review state, and memory pipeline jobs. Long-term memory is used for compact governed records such as investigation summaries, failure patterns, and how past incidents were handled. Raw system logs and full incident documents should stay in the selected observability or search backend, such as OpenSearch, with Postgres memory storing summaries and evidence references.

Fourth is the AI agent. Gemini helps with routing, tool selection, answer drafting, and verification, but it does not directly query the database. All graph access still goes through approved backend tools and services.

At the bottom of the slide I also show the current technical stack and the key dependencies already used in the project, to make it clear that this is implemented as a working system rather than only a conceptual design."

## Slide 3: How The Web App Will Look

"This slide shows the main user workspace.

The layout combines three things in one operational view.

First is the chat area, where the user asks plain-language questions and receives grounded answers.

Second is the graph visualization, which gives a direct picture of systems and dependency relationships. This is useful because the answer is not only text. The UI can also highlight the relevant nodes and edges in the graph.

Third is the CSV import area, which supports controlled addition of dependency data. The intended flow is still preview first, validate the rows, then explicitly apply the import.

So the main point of this slide is that the product is one workspace: ask the chatbot, inspect the graph, and maintain the dependency data from the same interface."

## Slide 4: Raw Neo4j And Postgres Data

"This slide gives a high-level look at the two data stores behind the application.

At the top is the raw Neo4j view. This is where the dependency graph actually lives. It is structured for impact analysis, root-cause checks, and dependency exploration across `System` nodes and directed `AFFECTS` relationships.

At the bottom is the Postgres side. This is not a second copy of the dependency graph. It stores the SQL memory layer that supports the AI workflow, such as session state, chat memory records, governed long-term memories, and memory pipeline status.

The reason this separation matters is that graph truth and AI memory have different jobs. Neo4j holds the dependency facts, while Postgres holds conversational context, reviewable memory, and durable operational summaries around the agent workflow."

## Slide 5: Sample Prompt

"This slide shows a simple example of how the user interacts with the system.

The user starts with a plain-language operations question instead of writing Cypher directly. In the example here, the user asks what happens if a specific system goes down.

The agent then turns that prompt into approved backend tool calls. Those tools query the graph safely through backend services and return the relevant dependency paths or affected systems.

Finally, the UI shows the response together with supporting structure such as graph highlights and verification-related metadata.

The AI explanation can also use approved long-term memory when relevant, using compact summaries and evidence references for past incidents, failure patterns, and relevant operational evidence.

So this slide is useful for setting up the rest of the presentation: the user asks one natural-language question, and the system handles the translation, data retrieval, and grounded response."

## Slide 6: What Is An AI Agent?

"This slide explains why we use an agent pattern instead of treating the model as a plain text generator. Why is AI agent ths thing now, more powerful and make better use of the LLM models

Generative AI it can generate responses only based on the information given to it. It is like the chatgpt web app, where I can only prompt and it will only generate plain text/image response. 

A simple example can be like editing a PowerPoint file.

With plain generative AI, you might ask: “Update slide 3", what you need to do is to attach your current deck of slide, and then it will generate that whole deck of slides again for you to download. It cannot directly open and edit your existing PowerPoint. It can only generate new text, or create a new version based on what you input.

An AI agent adds controlled tool access, like hands and legs. The model is still the reasoning layer, but it can call approved backend tools to retrieve specific information and actually to help me make the change. Like codex.

So same example with powerpoint slides,

With an AI agent, the model can use approved tools to find the PowerPoint file, read the relevant slide, and apply the requested change to the existing document on my computer, but ofcourse you need to give it the relevant permissions.

In this project, there are multiple databases that we need to query to achieve our results, with an AI agent, the model can use an approved backend tool to query multiple data sources through controlled tools. It retrieves the actual connected systems from the database/or systems logs, then explains the impact in natural language.
Instead of needing to constantly feed the model new data that is collected in the database.

This makes the system more practical and grounded. The agent can retrieve relevant facts, such as dependencies or system types, and then generate an answer based on actual backend data."

## Slide 7: Updated System Dependency Graph Chat Architecture

"This slide is the end-to-end architecture for the current graph chat system.

The flow starts on the left with the frontend UI. The chat panel captures the user prompt, the graph panel shows the dependency map, the CSV import panel supports controlled updates, and the graph chat hook keeps UI state and graph actions in sync.

That request goes into the FastAPI backend, where the API routes hand the work to `GraphChatService`.

Inside `GraphChatService`, the first layer is safety and routing. Unsafe write or delete requests are blocked, the hybrid prompt router decides whether the request is a graph query, generic chat, clarification, or unsupported, and the memory coordinator prepares the session history and preferences.

From there, LangGraph becomes the main orchestrator. The current nodes are now `prepare_request`, `agent`, the `tools` to `agent` loop, `normalize_evidence`, `finalize`, and an unsupported safe stop. That is the main update from the earlier version of the slide: the LangGraph node names now match the current codebase.

Gemini supports two different jobs in this flow. One Gemini model classifies ambiguous prompts at the routing stage, and the primary Gemini model chooses safe graph and memory tools and drafts the answer.

Those tool calls are still constrained to backend-owned services. `GraphService` and `SystemReferenceResolver` expose approved read-only operations, and those eventually go through repository-owned Cypher queries in Neo4j.

At the bottom, short-term memory is now a first-class part of the architecture. `ShortTermMemoryBuilder` updates session state, `PostgresSessionService` persists session records and events, and the verifier checks the final answer against the tool trace and graph data.

The response returned to the frontend includes the answer, supporting data, tool trace, verification result, and graph highlights. So this slide shows the full boundary: model reasoning is allowed, but data access still stays inside approved backend services."

## Slide 8: Short-Term Memory In Postgres

"This slide explains what the SQL database is storing for the AI memory layer.

Postgres is not the source of truth for dependency relationships. Neo4j still owns the graph. Postgres is used for durable session context so the chatbot can handle follow-up questions more coherently.

The first table is `agent_sessions`. This gives us one durable session record per browser conversation, including the browser user, title, status, and activity timestamps.

The second is `session_events`. This is the append-only event history for replay and audit. It includes user messages, assistant messages, tool calls, state updates, and errors.

The third is `session_state`. This is the latest JSONB working memory used for fast follow-ups. It can store things like the current goal, selected systems, resolved IDs, filters, task progress, the last result set, evidence, and references.

The fourth is `long_term_memories`. This holds shared team operational memory such as investigation summaries, resolution notes, and reusable failure patterns. Each row has a `scope_id` for team/workspace sharing plus `user_id` and session links for attribution and audit.

The small diagram on the right shows the relationship between those tables. `agent_sessions` is the parent chat session, `session_events` keeps the transcript and tool trace, `session_state` keeps the working memory snapshot, and `long_term_memories` stores shared operational learnings that can outlive one chat.

The key rule is the sentence at the bottom of the slide: Postgres memory is advisory context. Current user instructions and current graph or tool results from Neo4j still take precedence."

## Slide 9: Runtime Trace Example

"This final slide shows a real runtime trace from the system.

The purpose of showing this is to make the workflow concrete. The system is not just returning a sentence. It is also recording what happened during the investigation.

In the trace, you can see memory operations such as loading the session, loading session state, and recalling preferences. You can also see the LangGraph investigation steps, the tool calls chosen by Gemini, the resolved system reference, the graph query that lists affected systems, and the verifier result.

This is important from an engineering and governance perspective. During an operational investigation, we want the answer to be explainable. We should be able to inspect which tools were called, what evidence came back, and how the final answer was produced.

So the main takeaway is that the system is designed not only to answer graph questions, but to do so through a traceable and auditable backend workflow."
