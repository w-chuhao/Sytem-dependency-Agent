# Company source authority and transfer lineage

[Back to handbook](../README.md)

## Authority order

Use the live company checkout and runtime to establish deployed behavior. Then compare the company reference snapshot and applicable transfers. The top-level Windows development tree explains current local implementation but is not a company deployment source by default.

The [snapshot README](../../company-context/company_code/README.md) records a September 1 base plus selected candidate changes through October 13 and later explanatory notes. Its `compose.yaml` has six services and lacks the later OpenSearch service; this is concrete evidence that the snapshot is not the full R22-R24 state. Do not claim it is a fresh October 19 live export.

Prepared transfers can be historical, cumulative within one family, or narrow additive overlays. Revision numbers are scoped to a family: evidence R10 and Docling R10 are different changes. A higher number in another family does not supersede unrelated code.

## Current relevant revision map

| Family/checkpoint | Role in the handover | Live boundary |
| --- | --- | --- |
| Chat-continuity R1 + R3 | Session-history/browser fixes followed by AI-selected short-term retrieval; R3 supersedes R2's regex fallback | 112 company tests on documented R5/R6 routing overlay; live model behavior, record status and rollout unverified |
| Graph-workspace R4 | HTML saved-chat chooser over workspace R1/R2; supersedes optional R3 native-color attempt | 25 frontend tests/build and fixture-backed Chrome checks pass; company screenshot showed blank native choices, final R4 acceptance pending |
| Evidence R5-R18 | Earlier routing/classification, retrieval and evolving evaluator baseline | Preserve required behavior; use ledger for exact dependency chain |
| Evidence R19 | Five evaluator modules; retrieval-only report v19 | User reported a live v19 run; no proof of overall RAG quality |
| Evidence R20/R21 | Parent/child/application search and main-Compose server implementation | Incorporated into R22; no need to apply separately when using R22 |
| Evidence R22 | Cumulative for R20/R21 only; 13 production paths, main Compose and parent migration | October 20 trace later demonstrated shared OpenSearch search; full corpus/rollout audit still pending |
| Evidence R23 | Additive shared knowledge search and active-memory projection, 19 Python paths | One October 20 request returned documents and an active memory through OpenSearch without fallback |
| Evidence R24 | Additive lazy-import and memory-worker OpenSearch hotfix, two paths | Prepared; live merge/rebuild/acceptance unconfirmed |
| Evidence R25-R28 | Retrieval-only report v22; compact scores, optional cached AI precision, compact label judge | October 22 one-case success; separate later full-run judge/cache failure unresolved |
| Evidence R29 | Five quality-policy/chunking/retrieval files, normalizer version 2 | Offline-tested candidate, not confirmed deployed |
| Evidence R30 | Eight new modules for stored-source refresh and document projection repair | Offline-tested candidate; retains R29 baseline, has citation/section guards, no schema migration |
| Evidence R31 | Nine-file document review/API/UI and R30 invalidation overlay | Manual-copy guidance recorded November 2; successful live deployment and review/refresh acceptance unconfirmed |
| CSV preview pagination R1 | Independent three-file frontend display change, five editable rows per page, issue-first navigation | Prepared candidate; full-row explicit apply remains unchanged |
| AI-agent R1-R5 | Role separation, detailed presentation, routing and compatibility foundations | Required before R6 or verified equivalent |
| AI-agent R6 | Capability discovery, operational queries, context expansion, completeness | User confirmed applied in R22 preparation; verify actual live files |
| Docling R9 | Cumulative applicable R1-R8 conversion/application/runtime compilation | Overlay onto an existing company app, not a complete repository |
| Docling R10 | Additive PostgreSQL 18 image/entrypoint correction after R9 | Retained PG18 layout confirmed; final compatible startup must be verified |
| Session JSON R1 | Independent nested UUID/date JSONB serialization fix | Verify live inclusion separately from Docling/agent revisions |
| Volumes/auth R2 | Cumulative replacement for R1; retained volume identity and fresh Neo4j bootstrap | Preserve subsequent Docling/OpenSearch Compose changes when merging |
| Qwen3 schema R1 | Independent fresh-database consolidated 2560 schema | Not permission to reinitialize retained company data |

The maintained [transfer ledger](../../company-context/transfers/versions.md) and [archive index](../../company-context/transfers/README.md) contain exact prerequisites and historical exceptions. This table is orientation, not a copy/apply order for an unknown checkout.

For the November 2 chat changes, start with the
[session handover](../../company-context/archive/sessions/current-session-2026-11-02.md#current-transfer-selection-and-verification).
Chat-continuity R3 and graph-workspace R3 are different families. Current selection
is chat-continuity R1 then R3, and workspace R4 over its R1/R2 baseline. No new
cumulative application ZIP was created. Use each package's individual file list;
compare newer live edits and preserve other company overlays. The snapshot's R5
policy-method gap must not be mistaken for a fully verified runtime baseline.

## Latest OpenSearch dependency chain

For prepared shared search, the documented basis is evidence R5-R19, R22 (incorporating R20/R21), AI-agent R1-R6, Docling R9/R10, then R23 and R24, or verified equivalent merged source. R23/R24 are not cumulative. R22 is not cumulative for every earlier evidence, agent, conversion or database change.

This documentation refresh compared the maintained snapshot, current local
source and extracted R22-R30 contracts, including the evaluator and R30 refresh
implementation. R29/R30 are additive on the application baseline; retain
R25-R28 separately for evaluation. This documentation task creates no new
production revision or deployment bundle.

At the October 27 cleanup checkpoint, R30 was the latest retained ZIP; later
R31 and handover ZIPs are indexed separately in company-context/transfers/README.md.
All 13 removed older ZIPs were verified against retained extracted contents;
line endings were reconciled before hash checks. Historical `.zip` names in
the ledger remain provenance identifiers. Use the corresponding loose folders
and [cleanup record](../../company-context/archive/maintenance/earlier-transfer-audits/ZIP_CLEANUP_2026-10-27.txt).

## What October 19 actually established

1. One chat returned HTTP 200 and called `resolveSystemReference` then `recallLongTermMemory`; it did not call `searchUploadedEvidence`.
2. OpenSearch reached green. A `top_queries-*` index was not application evidence-index acceptance.
3. A CA bind path had been a directory. After repair, searches reached HTTPS but returned missing-index 404s.
4. Later logs showed creation of `evidence-chunks-v1`; no population count or successful application retrieval was supplied.
5. R23 memory backfill failed during imports, before reading Postgres. R24 was prepared to fix the cycle and missing worker configuration.

At that October 19 checkpoint, those observations did not prove completed R24
deployment or accepted document/mixed search. Later evidence is separate:

- **October 20:** one successful shared document/active-memory OpenSearch request,
  without fallback; corpus counts and exact source/settings remain unaudited.
- **October 22:** R28 one-case report-v22 smoke with literal hit rank 2, coverage
  1, answer MRR 0.5, AI precision 0.4; later full-run judge/cache failure unresolved.
- **October 27:** R30 implemented/packaged and offline-tested; no live refresh,
  clearing, code deployment or quality improvement was established.

## Future transfer discipline

When company code needs to move, review the full relevant family history and current counterparts before preparing the next revision. Compare live edits; do not overwrite a newer Compose file with an old cumulative package. Package narrowly unless a cumulative package is explicitly requested or tightly coupled files are necessary.

Extract ZIPs into a separate folder on the local computer, then copy/paste the
loose files or their contents into remote NGINe Coder with matching relative
paths. ZIP upload into Coder is unavailable. Stage production files outside the
remote checkout when practical; read the README/preflight and compare only
FILES_TO_COPY.txt paths, merging conflicts before applying. Run builds/checks in
Coder. Skill-only packages list only the explicitly requested skill files and
need no application rebuild. Keep tests outside production transfers unless
requested. Paste `.json.txt` contents into final `.json` paths. Preserve private
env, certificates, credentials, dependencies and volumes.

At the eventual handover packaging stage, decide scope against the then-current live branch. This `handover/` folder does not replace the transfer manifest or authorize deployment.

Primary records: [October 19](../../company-context/archive/sessions/current-session-2026-10-19.md), [October 16](../../company-context/archive/sessions/current-session-2026-10-16.md), [R22 README](../../company-context/transfers/versions.md#company_evidence_opensearch_single_compose_r22_2026-10-16), [R23 README](../../company-context/transfers/versions.md#company_shared_knowledge_search_r23_2026-10-19), [R24 README](../../company-context/transfers/versions.md#company_shared_knowledge_search_hotfix_r24_2026-10-19).
