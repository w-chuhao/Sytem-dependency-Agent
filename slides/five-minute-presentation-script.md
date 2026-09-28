# System Dependency Mapping Agent

## Five-Minute Presentation Script

### Slide 1: Opening

“Good morning. I would like to introduce our System Dependency Mapping Agent, a project that began with a simple observation: when an incident happens, our engineers often spend too much time piecing the context together before they can respond effectively. We therefore wanted to develop a system that could make this process more efficient.”

### Slide 2: The problem

“The reason is that incident updates, vendor findings, logs, and engineering discussions are spread across different platforms and people. Engineers must reconstruct what happened, identify the likely cause, understand the dependencies, and decide what to check next.

We also rely on manual thresholds and human judgement. As systems change, these can create noisy alerts or miss emerging problems. The result is slower diagnosis and no clear incident view.”

### Slide 3: The solution

“So, our proposal brings the investigation into one evidence-backed workspace. The agent identifies affected systems, analyses dependencies, retrieves relevant evidence, and returns traceable next steps.

The AI selects approved tools, while the backend controls the queries and evidence.”

### Slide 4: Human assistance and future recovery

“The first stage is human-requested assistance. The agent analyses trends and logs, highlights possible failure points, and suggests options for engineers.

Later, predefined recovery steps could follow, but only after human review, authorisation, and safety checks. The system would then confirm the outcome.”

### Slide 5: Current MVP and future scope

“Today, the demo uses uploaded reports, maintenance records, the dependency graph, and the RAG knowledge base. It returns affected systems, evidence, graph paths, and next checks.

Live MELT data, adaptive baselines, anomaly detection, Teams alerts, and human-approved remediation remain future capabilities after we validate this workflow.”

### Slide 6: Expected outcomes

“So what value can this bring to our teams? It can support faster triage, evidence-backed answers, and one shared investigation workspace. The knowledge base also helps engineers reuse previous findings instead of starting from zero.”

### Slide 7: Efficiency and effectiveness

“In practical terms, our pilot targets are less manual context gathering, faster diagnosis, and lower resolution time. The main objective is to reduce initial diagnosis from hours to minutes.”

### Slide 8: Experience and governance

“Just as importantly, engineers, vendors, and stakeholders work from the same incident view. Approved tools, verification, and final human validation keep the assistance governed. The AI performs no autonomous production actions.”

### Slide 9: Scaled future and validation

“Looking further ahead, operational data could support learned baselines and earlier pattern detection. We would measure diagnosis time, recommendation quality, effort saved, engineer adoption, traceability, and the accuracy of abnormal-pattern detection.”

### Slide 10: Transition

No screenshot was supplied for slide 10. Use it only as a brief transition into the AI section.

### Slide 11: AI technologies

“To support this, DeepSeek V4 Flash handles the investigation and reasoning. Qwen3-5-122B verifies the result, while Qwen3 Embedding makes documents searchable. LangGraph coordinates the workflow, Neo4j stores dependency facts, and Postgres with pgvector holds the evidence and memory.”

### Slide 12: AI agent workflow

“This brings us to the agentic workflow. Normal GenAI answers immediately. Our agent carries out a controlled investigation.

It prepares the context, classifies the request, blocks unsafe actions, and resolves the correct system ID. It then chooses an approved tool to inspect dependencies, search evidence, or retrieve reviewed memory.

After each result, the agent decides whether another tool is needed. This cycle of deciding, acting, and observing is what makes the workflow agentic.

Once it has enough evidence, the model prepares an answer. A separate verifier checks the graph paths, citations, and tool results. It can approve the response, correct an unsupported claim, or request more evidence.

The model cannot execute arbitrary database queries, and every action is recorded. This provides flexibility, safety, and auditability.”

### Slide 13: Evidence RAG pipeline

“The workflow receives evidence through the RAG pipeline. Each document is validated, linked to relevant systems, and stored in searchable sections with source references, preserving its citations.”

### Slide 14: Deployment readiness

“The local proof of concept works. Next comes a bounded pilot with the platform team.”

### Slide 15: Frontend

“Here is the graph and AI investigation workspace.”

### Slide 16: CSV import

“Engineers preview and validate CSV dependencies before import.”

### Slide 17: Incident-report ingestion

“Documents are validated before becoming searchable evidence.”

### Slide 18: Response before ingestion

“Before ingestion, the agent has graph impact but lacks procedural evidence.”

### Slide 19: ReAct agent loop

“The ReAct trace shows the agent resolving the system, retrieving evidence, evaluating the result, verifying the response, and saving the trace.”

### Slide 20: Response after ingestion

“After ingestion, cited evidence makes the answer more specific.”

### Slide 21: Agent loop with the knowledge base

“The same loop now includes the knowledge base.”

### Slide 22: Completed trace

“Every tool call and verification is recorded.”

### Slide 23: Reflection and closing

“Finally, we learned to involve the platform team earlier. Next comes a controlled pilot to validate the approach. Thank you.”

## Timing and delivery notes

- Slides 1–9: approximately 2 minutes 45 seconds.
- Slides 10–13: approximately 1 minute 25 seconds, with most of this time on slide 12.
- Slides 14–23: approximately 40 seconds. Move through these as a visual walkthrough.
- Present all percentages and time reductions as pilot targets, not achieved results.
- Slides 6 and 7 show different diagnosis targets. Say “reduce diagnosis from hours to minutes” rather than quoting either figure.
- The supplied archive does not contain an image for slide 1 or slide 10.
