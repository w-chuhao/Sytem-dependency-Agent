# System Dependency Mapping Agent

## Seven-Minute Presentation Script

### Slide 1: Opening

“Good morning. I would like to introduce our System Dependency Mapping Agent. This project began with a simple observation: during an incident, engineers waste too much time piecing together context before they can respond effectively. We wanted to work on that issue and make diagnosis process more efficient.”

### Slide 2: The problem

“Currently in todays sop, Incident updates, vendor findings, logs, and engineering discussions are spread across chats, dashboards, reports, and people. Engineers must reconstruct what happened, identify the likely cause, determine the affected dependencies, and decide what to check next, while stakeholders still lack a clear incident view.

We also rely on manually configured thresholds and human judgement to assess system health. As systems evolve, these thresholds can generate noisy alerts, miss emerging patterns, or become less reliable.”

### Slide 3: The solution

“Our proposal brings the investigation into one evidence-backed workspace. The agent understands the incident, resolves affected systems, analyses the dependency graph, retrieves relevant RAG evidence from our knowledge base, evaluates the findings, and returns traceable next steps.

Together, these findings give engineers a stronger starting point for diagnosis: which systems are affected, where the problem may have originated, how the impact could spread, and what evidence supports the next action.”

### Slide 4: Human assistance and future recovery

“The first stage is human-requested assistance. The agent can show trends, analyse relevant logs, highlight possible failure points, and draft diagnostic or remediation options for engineers.

Later, it could recommend predefined recovery actions for our engineers. Execution would happen only after human review, authorisation, and safety conditions are satisfied.”

### Slide 5: Current MVP and future scope

The current MVP allows us to import documents such as past incident reports and AARs into a shared knowledge base. We have also mapped the dependencies between our systems. When an engineer asks the agent a question, it can draw from both these past records and the dependency map to provide a more complete, evidence-based response—showing what may be affected, how the issue could have spread, and what the engineer should investigate next.

After we complete the implementation and testing of this phase, the next phase is to connect live metrics, events, logs, and traces to our app. This would allow the platform to learn the normal behaviour of each system, instead of relying only on fixed thresholds. The AI could then correlate anomalies with dependency paths and past incidents. Our ai can then predict emerging risks based on the data it learned from, recommend better thresholds and next checks, and alert the relevant team through Teams. Any diagnosis, threshold change, or remediation would still require human review, authorisation, and an auditable workflow.”

### Slide 6: Expected outcomes

“The expected improve is faster and more coordinated triage across engineers, vendors, ground operations, and management. The increase in efficiency comes from reducing the time spent gathering information, tracing dependencies, and repeating the same checks across different teams. Greater effectiveness comes from giving everyone a more complete and consistent view of the incident, supported by relevant evidence and a separate verifier that checks whether the response is grounded in the available sources. At the same time, the shared workspace preserves operational knowledge for future incidents, while the read-only design ensures that engineers remain in control of all decisions and actions instead of the ai.”

### Slide 7: Efficiency and effectiveness

“Our pilot target for this mvp is to include less manual context gathering, faster detection and recovery, quicker root-cause analysis, and lower diagnostic effort. The main objective is to reduce initial diagnosis from hours to minutes and reduce service disruption.”

### Slide 8: Experience and governance

“The workspace also improves coordination. Engineers, vendors, and stakeholders work from one evidence-backed incident view.

Data security remains essential. Operational data passes through safety checks and verification before the AI presents a recommendation. Engineers still review, approve, and decide whether to act. The AI performs no autonomous production changes.”

### Slide 9: Scaled future and validation

“Building on this, as the platform scales, it could combine reports, maintenance records, logs, vendor findings, and live MELT data to learn what normal system behaviour looks like. This would help it identify unusual patterns earlier, warn teams of developing issues, and recommend when alert thresholds should be adjusted.”

We would measure diagnosis time, effort saved, recommendation usefulness, engineer confidence, adoption, traceability, and abnormal-pattern accuracy. Those results would guide each future expansion.”

### Slide 11: AI technologies

“The three main AI models we use each serve a different purpose. DeepSeek V4 Flash handles the investigation and reasoning, while Qwen3.5-122B provides a second verification step to check the response. Qwen3 Embedding converts our imported documents into searchable information for the RAG knowledge base. These models are brought together using LangGraph and LangChain, which form the core framework of our AI agent—coordinating its reasoning steps, tool usage, evidence gathering, and verification workflow.”

Neo4j stores graph dependency facts, while Postgres and pgvector hold sessions, evidence, and memory.

### Slide 12: AI agent workflow

“This brings us to the agentic workflow. Normal GenAI will generate answer based on the LLM. Our agent carries out rounds of controlled queries on our knowledge base to build the final answer.

It prepares the session context, classifies the request, blocks unsafe actions, and resolves the correct system ID.

It then chooses approved tools to inspect dependencies, search uploaded evidence, or retrieve reviewed memory. After every result, it decides whether another tool is needed. This cycle of deciding, acting, observing, and adjusting is what makes the workflow agentic.

So this is a clearer workflow diagram, once our frontend receives the user request, it gets routed to our agent, and it will go through many rounds of tools based investigation to gather evidence.

Once enough evidence has been collected, the model prepares an answer. A separate verifier checks it against graph paths, citations, and tool results. It can approve the response, revise an unsupported claim, or request more evidence.

Before returning the final answer to our user”

### Slide 13: Evidence RAG pipeline

“Due to time constraints, I will only briefly cover the RAG pipeline. When a document is uploaded, it is validated, checked for duplication, and previewed before being indexed and embedded into smaller, searchable chunks. These chunks are then stored in our knowledge base, allowing the AI agent to retrieve only the most relevant information when answering a question, while retaining references to the original source.”

### Slide 14: Deployment readiness

“The proof of concept works locally. Next, we will align with the platform team to come up with an architecture to deploy our testing version”

### Slide 15: Frontend

“Next, a very quick run through of how our current app will look like, this is just a testing version and we will continue to work on the minor details like desgin. The main page will show the full dependency graph of the ICA, with the graphchat at the bottom of the page.”

### Slide 16: CSV import

“Next, under the Import tab, engineers can upload a CSV containing the relationships between systems, and our app will help map them into the dependency graph.”

### Slide 17: Incident-report ingestion

“This is a sample of our documents ingestion workflow, there is an ai generated summary to let user check if they uploaded the correct document”

### Slide 18: Response before ingestion

“Before ingestion, the agent shows downstream impact but cannot confirm the historical cause or recovery procedure.”

### Slide 19: ReAct agent loop

“The ReAct loop loads context, resolves the system, retrieves graph and RAG evidence, evaluates the results, verifies the answer, and saves the trace and next steps.”

### Slide 20: Response after ingestion

“After ingestion, the same question produces cited historical evidence, specific observations, and more useful checks.”

### Slide 21: Agent loop with the knowledge base

“The same agent loop now combines knowledge-base evidence with the dependency graph.”

### Slide 22: Completed trace

“Every tool call, evidence item, verification result, and response is recorded.”

### Slide 23: Reflection and closing
“Finally, a brief reflection. Having most of the required tools available on Nexus greatly supported our development. Although we initially faced routing and connection issues while learning the Coder environment, these were eventually resolved. Our key takeaway was the importance of collaboration and engaging the platform team earlier.”


