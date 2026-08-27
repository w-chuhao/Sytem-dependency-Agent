# Blended evidence and graph investigation overlay

Apply the updated evidence repository, retrieval service, and DOCX processor
from this bundle. They preserve table position/heading metadata and return
associated confirmed system IDs with each cited evidence result. No schema
migration or new dependency is required.

In the receiving checkout's existing graph-chat workflow, retain the current
provider-neutral `AITextClient` and register the existing read-only
`searchUploadedEvidence` tool alongside graph tools. Route report, maintenance,
mitigation, recommendation, and procedure questions into that investigation
workflow. Before a final answer, require a bounded evidence search using the
user question; then use read-only graph tools for systems explicitly named by
the user or returned as confirmed source associations. Do not generate or
execute model-provided SQL or Cypher.

Answers must separately label cited report findings and graph dependency
context. A system mentioned incidentally in a report must not override a
directly cited mitigation action.

After deployment, re-ingest the affected DOCX report so its chunks receive the
correct heading and table metadata. Build and recreate the full Compose stack
without `-v`, preserving named volumes.
