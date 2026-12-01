# Company source reference — V5 restored; V6 is a suggestion

## November 27: whole-document replacement plan

Handbook R12 synchronizes `handover/roadmap/document-versioning.md`, its new
`AGENTS.md`, and handbook/roadmap navigation. This is documentation only: no
replacement/version-retention implementation, migration, model call or cleanup.
The proposed history default is two previous versions with reference-protected
exceptions. Runtime baseline remains unchanged; live copying is unverified.

## November 19: reviewed learning and preview-only overviews

R44 removes document-to-memory promotion while retaining explicit temporary AI
overviews and company multi-source selection. New reusable learning needs two
independent incident cases, a conditional pattern needs three, or an undocumented
outcome needs an attributed concrete user statement. Backend admission and explicit
human source/novelty/case confirmations govern activation; passing evaluations stay
pending_review. Legacy rows remain stored but excluded from ordinary recall/indexing
until re-curated. Documents are searched independently, with at most two approved
memories per question and bounded conditional original-source access. Existing JSONB
and statuses are reused; no migration or provider/dependency change.

Authentication/authorization remains future-team implementation, now specified in
handover: company-approved identity, backend-derived user/team scope, permissions
across APIs/tools/jobs, review ownership, audits and cross-team tests. Browser IDs
still provide attribution, not trusted identity or permission.

Verified offline: 638 local backend tests passed (2 skipped); 732 company backend
tests passed (9 skipped); both frontend variants passed 26 tests, typecheck and
production build. Company frontend used an isolated local copy with installed local
dependencies. Live model semantics, private-registry/container parity and rollout
remain unverified. No private production logs/data or live model/database calls used.
[Transfer instructions](../transfers/company_evidence_reviewed_memory_r44_2026-11-19/README.md) list exact destinations and rebuild/acceptance steps.
The company snapshot is synchronized, preserving provider clients and semantic
session selection. Exact candidate uncommitted; no identifying commit/tag. Prepared,
not confirmed sent, copied or deployed. Prior R42/R43 artifacts remain unchanged.

## November 19: answer interpretation and historical-source labeling

R43 aligns the tool-agent brief, writer, fallback explainer and verifier on a
shared explanation contract. AI explanation interprets findings, consequences,
supported historical comparisons and specific uncertainty; citations remain,
while retrieval metadata stays out of ordinary prose. Incident-document history
does not depend on a separate long-term-memory result. The verifier is instructed
to reconcile both prose fields and preserve a correct Overview when revising an
erroneous explanation. The fallback recommendations-only instruction is removed.

Two runtime prompt files, three owning guides and the synthetic regression suite
are synchronized. **188 company tests passed** (local: 176). Scripted tests check
context delivery and correction plumbing, not live semantic compliance. Company
session/provider behavior, R42 limits, models, retrieval and memory writes remain.
[R43 transfer](../transfers/company_evidence_answer_explanation_r43_2026-11-19/README.md)
is additive to R42, which remains unchanged. Prepared; sending, live conflicts,
rebuild, deployment and model behavior remain unverified. No candidate commit/tag.

## November 19: bounded chat context assembly

The snapshot now includes the R42 context assembler and its agent, writer,
verifier and fallback integrations: exact byte caps, canonical evidence,
provenance/coverage markers, writer-to-verifier manifests and saved content-free
diagnostics. Existing company semantic session selection, tolerant JSON parser,
OpenAI-compatible provider classes, retries, model settings and unavailable
responses are preserved. Optional caps have defaults; private configuration and
data are unchanged. Owning docs, handbook and tests are synchronized.

Company verification: **185 focused offline tests passed**. Provider/parser/
selector preservation, syntax, source/staging/ZIP equality and archive integrity
were checked. Tests remain here and are not packaged. The
[R42 transfer](../transfers/company_evidence_context_assembly_r42_2026-11-19/README.md)
is additive to the restored V5/R38 company baseline, not a full checkout.
Reference repository HEAD: `3281914fbbf67b26addc9bc09e274ca26d2b91e1`;
exact candidate is uncommitted and has no identifying commit/tag. Prepared only:
sending, live conflicts, rebuild, deployment, gateway token fit and answer
quality remain unverified. Evaluator R39-R41 and unrelated candidate work remain.

## November 17: cleaner evaluator report

Local and company candidates now share a concise overall summary in full/compact
modes. Full cases show cutoff metrics then text/source/chunk IDs, with additional
cited children deduplicated separately. Existing search and expansion scoring
remain separate. Optional reviewed Recall/binary NDCG require complete positive
references and explicit returned-prefix labels; missing labels remain null.
No generated-answer metrics or additional model calls. Schema identifier 24.

Company snapshot and coupled operator guides are synchronized. Local tests:
173 passed, 2 skipped; company: 179 passed, 2 skipped. Private/live checks skipped.
R41 is a narrow overlay on R39/R40; backend rebuild after manual file copy.
Prepared only; live copy, sending, deployment and corpus quality unverified.


## November 17: annotated CSV teaching sample

`handover/csv-import/` is synchronized with the annotated sample and guide:
four valid rows, two empty rows, and 13 invalid examples with explanations.
CSV guide R2 replaces R1's two files; no runtime change or rebuild. The company
importer passed offline checks using in-memory doubles (five nodes/three edges
from the valid section; full teaching file blocks all writes). Remove the bad
section before applying. Prepared; sending/live copying remain unverified.

## November 17: direct workspace reports

Evaluator JSON can now stream to the Coder checkout with REPORT=-. Ready commands
create backend/app/data/evaluation-reports and write full/summary JSON there,
without storing a report in Docker. Diagnostic prints stay on stderr; existing
terminal/path output modes remain supported. Ignore rules and local/company
guides/tests are synchronized. [R40 transfer](../transfers/company_evidence_rag_workspace_output_r40_2026-11-17/README.md)
requires the earlier evaluator baseline and a backend-image rebuild. No live
copy/build/deployment occurred; source tests passed, runtime acceptance unverified.

## November 17: concise current-system operating documentation

Operator guides now distinguish full and summarised terminal output, with saved
reports under `/app/data/evaluation-reports/`. Handed-over product/operations
guides omit feature-release narratives; actual model/API/index/image identifiers
remain unchanged. Stale handover pages route to the current chapters. Historical
source/context records remain preserved separately. The requested report path
is outside the upload volume; export before container recreation for retention.
[Documentation R11](../transfers/company_handover_current_docs_r11_2026-11-17/README.md) contains the 28 affected
company Markdown paths only. No application code/build/mount change was made;
copying documentation needs no restart. Prepared, not confirmed sent/deployed.

## November 17: dedicated evaluator handover guide

The [operator evaluator guide](handover/quality/document-retrieval-evaluator.md)
now owns comprehensive/detailed and compact usage, cases, flow, metrics and
troubleshooting. Shortcuts explain both modes, search-only baseline and report
reading; handbook/testing/reference navigation is updated. The five handover
pages are synchronized with the local handbook, preserving company-specific
links. [Handbook R10](../transfers/company_handover_evaluator_docs_r10_2026-11-17/README.md) is a narrow docs-only
package; evaluator R39 code remains separate. No runtime rebuild for copying
docs. Prepared only; sending/live installation remains unverified.

## November 17: document retrieval evaluator v23

The evaluator candidate now defaults to detailed search and context-expansion
traces: one search, three distinct anchors, window=1. Initial search scores stay
separate from expanded cited-child coverage; parent text is diagnostic only.
No agents/generation/judge runs in the focused AI_JUDGE=0 path; embeddings and
configured reranking remain available. Local/company implementation, tests and
owning guides are synchronized. [R39](../transfers/company_evidence_rag_context_evaluator_r39_2026-11-17/README.md)
is prepared as a narrow evaluator overlay; sending/deployment remain unverified.
No corpus refresh or data change occurred.
See [the benchmark contract](backend/app/evaluation_test/evidence_rag/context-evaluation.md)
and [verification record](../archive/sessions/current-session-2026-11-17.md).

## November 11: repository takeover instructions

Setup prerequisites, setup index/checklist and folder guidance now assume the
incoming operator already has access. They start from the shared company
repository, retain disk-space/configuration/data checks and make CA setup
conditional on missing or changed trust. Local handbook synchronized; no code
or live services changed. Existing delivery archives are not regenerated.


## November 6: explanation for non-simple investigations

R38 requests evidence-based aiExplanation for non-simple investigation/explanatory
answers, beyond recommendations; simple lookups keep it empty. Requested recovery
steps remain in answer. UI heading is AI explanation. Local/company prompts and
V5 docs synchronized, preserving company-specific context/provider behavior.
No V6, new validator or tests; syntax, local TypeScript and package checks passed.
Live compliance/deployment unverified. R38 carries R37 prompts plus the UI label.


## November 6: question-specific answer-layout prompts

Evidence R37 aligns the tool-agent brief, writer and verifier instructions for
outage-impact and next-step/recovery questions. Requested actions remain in answer;
ordinary lookups stay concise. Only the two prompt constants files change.
No universal schema/validator or V6 behavior added. Local/company sources and V5
documentation are synchronized. No new tests or test runs, per user instruction;
syntax/provider/package checks passed. Live output/deployment remains unverified.


This is a company-targeted source candidate, not a fresh export or proof of the
live NGINe Coder checkout. Compare live files and private configuration before
copying changes. The company provider-neutral clients, gateway/TLS conventions,
model assignments, stored data and named volumes remain authoritative in Coder.

## Current status — November 6, 2026

The user requested removal of every RAG V6 implementation change. Local and
company source now use V5 conversational retrieval/evidence sufficiency and the
earlier answer verifier. Claim-block enforcement, verification/advisory labels,
feedback UI/API, feedback migration source, and the separate full-investigation
evaluator are removed. **V6 is only an optional suggestion, not implemented.**
See [the proposal](docs/ai/claim-grounding.md).

At R36 restoration, all seven company V5 files matched the independently prepared R35/R33 baseline
(after line-ending normalization), including the later historical-incident and
recovery-advice prompt amendment. Company JSON parsing, diagnostics, semantic
session-context selection, graph tool guards and original citations are retained.
The evidence-family rollback is [R36](../transfers/versions.md#company_evidence_v5_restore_r36_2026-11-06);
R34 is withdrawn and its temporary artifacts retired. V5 transfer was previously
user-reported; exact live source and deployment acceptance remain unverified.

The minimal environment examples from handbook R5 are preserved: current reported
model routes/budgets, vector contract and selected non-default limits, with
Compose/Docling values supplied by their owning layers. Keep existing private env
files. `RAG_GROUNDING_MODE` is obsolete in the restored code and may be removed;
a leftover value is ignored. The later handbook/CSV/interview work is preserved.

## Operator shortcuts - November 11

[Shortcut commands](handover/shortcut-command.md) is the single-file handbook R8
addition: whole-application rebuild, RAG refresh and host Docling stop/start.
The parent local handbook and this snapshot are synchronized. No runtime code
changed or commands executed against Coder. R7 remains the full docs bundle.

## Latest full Markdown-only handoff

[Handbook R9](../transfers/company_handover_md_r9_2026-11-11/README.md) packages
108 destination Markdown files: R7's full scope, R8 shortcuts and takeover-rule
updates across the maintained handbook, docs routing and deployment guidance.
Assume access, start from the shared company repository, preserve configuration/
data, check storage and follow ordered startup. CA setup is conditional.
Local handbook synchronized; no runtime source changed. R5 templates and R36/R38
runtime work remain separate. No rebuild for docs; sending/installation unverified.
Earlier November 11 maintenance preceded this new package; old archives retained.

## Baseline retained

- Evidence R5 through R32 merged behavior: uploaded documents, Docling conversion,
  OpenSearch/parent-child search, shared memory search, document review,
  source refresh and optional ranking controls.
- Retrieval evaluator R25–R28/report v22, unchanged by the V6 removal.
- V5/R33 plus the later prompt amendment; AI-agent R1–R6, chat-continuity R1/R3,
  session JSON R1, graph workspace R4 and independent reachability/CSV features.
- Docling R9/R10/R11, retained PostgreSQL 18/storage configuration and operator
  scripts. Historical Docling version numbering is unrelated to RAG V6.

## Validation and rollback boundaries

Local backend: 545 passed, 2 skipped. Company backend: 639 passed, 9 skipped.
Both frontends: 25 tests, TypeScript checks and production builds passed.
Independent offline test isolation is retained; no remote model/database calls
or deployment operations were performed. Prior R34 test counts describe the
withdrawn candidate, not the current feature set or measured retrieval benefit.

For an installed R34, use [the rollback procedure](handover/code-changes.md#return-to-v5-after-the-withdrawn-v6-candidate)
after live comparison. Remove only the identified V6 files, rebuild shared
backend consumers and frontend, and keep all data. An existing feedback table
can remain unused. No SQL rollback, index backfill, refresh or re-embedding is
required. Existing saved sessions need not be rewritten.

## Navigation

- [Company context](../README.md), [source provenance](../references/current-company-code.md)
  and [revision ledger](../transfers/versions.md).
- [Handbook](handover/README.md), [configuration examples](handover/environment-examples/README.md),
  [documentation index](docs/index.md) and [V5 workflow](docs/ai/conversational-retrieval.md).
- Historical preparation, provenance and source hashes remain in dated session
  records and the ledger. Prepared, sent and live-deployed states are separate.
