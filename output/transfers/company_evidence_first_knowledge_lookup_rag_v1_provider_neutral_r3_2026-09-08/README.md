# Evidence-first knowledge lookup + document-profile RAG v1 — company overlay

Date: 2026-09-08  
Scope: additive graph-chat routing, LangGraph state, and document-profile evidence retrieval.

## Purpose

The graph assistant rejected read-only policy/document questions before it
searched indexed internal evidence. This overlay does not enumerate policy
topics such as SLAs, severity levels, or resolution times.

When the AI classifier labels a normal information question as `generic_chat`
or `unsupported`, the backend changes the route to `graph_query` with the
internal `evidenceFirst` flag. The LangGraph workflow calls
`searchUploadedEvidence` before its first model-planning step. The final answer
must remain grounded in retrieved evidence; if no relevant indexed evidence is
found, it must say so rather than invent a policy answer.

Greetings and explicit product-help prompts remain generic. Write requests are
still blocked before routing, and long-term-memory curation keeps its existing
route.

The included document-profile RAG v1 change creates a small, citeable profile
chunk for newly ingested TXT, DOCX, and PDF evidence. It contains only explicit
document metadata such as labelled owner, author, version, and effective-date
fields. Retrieval gives those profile chunks a bounded preference for matching
metadata questions. It never infers metadata from a filename or unlabelled
prose.

## Included files

- `backend/app/services/graph_chat/intent_routing.py`
- `backend/app/services/graph_chat/chat_service/service.py`
- `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/workflow_state.py`
- `backend/app/services/evidence/document_processor.py`
- `backend/app/services/evidence/retrieval.py`

No provider client, configuration, `.env`, certificate, migration, database,
frontend, or volume files are included.

## Apply safely

This overlay was prepared against the 2026-09-01 company snapshot and later
captured graph-agent files. It is not proof of the live checkout state.

1. On the company machine, compare every included source file with the live
   checkout. Merge the small changes; do not blindly overwrite a newer live
   file.
2. Run `PRE_DEPLOY_CHECK.sh` from the extracted package against the live
   checkout. It must exit successfully before rebuilding. It rejects legacy
   Gemini client references and verifies that the workflow imports
   `AITextClient`.
3. Preserve the live OpenAI-compatible `AITextClient`, provider assignments,
   TLS/Nexus configuration, `.env`, and all named volumes.
4. Build the shared backend image and recreate both consumers:

   ```sh
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

## Verify

Ask: `What is the XXX target resolution time for Severity-2 problems?`

The response must include a `toolTrace` entry for `searchUploadedEvidence`.
If the policy document was confirmed and indexed, the answer should cite its
evidence. If it was not indexed or has no matching content, the answer must say
that no matching internal evidence was found.

For document-profile RAG v1, re-ingest a document after deployment, then ask a
metadata question such as `Who is the owner of this policy document?`. If the
document explicitly states an owner, the returned evidence should include a
`Document profile` citation. Existing evidence is not retroactively changed;
use a supported re-ingestion path and do not delete data or volumes.

Do not use `-v`, delete volumes, replace `.env`, or disable TLS verification.
