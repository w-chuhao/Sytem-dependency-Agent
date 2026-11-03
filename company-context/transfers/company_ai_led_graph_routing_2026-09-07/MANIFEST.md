# Manifest

This archive is a targeted source overlay, not a full repository replacement.

## Files

- `backend/app/services/ai_agent/constants.py`
  - SHA-256: `b6acfadb9428efb1dd53e35fd964444ac6fff93e18b986bed4ca589ba08ba4a7`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
  - SHA-256: `644cf509ba5b2aad5aaf6a3d19593d2292b459d65cbbb0f531d4dcb9683c9d62`
- `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
  - SHA-256: `1de1770269ef63e6245999130423fd9f1870bd83a6b21fd616cc118c31453ed5`
- `backend/app/services/ai_agent/workflow_state.py`
  - SHA-256: `a62fd061a44e02501a8d3e9c34a9299751eea9d426391a6515627269f6dcee53`
- `backend/app/services/graph_chat/intent_routing.py`
  - SHA-256: `aaa21ed86d6dc6a6f9b5313c340653ce37b494693ff968a964bf0b4814f0a2b3`
- `backend/app/services/graph_chat/chat_service/routing.py`
  - SHA-256: `852c78a287893a6ed8947cb586c1b9f68200cd91c6efbf3503f0715bdf866406`
- `backend/app/services/graph_chat/chat_service/service.py`
  - SHA-256: `c7bd53230442ef3475bea7d58ee15447a4241487d202609a21e3e0dab8b46e3b`
- `backend/tests/test_graph_chat_service.py`
  - SHA-256: `4748e368e0c1f783c7fcc6cb924cf5b0967116e8309b6180ca3cbb99a259f830`
- `README.md`
- `MANIFEST.md`

## Deliberate exclusions

- `.env`, credentials, certificates, TLS and provider configuration
- dependencies, lockfiles, caches, and generated artifacts
- Docker and Compose definitions, migrations, database data, evidence uploads,
  and named volumes
- unrelated working-tree changes

The existing `langgraph_workflow/edges.py` is deliberately excluded: its
current snapshot copy has the same SHA-256 as the dated 2026-09-01 corrective
transfer. Retain the live compatible edge mixin when applying this overlay.
