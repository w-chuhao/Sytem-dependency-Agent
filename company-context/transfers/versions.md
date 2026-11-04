# Company transfer versions

## Storage and status policy

`../company_code/` holds the latest reconciled company source. This file records
revision families, prerequisites, changed-file scope and verification. `transfers/`
is temporary delivery space, not a source archive. No baseline Git commit was
created or recorded during this migration; earlier exact source revisions are
not reproducible from the latest snapshot alone. Future entries should record
an existing verified Git commit/tag when available; never invent one or commit
unrelated work automatically.

Old transport copies were retired on November 3 after checking the reconciled
snapshot. Historical source may be superseded rather than byte-identical to the
latest candidate. Original package READMEs, inventories and hashes are retained
as [metadata](../archive/maintenance/transfer-retirement-2026-11-03.json).
Unique diagnostic kits/tools are in [archive/diagnostics/](../archive/diagnostics/README.md).

Track **prepared**, **sent** and **confirmed deployed** independently. Existing
records below retain their original reported runtime evidence; delivery and
exact deployment of these packages remain unknown unless explicitly recorded.
Removing a package does not mean it was sent or deployed.

## Delivery tracking and retained copies

Policy updated November 3: continue R numbering within each existing family.
Retain one verified ZIP of the latest **confirmed-sent** revision per family;
keep newer pending packages separately until sent, cancelled or explicitly
superseded. Retire older sent ZIPs and duplicate staging only after the newer
sent copy is verified and metadata recorded. Historical revision records remain.
An additive ZIP is not a full deployed-source backup.

The table below is the delivery view of this same ledger. Unknown means delivery
was not established; it does not mean definitely unsent. Confirmed-sent dates and
deployment evidence must be recorded independently. Existing source changes and
handbook edits have not been sent merely because they exist in this workspace.

| Family | Latest recorded candidate | Latest confirmed sent / date | Delivery status | Retained latest-sent ZIP |
| --- | --- | --- | --- | --- |
| Evidence/document retrieval | R33 (V5), prepared November 4 | R32 likely; user report November 3, exact send date unknown | R33 prepared, sending not confirmed; R32 remains tentative | R32 ZIP retired; pending R33: `company_evidence_v5_conversational_r33_2026-11-04.zip` |
| Evaluator | R28 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Chat continuity | R3 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| AI-agent orchestration | R6 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Docling integration | R11 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Graph workspace | R4 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Dependency reachability | R1 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| CSV preview pagination | R1 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Session JSON | R1 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Persistent volumes/Neo4j auth | R2 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Handover/environment examples | R2 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Standalone Docling smoke | R2 | Unknown | Historical delivery unverified | Not established; old production artifacts retired |
| Workflow / OpenCode export | Accepted final skill-only export; R1/R2 history retained | Final `workflow-opencode.zip`; user report November 3, exact send date unknown | User-reported sent; installation unverified | `workflow-opencode.zip` |

User update on November 3 identifies workflow OpenCode and evidence retrieval
V4 as the important latest deliveries. The workflow export is recorded as
user-reported sent. V4 maps to evidence **R32**; the user said "I think", so
R32 sending remains tentative rather than conclusively confirmed. Neither
report establishes successful installation, rebuild or feature acceptance.

The retained `workflow-opencode.zip` passed ZIP CRC verification. SHA-256:
`e15220e51c7bc0b4fccaa6ceef242c869404bb0e80292f4dd841c5147cfdcacd`.
The existing `company-code-context-skill-only.zip` is superseded/wrong-scope,
not the accepted workflow delivery; no new sending is inferred for it.
R32's original ZIP was already retired. Its implementation is retained in the
company snapshot; no replacement historical ZIP was fabricated.

Evidence **R33** was prepared November 4 as recorded below; the next evidence-family
code revision is **R34**. "V4" and "V5" are feature labels, not R numbers. The workflow family already recorded
R1/R2 scope corrections; its next new numbered revision is **R3**, referencing
the accepted final skill-only export as its baseline. This status update
creates no new revision or package.

## Evidence R33: V5 conversational retrieval — November 4, 2026

<a id="company_evidence_v5_conversational_r33_2026-11-04"></a>

- Narrow additive, non-cumulative overlay over R32. Requires evidence R5–R19,
  R22 (incorporating R20/R21), R23/R24, R29/R30/R31/R32; AI-agent R1–R6;
  Docling R9/R10; and chat-continuity R1/R3, or verified equivalent merged
  behavior. R25–R28 evaluator is retained separately; superseded chat R2 is not
  required. These prerequisites are not bundled installations.
- Purpose: bounded follow-up retrieval context with original/derived query
  traceability; structured answered/missing parts and source failures;
  provenance validation and at most two guarded missing-evidence lookups.
  Preserves company JSON parsing, diagnostics, semantic session-context
  selection, model assignments, current graph authority and existing budgets.
- Exact production paths (all under `backend/app/services/`):
  `ai_agent/conversation_retrieval.py`, `ai_agent/evidence_sufficiency.py`,
  `ai_agent/constants.py`, `ai_agent/workflow_state.py`,
  `ai_agent/langgraph_workflow/nodes.py`,
  `ai_agent/langgraph_workflow/workflow.py`, `graph/graph_chat_support.py`.
  Five replacements retain their required earlier baseline behavior; two new
  modules supply V5. No unrelated earlier paths are carried forward.
- Reconciled into `company-context/company_code/` from its November 3 candidate
  by merging only the local V5 delta. Snapshot tests and focused docs are also
  synchronized; no provider client, configuration, schema or dependency change.
  Existing verified Git commit/tag for this R33 candidate: not recorded.
- Company verification: 156 offline tests passed across conversational retrieval,
  AI pipeline, shared knowledge, memory coordinator, graph chat, semantic context
  selection and V4 retrieval. Seven Python files parsed; company active-source
  provider scan clean. Tests remain in the snapshot, outside the ZIP. Earlier
  Windows-only graph-chat failures are not observed in this company-focused run.
- Artifact: [ZIP](company_evidence_v5_conversational_r33_2026-11-04.zip),
  [loose directory](company_evidence_v5_conversational_r33_2026-11-04/) and
  [README](company_evidence_v5_conversational_r33_2026-11-04/README.md).
  30,639 bytes; SHA-256
  `714d037f5371ef19579a5e8e9653521155c8ff2f8b7e2a5b73396905301fa486`.
  Eight members: seven production files plus README. CRC, exact inventory and
  snapshot/staging/member byte equality passed. No JSON members, tests, private
  settings, helper scripts, copy lists or checksum artifacts are shipped.
- Handoff: unzip locally outside checkouts; copy/paste individual files into
  remote NGINe Coder after live comparison/merge. Rebuild the shared backend
  image and recreate backend, memory-worker and evidence-worker individually.
  No frontend rebuild, migration, source refresh or search backfill is required.
- Status: prepared for the user's requested handoff; sending not confirmed.
  Deployment, live model/gateway acceptance and measured quality unverified.
  No live checkout, container, database, private configuration or volume changed.

On user confirmation, update the relevant row and revision record with the
revision/date, retained artifact and separate deployment evidence. Future
revision preparation updates the candidate/pending state without advancing sent.

## Workflow migration exports

Current accepted artifact: `workflow-opencode.zip`, containing only
`.opencode/skills/workflow/SKILL.md` and five references. Earlier R1/R2
company-code-context exports below were scope mistakes and are superseded as the
requested deliverable. The final OpenCode export omits agents/openai.yaml and
adapts explicit invocation wording. The user reported this final export sent
on November 3; exact sending date and Coder loading remain unverified.

The subsequent LOCAL company-code-context skill update changes future packaging
defaults only: explicitly select the requested skill, include destination files
only, and add README.md only for required commands/setup. No copy-list, checksum,
manifest or helper artifacts by default. Integrity/provenance checks stay local;
historical package requirements remain recorded. That update did not regenerate
the accepted workflow ZIP or change any application revision family.

<a id="company_workflow_opencode_r1_2026-11-03"></a>
### Company workflow for OpenCode R1 - November 3, 2026

- Purpose: user-requested full workflow/context migration. This is a standalone
  reference export of the currently reconciled snapshot, not an additive or
  cumulative production overlay and not an exact archive of earlier R revisions.
- Artifact: `company_workflow_opencode_r1_2026-11-03.zip` and matching loose folder.
  ZIP SHA-256 is recorded in the adjacent `.zip.sha256` sidecar; per-file hashes
  and exact transported paths are in its SHA256SUMS.txt and WORKFLOW_FILES.txt.
  The sidecar remains outside the ZIP to avoid a self-referential ledger hash.
- Scope: full `.codex/skills/company-code-context/` copied to
  `.opencode/skills/company-code-context/` and retained at its canonical path for
  guide links/re-export; `company-context/` including the
  source candidate/tests, current guides, version ledger and retained history;
  `handover/` and supporting `docs/`. Only the three maintained transfer guides
  are copied from transfers; nested packages, dependencies, caches, build output,
  private env/configuration files and key/certificate files are excluded.
- JSON transport names receive `.txt`; bytes remain identical. The bundled
  RESTORE_JSON.py verifies hashes and restores exact names in the reference
  workspace. Original local evidence is unchanged.
- Prerequisites: no earlier workflow export required. Earlier production-family
  requirements remain recorded in this ledger; exporting the snapshot does not
  establish their presence in the live checkout. Existing verified Git baseline:
  not recorded. Source provenance remains the November 3 reconciliation.
- Verification: 829 ZIP members passed CRC and staged-byte comparison; 822
  reference payload files matched their original sources after transport-name
  restoration. All 11 JSON filenames restored in a separate extracted workspace;
  repeat restoration, deliberate-tamper rejection and ZIP sidecar hash passed.
  No `.json` ZIP members; skill validation passed. No application
  code changes or new application test claims are made for this export.
- Deployment paths: none; FILES_TO_COPY.txt is empty. Preserve this as a separate
  workflow workspace and compare live source before later code changes.
- Status: superseded after the user clarified that only the workflow skill was
  requested. The full ZIP, matching loose folder and checksum were deleted on
  November 3 at the user's request. No sending or deployment was established.
- Initial replacement (superseded by workflow R2 below):
  `company-code-context-skill-only.zip`, formerly 12,445 bytes, contained only
  the four skill files under `.opencode/skills/company-code-context/`. It includes
  no company source snapshot, context archive or handover tree. Referenced company
  context must already exist in the destination project. ZIP CRC and all four
  source-byte comparisons passed; sending/OpenCode installation remain unverified.

<a id="company_workflow_opencode_r2_2026-11-03"></a>
### Company workflow for OpenCode R2 - November 3, 2026

- User clarification: extract locally, then copy/paste individual files or full
  contents into remote NGINe Coder. ZIP upload/remote unzip is unavailable.
- Complete skill-only replacement for the R1 skill-only artifact; no earlier
  workflow installation is required. Application revision families are unchanged.
- Artifact: `company-code-context-skill-only.zip` (updated in place). Exact copy
  paths are in FILES_TO_COPY.txt, and per-file hashes in SHA256SUMS.txt.
  Size: 12,742 bytes; ZIP SHA-256:
  `b8a5da9e6cb3f5e05f7e32b3f67abf88ba93975780d115f3234411b3be26284e`.
- Included skill files: `.opencode/skills/company-code-context/SKILL.md`,
  `agents/openai.yaml`, `references/workflow-export.md`, and
  `scripts/export_workflow.py` (the last three under that same skill directory).
  Root README.md, FILES_TO_COPY.txt and SHA256SUMS.txt stay on the local computer.
  No snapshot, history, handover, other skills or production code are bundled.
- The exporter now packages only this skill and its local installation notes;
  the superseded full-context exporter is no longer the default behavior.
- Preconditions: referenced company-context/ and handover/ must already be
  available in the remote project for context-dependent work. Report missing
  context; do not fabricate it or silently bundle another application tree.
- Prepared locally. No sending, remote copying, OpenCode discovery, deployment,
  rebuild, configuration or data changes established. Existing Git baseline:
  not recorded. No application tests required for skill/docs packaging changes.
- Verification passed: skill frontmatter validation; ZIP CRC; exact seven-member
  inventory (four skill files and three local instruction/inventory files);
  source-byte equality, copy-list scope and every member checksum. No `.json`
  ZIP members. Local verification does not establish Coder-side installation.

### New entry template

- Family/revision, date, purpose and additive/cumulative status.
- Exact changed production paths and required prior revisions.
- Snapshot synchronization and verification results; existing Git commit/tag
  when available, otherwise `not recorded`.
- Delivery: prepared/sent (with known date); deployment: confirmed/unverified.
- Artifact filename/hash while present; removal date after manual deletion.


## Current family selection

These are the reconciled local candidate versions, not a statement of live
installation. Full earlier R-series prerequisites and decisions are in the
[frozen family history](../archive/maintenance/transfer-history-before-retirement-2026-11-03.md).
Read the relevant family there before generating its next revision.

| Family | Current candidate | Prerequisites / selection |
| --- | --- | --- |
| Evidence/document retrieval | R33 | R32 and its evidence R5–R19, R22 (R20/R21), R23/R24, R29/R30/R31, AI-agent R1–R6 and Docling R9/R10 baseline; chat-continuity R1/R3. Retain evaluator R25–R28. |
| Evaluator | R28 | R25–R27 and evidence application baseline; separate from live answer acceptance |
| Chat continuity | R3 | R1 plus AI-agent R1–R6; R2 regex fallback superseded |
| AI-agent orchestration | R6 | R1–R5 and evidence/Docling baseline |
| Docling integration | R11 | Cumulative R9 plus PostgreSQL 18 correction R10; R11 operator layout |
| Graph workspace | R4 | R1/R2; replaces optional R3 CSS-only change |
| Dependency reachability | R1 | Independent existing company graph/driver baseline |
| CSV preview pagination | R1 | Existing editable CSV flow; independent family |
| Session JSON | R1 | Existing session repository/API |
| Persistent volumes/Neo4j auth | R2 | Cumulative replacement of R1 |
| Handover/environment examples | R2 | Cumulative within family; compatible Docling R9/R10; application refresh/backfill remain separate |
| Standalone Docling smoke | R2 | Diagnostic kit only; archived, not deployed application source |

Snapshot validation at retirement: 615 backend tests passed, 9 skipped; 25
frontend tests, typecheck/build and R32 preflight passed during reconciliation.
The 152 refreshed-path hashes matched before retirement. Live acceptance is
unverified. Retirement removes delivery copies; it does not install code.

## Historical package index

Package names below are historical metadata identifiers from the November 3
cleanup. Later pending deliveries are recorded above. For exact reviewed paths and original
package instructions/hashes, consult the linked retirement metadata. Earlier
source may be superseded and is not recoverable from hashes alone.

| Package record | Date | Local reconciliation | Delivery / deployment |
| --- | --- | --- | --- |
| <a id="system-dependency-multi-hub-graph-overview-2026-08-14"></a>`system-dependency-multi-hub-graph-overview-2026-08-14` | 2026-08-14 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_automatic_impact_evidence_retrieval_2026-08-26"></a>`company_automatic_impact_evidence_retrieval_2026-08-26` | 2026-08-26 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_blended_evidence_graph_upgrade_2026-08-26"></a>`company_blended_evidence_graph_upgrade_2026-08-26` | 2026-08-26 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_ui_status_fix_2026-08-26"></a>`company_evidence_ui_status_fix_2026-08-26` | 2026-08-26 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_ai_document_first_safe_operational_read_2026-08-27"></a>`company_ai_document_first_safe_operational_read_2026-08-27` | 2026-08-27 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_ai_document_first_safe_operational_read_2026-08-27__zip_original"></a>`company_ai_document_first_safe_operational_read_2026-08-27__zip_original` | 2026-08-27 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_advisory_recall_verifier_2026-08-31"></a>`company_advisory_recall_verifier_2026-08-31` | 2026-08-31 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_advisory_recall_verifier_code_overlay_2026-08-31"></a>`company_advisory_recall_verifier_code_overlay_2026-08-31` | 2026-08-31 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_historical_memory_verifier_code_overlay_2026-08-31"></a>`company_historical_memory_verifier_code_overlay_2026-08-31` | 2026-08-31 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="evidence_rag_evaluation_overlay_2026-08-31"></a>`evidence_rag_evaluation_overlay_2026-08-31` | 2026-08-31 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_rag_actual_cases_2026-09-01"></a>`company_evidence_rag_actual_cases_2026-09-01` | 2026-09-01 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_rag_actual_cases_2026-09-01__zip_original"></a>`company_evidence_rag_actual_cases_2026-09-01__zip_original` | 2026-09-01 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_langgraph_workflow_edge_fix_2026-09-01"></a>`company_langgraph_workflow_edge_fix_2026-09-01` | 2026-09-01 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_provider_neutral_ai_cleanup_2026-09-01"></a>`company_provider_neutral_ai_cleanup_2026-09-01` | 2026-09-01 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_qwen3_embedding_4b_2560_2026-09-03"></a>`company_qwen3_embedding_4b_2560_2026-09-03` | 2026-09-03 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_qwen3_embedding_4b_2560_2026-09-03__zip_original"></a>`company_qwen3_embedding_4b_2560_2026-09-03__zip_original` | 2026-09-03 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_ai_agent_safe_diagnostics_fix_2026-09-07"></a>`company_ai_agent_safe_diagnostics_fix_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_ai_agent_safe_diagnostics_fix_r2_2026-09-07"></a>`company_ai_agent_safe_diagnostics_fix_r2_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_ai_agent_safe_diagnostics_fix_r3_2026-09-07"></a>`company_ai_agent_safe_diagnostics_fix_r3_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_ai_led_graph_routing_2026-09-07"></a>`company_ai_led_graph_routing_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_document_profile_evidence_v1_2026-09-07"></a>`company_document_profile_evidence_v1_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_mixed_source_reuse_promotion_fix_2026-09-07"></a>`company_evidence_mixed_source_reuse_promotion_fix_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_section_review_resilience_2026-09-07"></a>`company_evidence_section_review_resilience_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_graph_json_parser_fix_2026-09-07"></a>`company_graph_json_parser_fix_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_guided_evidence_investigation_2026-09-07"></a>`company_guided_evidence_investigation_2026-09-07` | 2026-09-07 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_first_knowledge_lookup_2026-09-08"></a>`company_evidence_first_knowledge_lookup_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_first_knowledge_lookup_2026-09-08__zip_original"></a>`company_evidence_first_knowledge_lookup_2026-09-08__zip_original` | 2026-09-08 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_evidence_first_knowledge_lookup_provider_neutral_r2_2026-09-08"></a>`company_evidence_first_knowledge_lookup_provider_neutral_r2_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08"></a>`company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_first_knowledge_lookup_rag_v1_full_routing_provider_neutral_r4_2026-09-08"></a>`company_evidence_first_knowledge_lookup_rag_v1_full_routing_provider_neutral_r4_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_first_knowledge_lookup_rag_v1_provider_neutral_r3_2026-09-08"></a>`company_evidence_first_knowledge_lookup_rag_v1_provider_neutral_r3_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_memory_subject_systems_r1_2026-09-08"></a>`company_evidence_memory_subject_systems_r1_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_r5_frontend_status_placement_r2_2026-09-08"></a>`company_evidence_r5_frontend_status_placement_r2_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_separate_ingestion_summary_status_r1_2026-09-08"></a>`company_evidence_separate_ingestion_summary_status_r1_2026-09-08` | 2026-09-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_memory_summary_system_ids_r2_2026-09-09"></a>`company_evidence_memory_summary_system_ids_r2_2026-09-09` | 2026-09-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_multi_source_memory_draft_r3_2026-09-09"></a>`company_evidence_multi_source_memory_draft_r3_2026-09-09` | 2026-09-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_multi_source_memory_types_r4_2026-09-09"></a>`company_evidence_multi_source_memory_types_r4_2026-09-09` | 2026-09-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_evaluation_scope_default_system_report_r6_2026-09-09"></a>`company_evidence_rag_evaluation_scope_default_system_report_r6_2026-09-09` | 2026-09-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_evaluation_compatibility_r11_2026-09-10"></a>`company_evidence_rag_evaluation_compatibility_r11_2026-09-10` | 2026-09-10 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_evaluation_visibility_r9_2026-09-10"></a>`company_evidence_rag_evaluation_visibility_r9_2026-09-10` | 2026-09-10 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_optional_source_assertion_r7_2026-09-10"></a>`company_evidence_rag_optional_source_assertion_r7_2026-09-10` | 2026-09-10 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_precision_p1_p3_r8_2026-09-10"></a>`company_evidence_rag_precision_p1_p3_r8_2026-09-10` | 2026-09-10 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_top1_document_answer_r10_2026-09-10"></a>`company_evidence_rag_top1_document_answer_r10_2026-09-10` | 2026-09-10 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_ai_agent_tool_orchestration_r1_2026-09-14"></a>`company_ai_agent_tool_orchestration_r1_2026-09-14` | 2026-09-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_compact_rank1_report_r12_2026-09-14"></a>`company_evidence_rag_compact_rank1_report_r12_2026-09-14` | 2026-09-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_explicit_rank1_diagnostics_r14_2026-09-14"></a>`company_evidence_rag_explicit_rank1_diagnostics_r14_2026-09-14` | 2026-09-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_live_cases_path_r13_2026-09-14"></a>`company_evidence_rag_live_cases_path_r13_2026-09-14` | 2026-09-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_persistent_database_volumes_auth_r1_2026-09-14"></a>`company_persistent_database_volumes_auth_r1_2026-09-14` | 2026-09-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_qwen3_consolidated_schema_2560_r1_2026-09-14"></a>`company_qwen3_consolidated_schema_2560_r1_2026-09-14` | 2026-09-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_ai_agent_tool_orchestration_r2_2026-09-15"></a>`company_ai_agent_tool_orchestration_r2_2026-09-15` | 2026-09-15 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_ai_agent_tool_orchestration_r3_2026-09-15"></a>`company_ai_agent_tool_orchestration_r3_2026-09-15` | 2026-09-15 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_graph_failure_highlighting_r1_2026-09-28"></a>`company_graph_failure_highlighting_r1_2026-09-28` | 2026-09-28 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_persistent_database_volumes_auth_r2_2026-09-28"></a>`company_persistent_database_volumes_auth_r2_2026-09-28` | 2026-09-28 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_topk_filters_r15_2026-09-29"></a>`company_evidence_rag_topk_filters_r15_2026-09-29` | 2026-09-29 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_ai_agent_tool_orchestration_r4_2026-09-30"></a>`company_ai_agent_tool_orchestration_r4_2026-09-30` | 2026-09-30 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_evaluator_only_r16_2026-09-30"></a>`company_evidence_rag_evaluator_only_r16_2026-09-30` | 2026-09-30 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_ai_agent_tool_orchestration_r5_2026-10-05"></a>`company_ai_agent_tool_orchestration_r5_2026-10-05` | 2026-10-05 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_answer_coverage_r17_2026-10-05"></a>`company_evidence_rag_answer_coverage_r17_2026-10-05` | 2026-10-05 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_compact_review_ui_r3_2026-10-06"></a>`company_evidence_compact_review_ui_r3_2026-10-06` | 2026-10-06 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_graph_chat_workspace_r1_2026-10-06"></a>`company_graph_chat_workspace_r1_2026-10-06` | 2026-10-06 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_graph_chat_workspace_r2_2026-10-07"></a>`company_graph_chat_workspace_r2_2026-10-07` | 2026-10-07 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_primary_r1_2026-10-08"></a>`company_docling_primary_r1_2026-10-08` | 2026-10-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_python_r2_2026-10-08"></a>`company_docling_python_r2_2026-10-08` | 2026-10-08 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_temp_smoke_r1_2026-10-08"></a>`company_docling_temp_smoke_r1_2026-10-08` | 2026-10-08 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_docling_temp_smoke_r1_2026-10-08_txt"></a>`company_docling_temp_smoke_r1_2026-10-08_txt` | 2026-10-08 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_docling_temp_smoke_r2_2026-10-08_txt"></a>`company_docling_temp_smoke_r2_2026-10-08_txt` | 2026-10-08 | Baseline/history/diagnostic record | Not recorded / unverified |
| <a id="company_docling_full_latest_r9_2026-10-09"></a>`company_docling_full_latest_r9_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_retained_volumes_r8_2026-10-09"></a>`company_docling_retained_volumes_r8_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_sql_recovery_r7_2026-10-09"></a>`company_docling_sql_recovery_r7_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_temporary_full_r3_2026-10-09"></a>`company_docling_temporary_full_r3_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_temporary_full_r4_2026-10-09"></a>`company_docling_temporary_full_r4_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_temporary_full_r5_2026-10-09"></a>`company_docling_temporary_full_r5_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_temporary_full_r6_2026-10-09"></a>`company_docling_temporary_full_r6_2026-10-09` | 2026-10-09 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_postgres18_r10_2026-10-12"></a>`company_docling_postgres18_r10_2026-10-12` | 2026-10-12 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_precision_coverage_r18_2026-10-12"></a>`company_evidence_rag_precision_coverage_r18_2026-10-12` | 2026-10-12 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_session_json_serialization_r1_2026-10-12"></a>`company_session_json_serialization_r1_2026-10-12` | 2026-10-12 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_ai_agent_tool_orchestration_r6_2026-10-13"></a>`company_ai_agent_tool_orchestration_r6_2026-10-13` | 2026-10-13 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_retrieval_only_r19_2026-10-13"></a>`company_evidence_rag_retrieval_only_r19_2026-10-13` | 2026-10-13 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_opensearch_parent_chunks_r20_2026-10-14"></a>`company_evidence_opensearch_parent_chunks_r20_2026-10-14` | 2026-10-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_opensearch_runtime_r21_2026-10-14"></a>`company_evidence_opensearch_runtime_r21_2026-10-14` | 2026-10-14 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_opensearch_single_compose_r22_2026-10-16"></a>`company_evidence_opensearch_single_compose_r22_2026-10-16` | 2026-10-16 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_shared_knowledge_search_hotfix_r24_2026-10-19"></a>`company_shared_knowledge_search_hotfix_r24_2026-10-19` | 2026-10-19 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_shared_knowledge_search_r23_2026-10-19"></a>`company_shared_knowledge_search_r23_2026-10-19` | 2026-10-19 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_csv_import_preview_pagination_r1_2026-10-20"></a>`company_csv_import_preview_pagination_r1_2026-10-20` | 2026-10-20 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_answer_hit_r25_2026-10-20"></a>`company_evidence_rag_answer_hit_r25_2026-10-20` | 2026-10-20 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_handover_env_examples_r1_2026-10-20"></a>`company_handover_env_examples_r1_2026-10-20` | 2026-10-20 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_compact_report_r26_2026-10-21"></a>`company_evidence_rag_compact_report_r26_2026-10-21` | 2026-10-21 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_content_quality_r29_2026-10-22"></a>`company_evidence_content_quality_r29_2026-10-22` | 2026-10-22 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_ai_judge_r27_2026-10-22"></a>`company_evidence_rag_ai_judge_r27_2026-10-22` | 2026-10-22 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_compact_judge_r28_2026-10-22"></a>`company_evidence_rag_compact_judge_r28_2026-10-22` | 2026-10-22 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_rag_refresh_r30_2026-10-27"></a>`company_evidence_rag_refresh_r30_2026-10-27` | 2026-10-27 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_docling_operator_migrations_r11_2026-10-28"></a>`company_docling_operator_migrations_r11_2026-10-28` | 2026-10-28 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_graph_reachability_r1_2026-10-28"></a>`company_graph_reachability_r1_2026-10-28` | 2026-10-28 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_document_review_r31_2026-10-29"></a>`company_evidence_document_review_r31_2026-10-29` | 2026-10-29 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_chat_continuity_r1_2026-11-02"></a>`company_chat_continuity_r1_2026-11-02` | 2026-11-02 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_chat_continuity_r2_2026-11-02"></a>`company_chat_continuity_r2_2026-11-02` | 2026-11-02 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_chat_continuity_r3_2026-11-02"></a>`company_chat_continuity_r3_2026-11-02` | 2026-11-02 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_graph_chat_workspace_r3_2026-11-02"></a>`company_graph_chat_workspace_r3_2026-11-02` | 2026-11-02 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_graph_chat_workspace_r4_2026-11-02"></a>`company_graph_chat_workspace_r4_2026-11-02` | 2026-11-02 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_handover_env_examples_r2_2026-11-02"></a>`company_handover_env_examples_r2_2026-11-02` | 2026-11-02 | Incorporated or superseded in current candidate | Not recorded / unverified |
| <a id="company_evidence_v4_retrieval_r32_2026-11-03"></a>`company_evidence_v4_retrieval_r32_2026-11-03` | 2026-11-03 | Incorporated or superseded in current candidate | User recalls V4 as latest sent (November 3 report); tentative; deployment unverified |

## Retired loose helpers

<a id="company_docling_fresh_setup_r6_README.md"></a>

- `company_docling_fresh_setup_r6_README.md`: retired transport helper; current source is in the snapshot. Original transfer index and package inventories are retained in the retirement metadata.

<a id="company_docling_full_latest_r9_README.md"></a>

- `company_docling_full_latest_r9_README.md`: retired transport helper; current source is in the snapshot. Original transfer index and package inventories are retained in the retirement metadata.

<a id="company_docling_retained_volumes_r8_README.md"></a>

- `company_docling_retained_volumes_r8_README.md`: retired transport helper; current source is in the snapshot. Original transfer index and package inventories are retained in the retirement metadata.

<a id="multi-hub-graph-overview-transfer-README.md"></a>

- `multi-hub-graph-overview-transfer-README.md`: retired transport helper; current source is in the snapshot. Original transfer index and package inventories are retained in the retirement metadata.

