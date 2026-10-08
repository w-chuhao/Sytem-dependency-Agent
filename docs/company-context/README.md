# Company Coder context

This is the starting point for work intended for the separate company/Linux Coder machine. It keeps the authoritative original handover notes intact, while making the current code reference and safety rules easy to find.

## Source of truth and precedence

### Meaning of “refer to company code”

When the user asks an agent to **refer to company code**, it means the agent must consult both of these references before answering or changing company-targeted code:

1. [Current company code snapshot](../../company_code/README.md), including the source files beneath `company_code/`.
2. The relevant dated ZIP archive or remaining non-duplicate source folder in [output/transfers](../../output/transfers/README.md).

The agent must compare the relevant files and dates rather than assuming either source alone is complete. The current snapshot is the primary latest reference; transfers may contain historical, additive, or missing context that should be carried forward only when compatible with the snapshot and live company checkout.

1. Inspect the live company repository and running environment first. This documentation is a handover aid, not proof of deployment state.
2. [Current company code snapshot](../../company_code/README.md): the
   user-designated 2026-09-01 base plus targeted later candidate updates. Read
   its README and the latest dated handover, then compare target files before
   copying them to the company machine.
3. [Transfer archive guide](../../output/transfers/README.md): dated, historical overlays. Read each archive's README and compare it with the snapshot; do not apply an old overlay blindly.
4. [Verbatim raw handover notes](raw/): exact Markdown copies of every `.txt` context file under `output/other_machine_context_2026-08-21`. They preserve details that a summary might omit.

## Read by task

- Pending OpenSearch/Docling Nexus discovery and deployment discussion: [October 6 follow-up checkpoint](opensearch-docling-followup.md).
- Deployment, Coder, TLS, containers, and volumes: [Coder environment](coder-environment.md).
- Model clients, Qwen/GPT-OSS, and Qwen3 embeddings: [AI provider rules](ai-provider-and-models.md).
- Current snapshot contents and recent change areas: [Current company code](current-company-code.md).
- Company transfer versioning and package selection: [Transfer revision ledger](transfer-revisions.md).
- RAG quality work and the evaluation harness: [RAG and evaluation](rag-and-evaluation.md).
- Current persistent-graphroot, missing-volume, Neo4j Java-launcher diagnosis,
  and cumulative R2 deployment procedure:
  [Context update — 2026-09-28](current-session-2026-09-28.md).
- Current AI-agent R1-R3 lineage, restored graph-chat presentation, runtime
  diagnostics, and deployment status:
  [Context update — 2026-09-15](current-session-2026-09-15.md).
- Latest Rank-1 evaluator through R14, consolidated-schema, live named-volume,
  and Neo4j authentication findings:
  [Context update — 2026-09-14](current-session-2026-09-14.md).
- Evidence-RAG evaluator R6/R7 rollout and report-location troubleshooting:
  [Context update — 2026-09-10](current-session-2026-09-10.md), then
  [the September 14 update](current-session-2026-09-14.md), then
  [RAG and evaluation](rag-and-evaluation.md).
- Graph-chat runner or LangGraph workflow failures: compare the current snapshot's
  `langgraph_workflow/workflow.py` and `edges.py` as a pair, then consult the
  corrective transfer noted in the [transfer archive guide](../../output/transfers/README.md).
- Provider-neutral graph-chat or model-client failures: compare the live
  `backend/app/services/ai_model/ai_clients.py` and `backend/app/core/config.py`
  as a matched pair. The configured `Settings` object must expose every field
  read by the deployed AI client; an `.env` variable alone cannot create a
  missing Python settings attribute.
- Evidence memory-draft or mixed-DOCX classification failures: [Context update — 2026-09-08](current-session-2026-09-08.md), then the consolidated R5 entry in the [transfer archive guide](../../output/transfers/README.md).
- Earlier provider-config diagnosis: [Context update — 2026-09-03](current-session-2026-09-03.md).
- Original consolidation and snapshot provenance: [Context update — 2026-09-01](current-session-2026-09-01.md).

## Non-negotiable company safeguards

- Keep TLS verification enabled and never copy certificates, credentials, `.env` files, or lockfiles from an untrusted transfer.
- Never generate or copy Gemini-specific code to the company machine. Use only provider-neutral `AITextClient`/`AIEmbeddingClient`, the OpenAI-compatible client path, and `AI_*` settings. Before packaging or rebuilding, scan active company Python and dependency files for Gemini client names, `GEMINI_`, `google-genai`, and `langchain-google-genai`; historical raw notes and legacy data migrations are the only exceptions.
- Keep provider-neutral configuration aligned with the deployed AI client. In
  particular, the current OpenAI-compatible client requires `AI_MODEL_BASE_URL`,
  `AI_REQUEST_TIMEOUT_SECONDS`, `AI_MODEL_MAX_OUTPUT_TOKENS`, and
  `AI_VERIFIER_MAX_OUTPUT_TOKENS`, in addition to the model IDs and API key.
- Preserve named Postgres, Neo4j, and evidence-upload volumes. Do not use `-v`, volume pruning, `podman system reset`, or host-wide cleanup without explicit authority.
- For company backend/worker source changes, rebuild the shared backend image and explicitly recreate both consumers:

  ```powershell
  docker compose build --no-cache backend
  docker compose up -d --force-recreate --no-deps backend memory-worker
  ```

Details, including when a full-stack build is appropriate, are in the environment chapter and raw notes.
