# Best-known company consolidation — 2026-09-07

This folder is a safe merge base created from `company_code/` and reconciled
against all 18 archives in `output/transfers/`. It is intended to be overlaid
onto the actual company checkout, not deployed on its own without first
preserving the live provider configuration listed below.

## Source and precedence

1. `company_code/` is the full baseline. It contains the latest compatible
   application source available in this workspace.
2. Transfer archives were compared file-by-file using SHA-256 after normalising
   their paths. The final `company_ai_agent_safe_diagnostics_fix_r3_2026-09-07`
   archive matches this baseline for every included source file.
3. Older archives were not blindly layered over the baseline: they contain
   earlier versions of the same orchestration, evidence, graph, and UI files.
   Their different hashes therefore represent superseded logic, not missing
   changes.

## Deliberately excluded live files

The actual company deployment uses a provider-neutral OpenAI-compatible
`ai_clients.py` (observed using DeepSeek as the main model and Qwen as the
verifier). The snapshot copy is a stale Gemini-oriented implementation, so
these files are intentionally absent from this folder and must be retained from
the live checkout before applying the overlay:

- `backend/app/services/ai_model/ai_clients.py`
- `backend/app/core/config.py`
- every `.env` or `.env.*` file
- `backend/evaluation_cases.json` (it can contain active evidence/source IDs)

No credentials, local dependency directories, build output, Git metadata, or
company evaluation data were copied.

## Transfer reconciliation

| Transfer | Created | Result |
| --- | --- | --- |
| `system-dependency-multi-hub-graph-overview-2026-08-14.zip` | 2026-08-14 | Historical UI overlay; baseline has newer divergent UI files. |
| `company_blended_evidence_graph_upgrade_2026-08-26.zip` | 2026-08-26 | Superseded evidence/graph implementation. |
| `company_evidence_ui_status_fix_2026-08-26.zip` | 2026-08-26 | Already represented exactly in baseline. |
| `company_automatic_impact_evidence_retrieval_2026-08-26.zip` | 2026-08-26 | Superseded by later evidence and agent work. |
| `company_ai_document_first_safe_operational_read_2026-08-27.zip` | 2026-08-27 | Older workflow reference; not overlaid onto AI-led routing. |
| `company_advisory_recall_verifier_2026-08-31.zip` | 2026-08-31 | Patch/advisory only; its code overlay is considered below. |
| `company_advisory_recall_verifier_code_overlay_2026-08-31.zip` | 2026-08-31 | Baseline contains the latest compatible verifier files. |
| `company_historical_memory_verifier_code_overlay_2026-08-31.zip` | 2026-09-01 | Baseline contains later compatible memory-verifier files. |
| `company_provider_neutral_ai_cleanup_2026-09-01.zip` | 2026-09-01 | Historical; do not replace current workflow or live client/config. |
| `evidence_rag_evaluation_overlay_2026-08-31.zip` | 2026-09-01 | Superseded by actual-cases overlay; no template reintroduced. |
| `company_evidence_rag_actual_cases_2026-09-01.zip` | 2026-09-01 | Already represented exactly in baseline. |
| `company_langgraph_workflow_edge_fix_2026-09-01.zip` | 2026-09-01 | Already represented exactly in baseline. |
| `company_qwen3_embedding_4b_2560_2026-09-03.zip` | 2026-09-03 | Already represented exactly in baseline. |
| `company_ai_led_graph_routing_2026-09-07.zip` | 2026-09-07 | Earlier AI-led routing revision; baseline includes later diagnostics revision. |
| `company_graph_json_parser_fix_2026-09-07.zip` | 2026-09-07 | Earlier parser revision; baseline includes later diagnostics revision. |
| `company_ai_agent_safe_diagnostics_fix_2026-09-07.zip` | 2026-09-07 | Earlier diagnostics revision; baseline includes r3. |
| `company_ai_agent_safe_diagnostics_fix_r2_2026-09-07.zip` | 2026-09-07 | Earlier diagnostics revision; baseline includes r3. |
| `company_ai_agent_safe_diagnostics_fix_r3_2026-09-07.zip` | 2026-09-07 | Exact source match; this is the newest reconciled application change. |

## Known limitation

This workspace has a company-code snapshot, not an exported live checkout.
Accordingly, this folder is the most current *verifiable* consolidation here,
but cannot prove byte-for-byte parity with files that only exist on the company
machine. To create an exact full checkout, export the live source tree (with
secrets removed) and reconcile its `ai_clients.py` and `config.py` with this
overlay before deployment.
