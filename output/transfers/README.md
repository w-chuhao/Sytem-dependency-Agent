# Historical transfer folders

## October 7 graph chat workspace R2 package

`company_graph_chat_workspace_r2_2026-10-07.zip` and its loose folder contain
only GraphWorkspace.tsx and graph-workspace.css as production files. This is
an additive R2 overlay requiring workspace R1 and its existing prerequisites,
not a cumulative package. It stacks the full-width graph above a full-width,
560px chat panel with pinned input, preserving tabs, sessions and graph actions.
Inspect properties scrolls to Inspector. Preflight checks R1 components at the
exact components/graph path as well as package hashes and provider-neutral
source. Stage outside the checkout; compare/copy FILES_TO_COPY.txt paths and
rebuild/recreate only frontend. No tests, backend, configuration, secrets,
dependencies or data are included. Preparation build/tests and mocked browser
checks passed; live deployment is unconfirmed.

## October 6 graph chat workspace R1 package

`company_graph_chat_workspace_r1_2026-10-06.zip` and its matching loose folder
contain a narrow additive frontend overlay: resizable graph/chat panels, pinned
input, Chat/Inspector tabs, saved-session dropdown, collapsed tool details and
responsive stacking. Node/edge inspection and down selection reconnect after
navigation. It requires AI-agent R1–R5, their existing evidence-classification
R5 baseline, and graph failure-highlighting R1 or verified equivalent merges.
Twelve production paths are listed in FILES_TO_COPY.txt; README, preflight and
manifest stay in staging outside the checkout. The evidence-import compact UI
R3 is a separate package. No tests, backend, secrets, dependencies, configuration
or data are included. Copy or merge the listed files, then rebuild/recreate only
frontend. Candidate build, 11 tests and preflight passed; live deployment is
unconfirmed.

## October 6 compact evidence-review UI R3 package

`company_evidence_compact_review_ui_r3_2026-10-06.zip` is a new transport ZIP
with a matching loose folder. It is a narrow additive evidence-import frontend
R3 overlay requiring evidence-import R1/R2, evidence-memory subject-systems
R1–R4, and evidence-classification R5 (or verified equivalent merged behavior).
Four production files provide compact paginated section summaries, a systems
overview, individual editing, bulk system assignment and collapsed memory
promotion below review. The company panel retains its multi-source memory
API contracts. FILES_TO_COPY.txt lists the only deployable paths; README,
SHA-256 manifest and read-only preflight remain staging artifacts. Tests,
backend code, configuration, secrets, data and generated bundles are excluded.
Stage outside the target checkout, compare and copy or merge individual files,
then rebuild/recreate only frontend. Live deployment is not confirmed.

## Extracted-only storage — October 5, 2026

At the user's request, all 53 ZIPs in this directory were removed after every
archive member was preserved and verified by SHA-256. Twenty archives needed
new extraction folders; twenty-nine already had matching extracted contents.
Four differed from their existing folders, so their original ZIP contents are
preserved separately in sibling folders ending `__zip_original`. Existing
folders and their additional or modified files were retained.

See [the extraction audit](archive-extraction-audit-2026-10-05.json) for each
historical ZIP name, archive hash, exact preserved folder, and member hashes.
ZIP names below are historical revision identifiers, not currently available
files. Open the corresponding extracted folder and its README. Where there is
a `__zip_original` folder, that folder represents the exact historical ZIP.
Historical unzip commands apply only if a transport ZIP is recreated.

For company handoff, transfer the folder to staging outside the target
checkout, compare its individual production paths, then follow its copy and
rebuild instructions. A ZIP can be created again from a selected folder when
needed for transport; it need not be retained here.

## Revision-series policy

For new company-targeted code, use the maintained
[transfer revision ledger](../../docs/company-context/transfer-revisions.md).
Each new change family starts at `R1` and later revisions increase sequentially.
Before creating a revision, read every prior R archive in that family and its
README; later archives are not automatically complete replacements. Record
whether a new revision is cumulative or additive here and in its archive README.
Legacy archive names remain historical and are not renamed retroactively.

Reviewing earlier R archives is mandatory compatibility work, but new transfer
ZIPs should contain only the newest change's necessary files by default. Add
older files only when the user explicitly requests a cumulative/full package or
when a documented tightly coupled dependency makes them necessary. State every
required earlier revision in the new archive README.

## October 5 AI-agent tool orchestration R5 package

`company_ai_agent_tool_orchestration_r5_2026-10-05.zip` is a narrow additive
overlay requiring AI-agent R1–R4 and the existing evidence-first R5 baseline.
It packages eight production files for concise answers, Overview/Systems/
Recommendations presentation, hidden browser verifier status, and confident
model route ownership. Company classifier retries and provider-neutral clients
are preserved. The loose folder includes FILES_TO_COPY.txt, file-first staging
instructions, SHA-256 manifest, and a standard-library preflight. Tests,
secrets, settings, private cases, reports, migrations, and data are excluded.
Deploy only the individual listed paths after comparing the live checkout.

## October 5 evidence-RAG answer-coverage R17 package

`company_evidence_rag_answer_coverage_r17_2026-10-05.zip` is a new transport ZIP
with a matching loose folder. It is additive, not cumulative, and requires the
existing evidence-first R5-R16 baseline. Two production files add per-rank
expected-phrase coverage, passage text, first-full-answer rank, and separate
retrieval/generation diagnostics without changing scoring or requiring
re-ingestion. Tests, private cases, reports, secrets and settings are excluded.
The folder contains FILES_TO_COPY.txt, SHA-256 manifest and read-only preflight.
Extract outside the target checkout, compare, then copy or merge only the listed
paths. Historical extracted-only storage remains unchanged.

## September 30 evidence-RAG evaluator R16 package

`company_evidence_rag_evaluator_only_r16_2026-09-30.zip` is the historical
evaluator-only R16 transfer. It is additive and requires R5–R15 already in the
company checkout. It includes only the R15 evaluator modules and the matching
pytest entrypoint expressly requested for this test, plus file-first handoff,
manifest, and preflight. It is not a substitute for R15 retrieval, filters,
service, API, or repository files; it contains no private cases or reports.

## September 28 graph failure-highlighting R1 package

`company_graph_failure_highlighting_r1_2026-09-28.zip` is the first and current
revision in the graph failure-highlighting family. This narrow frontend-only
overlay gives the investigated failed system an explicit `down` state rendered
in strong red and changes affected systems and possible root causes to amber.
It has no earlier revision prerequisites and leaves graph queries, stable IDs,
API contracts, backend code, configuration, and data unchanged. The ZIP
contains three production frontend files plus README, manifest, and preflight;
focused tests remain in the main repository and are intentionally excluded.

## September 7 graph-chat packages

Read [the session handover](../../docs/company-context/current-session-2026-09-07.md)
before using these. The live investigation still failed JSON parsing after
successful graph tools; none of these archives proves that issue resolved.

- `company_ai_led_graph_routing_2026-09-07.zip`: base company routing change;
  eight source/test files, AI routing and four total outer attempts.
- `company_graph_json_parser_fix_2026-09-07.zip`: subsequent parser/test overlay.
- `company_ai_agent_safe_diagnostics_fix_2026-09-07.zip`, its `r2`, and its
  `r3` revisions: successive parser/diagnostics/test overlays. r2 adds container
  import compatibility; r3 attempts offline fixture corrections. r3 supersedes
  those diagnostics revisions but is not a replacement for the base routing
  package. No successful full r3 test run was reported; the handover records
  a remaining stale automatic-memory expectation.

The latest proposed `AITextClient.generate_text` JSON-mode replacement was
provided as a manual live-client edit, not in any ZIP. The September 8 company
snapshot records that candidate and applies JSON mode to evidence memory-draft
notes and synthesis. Do not overwrite the live client/configuration from the
snapshot. The user requested no additional Python test files for the continuing
runtime fix. Retain existing archives unchanged as historical records.

## September 7 evidence-review package

`company_evidence_section_review_resilience_2026-09-07.zip` is an additive
three-file backend/frontend overlay for mixed-DOCX evidence review. It keeps
sections editable when the AI category suggestion is malformed, incomplete, or
the model call fails; it replaces the misleading zero-confidence display with
a neutral unavailable-suggestion message and adds a collapsed 360-character
extracted preview. It does not require JSON-mode support and does not contain
an AI client, configuration, migration, test, or volume change. Compare its
three files against the live checkout, then rebuild `backend` and `frontend`
and recreate `backend`, `memory-worker`, and `frontend` as documented in its
README. This package does not prove the live deployment has been updated.

## September 8 consolidated R5 package

`company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip`
is the current consolidated overlay for R4's evidence-first routing and
document-profile RAG-v1 changes plus resilient mixed-DOCX section
classification. It supersedes R4 for deployments that need both surfaces. It
adds the provider-neutral AI client, evidence service, evidence review panel,
and CSS, and has a preflight that validates those source contracts before a
backend/frontend rebuild. It remains an overlay, not a complete repository or
proof of gateway JSON-mode support.

## September 9 evidence-RAG evaluation R6 package

`company_evidence_rag_evaluation_scope_default_system_report_r6_2026-09-09.zip`
is an additive R6 package requiring R5. It adds a placeholder-only evaluation
dataset, defaults the benchmark to `default-team` without requiring a dataset
`scopeId`, and records/prints `returnedSystemIds` from unfiltered retrieval.
It deliberately excludes the filled `evaluation_cases.json`, uploaded evidence,
and all secrets. Its placeholder sample is named `evaluation_cases.sample.json.txt`
inside the ZIP for transfer-gateway compatibility and must be renamed after
extraction. Its pytest file is included because the user explicitly
requested the updated no-scope test runner; do not replace a newer live test
without merging it first.

## September 10 evidence-RAG optional source assertion R7 package

`company_evidence_rag_optional_source_assertion_r7_2026-09-10.zip` is an
additive R7 package requiring R5 and R6. It lets positive evaluation cases
start with an empty `expectedSourceIds` list, reports retrieved source/system
IDs for review, and excludes those discovery cases from source recall until a
reviewer records the expected source. It intentionally excludes all filled
evaluation cases and uploaded evidence. The tightly coupled pytest runner is
included because it computes the corrected source-recall metric and console
status.

## September 10 evidence-RAG precision R8 package

`company_evidence_rag_precision_p1_p3_r8_2026-09-10.zip` is an additive R8
package requiring R5, R6, and R7. It excludes header-only and non-profile
document-profile chunks from ordinary retrieval, rejects low semantic-only
noise, uses focused-first evidence searches with one bounded empty-result
fallback, limits automatic agent evidence to three chunks, and adds ranking
diagnostics to evaluation results. It contains four Python files, a README,
and a preflight script; it intentionally excludes tests, migrations, data,
`.env`, credentials, certificates, and volumes.

## September 8 evidence-status UI package

`company_evidence_separate_ingestion_summary_status_r1_2026-09-08.zip` is a
frontend-only overlay for the evidence import panel. It separates evidence
ingestion status/error messages from AI draft and memory-promotion status/error
messages, placing each beside its relevant controls. It includes the current
R5-compatible panel file and should be applied after R5 or merged with newer
live panel changes. It requires only a frontend rebuild and does not change
backend services, provider settings, or volumes.

`company_evidence_r5_frontend_status_placement_r2_2026-09-08.zip` supersedes
that standalone status package. It contains the hook, R5-compatible panel, and
the companion R5 CSS together, preventing an incomplete frontend overwrite.

## September 8 evidence memory subject-systems R1 package

`company_evidence_memory_subject_systems_r1_2026-09-08.zip` is the current
additive R1 package for mixed-DOCX reuse and long-term-memory subject-system
assignment. It incorporates the R2 evidence-import frontend files and requires
the existing R5 evidence-classification overlay; it does not replace the AI
client or provider configuration. The package restores the mixed reuse payload,
adds `child_sources` to the repository, and lets reviewers verify or add the
subject systems sent with memory promotion. Run its preflight, then rebuild and
recreate backend, memory-worker, and frontend without replacing `.env` or
named volumes.

## September 9 evidence memory summary-system IDs R2 package

`company_evidence_memory_summary_system_ids_r2_2026-09-09.zip` is the current
additive R2 package in the evidence-memory subject-systems family. It requires
R1 and the existing R5 classification overlay. It passes each confirmed source
association to the editable AI memory-draft prompt, prevents generating a
draft before confirmation, keeps the promotion-system selector synchronized,
and detects both a system's stable ID and display name in uploaded evidence.
It contains only the evidence service, import panel, focused tests, and a
preflight script; it does not alter model configuration, `.env`, certificates,
TLS, migrations, or named volumes.

## September 9 evidence multi-source memory draft R3 package

`company_evidence_multi_source_memory_draft_r3_2026-09-09.zip` is the current
additive R3 package in the evidence-memory subject-systems and mixed-source
reuse family. It requires R1, R2, and the existing R5 classification overlay.
For a mixed document, it shows every detected child evidence source and selects
all of them by default. Reviewers can exclude irrelevant children before one
category-aware draft is generated; promotion retains the selected sources as
evidence references and unions their confirmed system IDs. The ZIP contains
only the current production overlay, README, and preflight script. Its focused
test remains available in the company snapshot but is deliberately excluded
from the ZIP under the transfer package-scope rule.

## September 9 evidence multi-source TypeScript R4 package

`company_evidence_multi_source_memory_types_r4_2026-09-09.zip` is the current
additive R4 frontend correction in this family. It requires R1–R3 and the R5
classification overlay. It converts untyped API values to string-only system-ID
arrays before React state updates, resolving the `unknown[]` TypeScript error
without accepting malformed IDs.

This folder retains dated ZIP archives for the separate company/Linux Coder machine. They are historical overlays and supporting artifacts, not the primary source of truth.

`company_evidence_rag_evaluation_visibility_r9_2026-09-10.zip` is the
additive R9 evaluator visibility extension. It requires R5–R8 in the
evidence-first routing and document-profile RAG family. Its private benchmark
report preserves exactly what was retrieved, while the report makes clear that
the retrieval-only runner does not generate a final assistant answer.

`company_evidence_rag_top1_document_answer_r10_2026-09-10.zip` is the
additive R10 replacement for that retrieval-only evaluator. It retrieves just
Rank 1, produces a configured-model answer from that chunk alone, and excludes
graph/dependency and memory tools from the comparison.

`company_evidence_rag_evaluation_compatibility_r11_2026-09-10.zip` is the
additive R11 repair for R10 in the company container. It fixes the `/app/app`
fixture-path error and the temporary missing-`answer_generator` API mismatch.

`company_evidence_rag_compact_rank1_report_r12_2026-09-14.zip` is the additive
R12 evaluator presentation update requiring R5–R11. It keeps retrieval,
generation, and scoring unchanged while reducing each saved/printed case to
the expected answer, one Rank-1 chunk and source, its scores, and the generated
answer.

`company_evidence_rag_live_cases_path_r13_2026-09-14.zip` is the additive R13
case-file correction requiring R5–R12. The contract test validates the private
`evaluation_cases.json` and no longer requires the optional sample fixture.

`company_evidence_rag_explicit_rank1_diagnostics_r14_2026-09-14.zip` is the
additive R14 report-visibility update requiring R5–R13. Every compact case
explicitly reports its returned source ID and semantic, lexical, and hybrid
scores at the top level; no-result cases retain those fields as null values.
Retrieval, generation, and pass/fail behavior are unchanged. The archive is
prepared; deployment to the live company checkout has not been confirmed.

`company_evidence_rag_topk_filters_r15_2026-09-29.zip` is the additive R15
retrieval-evaluation extension requiring R5–R14. It preserves Rank-1-only
answer generation and strict Rank-1 pass/fail while adding reviewed standalone
retrieval queries, parameterized document type/lifecycle/source-date filters,
Recall@1/3/5, mean reciprocal rank, compact top-K diagnostics, and a
pytest-independent private runner. It contains only production/evaluator
files, README, manifest, and preflight; tests and private evaluation data are
excluded. Its `FILES_TO_COPY.txt` and README now use a file-first deployment:
stage the transfer outside the checkout, compare each listed path, then copy or
merge only those files into the live repository. The ZIP itself never belongs
inside the target checkout.

`company_qwen3_consolidated_schema_2560_r1_2026-09-14.zip` is the independent
R1 fresh-database bootstrap for company Postgres. It provides two ordered,
transactional schemas for session/long-term memory and evidence, already using
`halfvec(2560)`. Check that Postgres is attached to the intended named volume
before applying it; a workspace restart may attach a new empty Compose volume
without deleting the old populated one.

`company_persistent_database_volumes_auth_r1_2026-09-14.zip` is the
superseded R1 company deployment hardening package. Its exact external-volume
pinning remains valid, but its fresh-Neo4j password path calls an admin launcher
that cannot discover Java under the confirmed rootless Podman environment.
Do not use R1 to initialize a fresh Neo4j volume.

`company_persistent_database_volumes_auth_r2_2026-09-28.zip` is the current
cumulative replacement for that family. It retains the four exact external
volume names and direct-Java Neo4j runtime, adds durable-graphroot and volume
preparation for a new machine, and bootstraps fresh Neo4j authentication once
through interactive Cypher Shell instead of the failing `neo4j-admin` path.
It includes the matched company Nexus Dockerfile and direct shell wrapper plus
preflight and full deployment instructions. It contains no secrets, `.env`
files, database contents, migrations, tests, or application code.

`company_ai_agent_tool_orchestration_r1_2026-09-14.zip` is the independent,
additive R1 backend overlay for the AI agent tool-orchestration family. It uses
the company OpenAI Python SDK boundary for a separately configured `AI_AGENT`,
keeps the main model as the tool-free answer writer, and always sends normal
pipeline answers to the verifier. It includes the matched LangGraph workflow,
nodes, and edges; provider-neutral client/configuration files; trace and
verification helpers; a placeholder-only `.env.example`; README, manifest,
and preflight. It contains no tests, secrets, certificates, migrations, data,
or volume changes. The live `.env` must be merged, never replaced. Later
user-reported logs show that an R1-style `AI_AGENT` stage reached the live
backend, but they do not confirm that the complete R1 archive was applied as a
matched set.

`company_ai_agent_tool_orchestration_r2_2026-09-15.zip` is the additive R2
reporting and routing-compatibility overlay for that family. It requires R1
and the current R5 routing baseline. It restores detailed operator answers,
passes full recalled-memory and authoritative graph data to the tool-free
reasoning model, expands representative graph evidence to ten items, verifies
material completeness, and logs AI-agent response/failure metadata without
printing answer content or tool arguments. It also supplies the matched
five-argument service/router contract that retains backend safety overrides.
It contains no tests, `.env`, settings, secrets, certificates, migrations,
data, or deployment changes.

`company_ai_agent_tool_orchestration_r3_2026-09-15.zip` is the narrow
additive presentation-compatibility overlay for the same family. It requires
R1 and R2. It keeps AI_AGENT as the improved registered-tool selector and
evidence-brief author while restoring the exact established UI roles:
`answer` under Summary, structured `data` under Results, and `aiExplanation`
with Impact Analysis Summary, Key Observations, and Recommended Next Steps.
The verifier can revise the summary or explanation independently. It contains
only four production files plus README, manifest, and preflight; no tests,
configuration, `.env`, secrets, certificates, migrations, frontend files,
data, or deployment changes.

`company_ai_agent_tool_orchestration_r4_2026-09-30.zip` is the current narrow
additive answer-adaptivity overlay. It requires R1–R3. Simple chat and agent
questions can receive concise answers, while complex investigations retain
detailed reports. Recommended Next Steps may conditionally reuse a previously
successful fix when supported by retrieved history. The ZIP is transport only:
stage it outside the company checkout, compare live files, then copy or merge
only the three production paths in `FILES_TO_COPY.txt`. It includes README,
manifest, and preflight, but no tests, `.env`, settings, secrets, certificates,
migrations, frontend files, data, or deployment changes.

Before using an archive:

1. Read [the company context guide](../../docs/company-context/README.md).
2. Compare its dated files with [the current company code snapshot](../../company_code/README.md) and with the live company checkout.
3. Apply only the newer, missing changes that are compatible with the company provider-neutral setup.
4. Never replace `.env`, certificates, credentials, named volumes, or a complete company AI client/configuration directory from a transfer.

The extracted folders that exactly duplicate a ZIP can be removed after verification; the ZIP archive remains as the portable source record. Non-duplicate folders stay until they are independently reconciled.

`company_evidence_rag_actual_cases_2026-09-01.zip` is the current additive overlay for the evidence-RAG evaluation harness. It removes the obsolete template-file test, normalizes whitespace in answer-span comparisons, and deliberately excludes the company-local `evaluation_cases.json`.

`company_langgraph_workflow_edge_fix_2026-09-01.zip` corrects an incomplete historical provider-neutral overlay that supplied the LangGraph workflow but omitted its companion edge mixin. Apply it when graph chat reports that `LangGraphInvestigationAgentRunner` lacks `_should_start_with_evidence`.

Do not reuse `company_provider_neutral_ai_cleanup_2026-09-01.zip` as a
standalone graph-chat overlay: its `workflow.py` is incomplete without a
matching `edges.py`. The corrective archive contains only the current
`edges.py`, plus instructions and a manifest; it must be applied as that one
file, followed by the documented backend and worker recreation.

`company_qwen3_embedding_4b_2560_2026-09-03.zip` is the additive embedding
storage migration. It requires pgvector 0.7.0 or newer, replaces the three
retrieval columns with `halfvec(2560)`, preserves text and identifiers, clears
only derived vectors, and provides a resumable re-embedding script. It does
not include `.env`; set the live Qwen model and dimension there before running
the script.

Do not use the `config.py` included in the Qwen embedding archive as a
standalone provider configuration replacement. The 2026-09-03 live graph-chat
diagnosis showed that the company OpenAI-compatible `AITextClient` requires
settings absent from that stale snapshot shape, including model base URL,
request timeout, and main/verifier output-token limits. Reconcile
`ai_clients.py` and `config.py` as a matched pair from the live company
checkout, while preserving its `.env`, credentials, and TLS settings.
