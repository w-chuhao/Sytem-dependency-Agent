# Guided evidence investigation overlay — 2026-09-07

## Purpose

This additive overlay makes graph-chat investigations gather available uploaded
knowledge before the planner responds, then prevents a named outage, impact, or
root-cause answer from finalizing until the affected system has been resolved
and current Neo4j dependency evidence has been collected.

The AI still selects the graph-chat route and may choose additional approved
tools. Backend guards only enforce the minimum evidence needed to make a
current-impact claim safely.

## Included files

- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
- `backend/app/services/ai_agent/workflow_state.py`
- `backend/app/services/graph_chat/chat_service/service.py`

## Apply only after comparison

Compare every included file against the live company checkout. The local
`company_code` snapshot is a reference, not proof of the running source.
Apply this overlay only to the September 7 retry-capable LangGraph workflow
that has matching `workflow.py` and `edges.py`; do not apply it to an older or
partially overlaid workflow package.

Do not copy `.env` files, AI clients, configuration, certificates, Compose
files, dependency lockfiles, or volumes. This overlay deliberately does not
modify provider routing, DeepSeek/Qwen model assignments, TLS verification, or
Neo4j query construction.

## Expected behavior

For a graph-chat outage question with an available knowledge-base tool:

```text
searchUploadedEvidence
-> resolveSystemReference (when the AI classifier supplied a system reference)
-> listAffectedSystems, or listRootCauses for root-cause questions
-> model-written, grounded final answer
```

A knowledge-base search that returns no matches remains valid evidence of no
retrieved document context; it does not claim that no runbook exists. A failed
or unavailable graph step must remain a data gap, not become a claim that no
`AFFECTS` relationship exists.

## Deployment and verification

1. Back up or commit the live checkout, then compare the four paths above.
2. Copy only the matching files into the live source tree.
3. Build the shared image and recreate both consumers:

   ```text
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

4. Submit an outage question with a real system ID and confirm the tool trace
   contains knowledge-base search, resolution when applicable, and a current
   graph traversal before the final answer.
5. Confirm model retries and `invalid_json` diagnostics remain unchanged.

No secrets, credentials, certificates, raw evidence, or database data are in
this archive.
