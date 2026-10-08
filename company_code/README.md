# Company code snapshot — 2026-09-01

October 7 graph-chat workspace R2 candidate update: GraphWorkspace.tsx and
graph-workspace.css now stack the full-width graph above a full-width bounded
chat panel. Existing tabs, sessions, pinned input, tool details and graph
actions remain; Inspect properties scrolls to Inspector. The new narrow R2 ZIP
requires workspace R1 and its existing prerequisites. The unused R1 resizing
helper may remain in the company reference and live checkout. Local and
isolated company build/tests passed; browser verification used mocked APIs.
This is a preparation candidate, not a deployment confirmation.

October 6 graph-chat workspace R1 candidate update: twelve frontend files add
resizable graph/chat panels, pinned input, Chat/Inspector tabs, session dropdown,
collapsed tool details, responsive stacking and graph-listener reconnection
after navigation. The company reference also now retains the two documented
AI-agent R5 result/explanation helpers from their historical transfer; they are
prerequisites and excluded from the new narrow ZIP. The transfer is
`company_graph_chat_workspace_r1_2026-10-06.zip`, requiring AI-agent R1–R5,
their evidence-first/classification R5 baseline and graph-highlighting R1 or
equivalent merged behavior. Evidence-import R3 remains separate and its company
multi-source contracts are preserved. Isolated company frontend build and all
11 tests passed. This is source preparation, not confirmed live deployment.

October 6 evidence-import frontend R3 candidate update: the import panel now
uses compact paginated section summaries, a deduplicated systems overview,
one-section editing and additive bulk system assignment. Memory promotion is
collapsed below review. The company-specific multi-source draft/promotion
contracts, subject-system normalization and separate operation statuses are
preserved. Four production files are packaged in
`company_evidence_compact_review_ui_r3_2026-10-06.zip`; focused review-model
tests remain in this snapshot but are excluded from the ZIP. This additive
transfer requires evidence-import R1/R2, evidence-memory R1–R4 and
evidence-classification R5 (or verified equivalent behavior). The live company
checkout has not been accessed or deployed.

October 5 evidence-RAG R17 candidate update: the evaluator runner now reports
expected-phrase coverage for every rank, full passage text, the first rank with
all phrases, and separate retrieval/generation checks. It imports a new pure
diagnostics helper. Scoring and Rank-1 generation are unchanged; no re-ingestion
is required. The snapshot also retains updated regression tests and evaluator
documentation, which are excluded from the narrow R17 ZIP. The additive transfer
requires the existing R5-R16 baseline; live deployment is not confirmed.

September 29 evidence-RAG R15 candidate update: the snapshot now preserves
Rank-1-only document answer generation while measuring top-K source ranking,
uses reviewed standalone queries for conversational cases, and supports
parameterized document type, lifecycle, and source-date filters. A new private
runner works without pytest. The additive transfer is
`company_evidence_rag_topk_filters_r15_2026-09-29.zip`; live company deployment
has not been confirmed.

September 28 graph failure-highlighting R1 candidate update: the graph now
assigns the investigated failed system an explicit `down` visualization state,
renders it in strong red, and renders affected systems or possible upstream
root causes in amber. The source-only transfer is
`company_graph_failure_highlighting_r1_2026-09-28.zip`; live company deployment
has not been confirmed.

September 28 persistent-storage R2 candidate update: the exact external
Podman volume names remain unchanged, but fresh Neo4j initialization no longer
calls `neo4j-admin dbms set-initial-password`. That launcher was confirmed to
fail because rootless Podman hides the Java process command used by Neo4j's
bootloader. A one-time direct-server/Cypher-Shell bootstrap now initializes a
fresh volume, while the normal entrypoint refuses an uninitialized store with
an explicit instruction. The cumulative transfer is
`company_persistent_database_volumes_auth_r2_2026-09-28.zip`; deployment on
the live Coder machine is not yet confirmed.

September 15 AI-agent R3 candidate update: the tool-orchestration improvements
now preserve the exact established graph-chat presentation. The narrative
`answer` remains under the frontend's Summary label, structured `data` remains
under Results, and `aiExplanation` retains Impact Analysis Summary, Key
Observations, and Recommended Next Steps. `AI_AGENT` improves registered-tool
selection and evidence collection without redefining the final answer style.
The verifier can correct the summary or explanation independently. This is
source/test preparation only; no deployment was performed. The additive R3
transfer requires R1 and R2.

September 15 AI-agent R2 candidate update: successful investigations now use a
detailed operator-report contract with explicit Summary, graph/report/memory
evidence, Key Observations, Recommended Next Steps, and limitations. The
reasoning stage receives full recalled-memory objects and authoritative graph
data, the verifier checks material omissions, and graph samples expose up to
ten representative items. R2 also aligns the graph-chat route call with the
five-argument backend safety router and adds sanitized AI-agent response/failure
metadata logs. This is source/test preparation only; no company deployment has
been performed. The additive transfer requires R1 and is
`company_ai_agent_tool_orchestration_r2_2026-09-15.zip`.

September 14 AI-agent candidate update: the snapshot now contains a separate
OpenAI-compatible `AIAgentClient` configured through `AI_AGENT*`. LangGraph
uses that client for registered tool selection and an evidence-grounded draft,
then sends the draft to the existing main reasoning model and verifier. The
bounded pipeline permits 10 tool executions and 3 reasoning/verifier passes,
with the existing deterministic read-only graph path as a last safe fallback.
This is source/test preparation only; no company gateway call or deployment
has been confirmed. The matching transfer is
`company_ai_agent_tool_orchestration_r1_2026-09-14.zip`.

September 14 context update: the deployment candidate now pins the exact
external Postgres, Neo4j, Neo4j-log, and evidence-upload volume names, passes
one Compose-substituted Neo4j password to the database and both consumers, and
initializes that password only for a fresh Neo4j store. The active migration
directories contain only the two ordered `halfvec(2560)` consolidated schemas.
The user-reported live runtime confirmed the expected Postgres and Neo4j data
mounts, while the attached Neo4j store appeared fresh and required default
credential rotation. The former populated graph and final post-rotation
connectivity remain unconfirmed. See the
[September 14 handover](../docs/company-context/current-session-2026-09-14.md).

The latest evidence-RAG transfer lineage is R8-R14: P1-P3 precision controls,
Rank-1 document-only answer generation, compatibility repair, compact reports,
the live `evaluation_cases.json` path correction, and explicit top-level
Rank-1 source/score diagnostics. The snapshot contains the R14 evaluator
candidate, but R14 live deployment has not been confirmed. Compare it with the
live checkout before assuming the files match.

September 8 status: this base now includes targeted routing/parser/diagnostic
edits and a user-pasted live OpenAI-compatible
`backend/app/services/ai_model/ai_clients.py`. Its `AITextClient` uses the
company's OpenAI-compatible transport and requests JSON mode for graph planning
and evidence memory-draft notes/synthesis. This is a targeted source capture,
not proof that JSON mode is accepted by the gateway or that the live deployment
has been rebuilt. Read the
[session handover](../docs/company-context/current-session-2026-09-08.md).

The current consolidated transfer is
`company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip`.
It combines R4 routing/RAG-v1 with provider-neutral mixed-DOCX classification
hardening and the evidence-review UI. It is an overlay, not proof of live
deployment or gateway JSON-mode acceptance.

The snapshot evidence service now also applies the compatible draft hardening:
it requires 5–12 factual notes under 300 characters, retries with a
stage-specific JSON repair instruction, and reports whether the provider was
unavailable, unreadable, or schema-invalid. This is source context only, not
deployment confirmation.

The later `company_evidence_section_review_resilience_2026-09-07.zip` is also
an additive overlay, not part of this snapshot. It changes only mixed-DOCX
evidence review behavior and must be compared with the live checkout before
use.

This folder is a point-in-time, source-only mirror of the user-designated latest company code: the repository working tree on 2026-09-01.

It includes the current backend, frontend, Compose files, Dockerfiles, migrations, tests, and documentation. It intentionally excludes `.git`, `.codex`, `output`, dependency directories, caches, and `.env` files so no secrets or generated artifacts are copied.

Use this folder as the primary code reference when preparing a change for the company Coder machine. Before copying anything to that machine, compare the target file with its live version because this snapshot is not proof of what is currently deployed.

For the LangGraph graph-chat runner, retain the workflow and edge-mixin files as
a matched pair. The current snapshot has the required edge method; the dated
corrective transfer is only for a live checkout previously overlaid with the
incomplete historical workflow package.

The snapshot's `backend/app/core/config.py` is a stale provider configuration
reference for the live OpenAI-compatible AI client. Do not copy it blindly:
compare it with the live `backend/app/services/ai_model/ai_clients.py` and
ensure every settings attribute used by that client is defined before deploy.

Read [the company context guide](../docs/company-context/README.md) before applying changes. Historical, additive overlays are retained as ZIP files in `output/transfers/`; they are references, not automatic replacements for this snapshot.
