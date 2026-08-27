# System Dependency Platform Video Script

## Introduction

"This is a demonstration of our current prototype for sthis project. I will start with a clean system state and demonstrate a sample workflow.

"The main user interface brings several functions into one workspace. We have an UI to display the system dependency relations between our systems, our ai agent chatbot. We can import system dependency file to build our graph database,ingest documents for our knowledge base


"First, I will ingest the full CSV file containing our system dependency data. The application previews and validates the CSV before applying it, so we can confirm the systems, types, dependencies, and propagation settings. Once it is applied, the graph is populated in Neo4j and will be shown in our frontendw."

"At this point, the dependency graph is the source of truth for system relationships. It shows which systems can be affected when another system fails or changes. The graph is updated through the controlled import flow, not by the AI directly."

## First Graph Chat Query

"Now I can ask Graph Chat a dependency question in plain language, such as: what will happen if aps is down'"

"For this type of question, Graph Chat retrieves the live dependency information from Neo4j using approved read-only graph tools. The configured AI model decides which safe tool is appropriate, while the backend constructs and executes the actual database query."

"The response is grounded in the imported dependency graph and can highlight the affected systems and relationships. The model explains the result, but it cannot run arbitrary database commands, change the graph, or delete data."

## Document Ingestion

"Next, I will ingest a maintenance plan or runbook for one of the systems in the graph."

"I can also preview the systems that the document is related to. This lets me double-check that the document is linked to the correct systems before I continue."

"When the document is ingested, the platform extracts its text vectorise it and stores it as searchable evidence chunks with source information. this adds a second source of operational knowledge."




## Second Graph Chat Query

"Now with the same question"

Now you can see, the answer is enhanced with information the agent extracted from the knowledge base we just uploaded

"So the system can draw from more than one kind of knowledge. The graph provides live dependency facts, uploaded evidence provides detailed and traceable document facts, and approved long-term memory provides reusable operational summaries. "

## Closing

"The result is one operational workspace. We can import a dependency graph from CSV, ask grounded graph questions, ingest operational documents, and then ask grounded document-backed questions in the same Graph Chat."

"The safety principle stays the same throughout: the AI is the reasoning and answer-drafting layer, but all database access is limited to approved, typed, read-only backend tools."
