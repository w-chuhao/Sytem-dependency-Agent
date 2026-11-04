# Data handover chapter map

`neo4j.md` explains dependency nodes, directed edges and graph rules;
`postgres.md` explains durable sessions, evidence and memory;
`document-processing-and-search.md` explains conversion, chunks and searchable indexes.

Open only the store involved in the task. For schema or data operations, move
to `../initial-setup.md` or `../code-changes.md`, confirm the live target and
distinguish authoritative records from rebuildable indexes.

Document review is evidence-source metadata, not long-term-memory approval.
Reviewed representations need indexing/refresh; Optional ranking experiments
operate on authorized candidates and add no schema or index migration.
