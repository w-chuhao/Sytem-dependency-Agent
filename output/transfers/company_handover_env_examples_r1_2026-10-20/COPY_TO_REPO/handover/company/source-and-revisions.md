# Company source authority and transfer lineage

[Back to handbook](../README.md)

## Authority order

Use the live company checkout and runtime to establish deployed behavior. Then compare the company reference snapshot and applicable transfers. The top-level Windows development tree explains current local implementation but is not a company deployment source by default.

The [snapshot README](../../company_code/README.md) records a September 1 base plus selected candidate changes through October 13 and later explanatory notes. Its `compose.yaml` has six services and lacks the later OpenSearch service; this is concrete evidence that the snapshot is not the full R22-R24 state. Do not claim it is a fresh October 19 live export.

Prepared transfers can be historical, cumulative within one family, or narrow additive overlays. Revision numbers are scoped to a family: evidence R10 and Docling R10 are different changes. A higher number in another family does not supersede unrelated code.

## Current relevant revision map

| Family/checkpoint | Role in the handover | Live boundary |
| --- | --- | --- |
| Evidence R5-R18 | Earlier routing/classification, retrieval and evolving evaluator baseline | Preserve required behavior; use ledger for exact dependency chain |
| Evidence R19 | Five evaluator modules; retrieval-only report v19 | User reported a live v19 run; no proof of overall RAG quality |
| Evidence R20/R21 | Parent/child/application search and main-Compose server implementation | Incorporated into R22; no need to apply separately when using R22 |
| Evidence R22 | Cumulative for R20/R21 only; 13 production paths, main Compose and parent migration | Image built, node green and evidence index creation observed later; search acceptance pending |
| Evidence R23 | Additive shared knowledge search and active-memory projection, 19 Python paths | Some R23 runtime paths observed; full deployment/backfill unconfirmed |
| Evidence R24 | Additive lazy-import and memory-worker OpenSearch hotfix, two paths | Prepared; live merge/rebuild/acceptance unconfirmed |
| AI-agent R1-R5 | Role separation, detailed presentation, routing and compatibility foundations | Required before R6 or verified equivalent |
| AI-agent R6 | Capability discovery, operational queries, context expansion, completeness | User confirmed applied in R22 preparation; verify actual live files |
| Docling R9 | Cumulative applicable R1-R8 conversion/application/runtime compilation | Overlay onto an existing company app, not a complete repository |
| Docling R10 | Additive PostgreSQL 18 image/entrypoint correction after R9 | Retained PG18 layout confirmed; final compatible startup must be verified |
| Session JSON R1 | Independent nested UUID/date JSONB serialization fix | Verify live inclusion separately from Docling/agent revisions |
| Volumes/auth R2 | Cumulative replacement for R1; retained volume identity and fresh Neo4j bootstrap | Preserve subsequent Docling/OpenSearch Compose changes when merging |
| Qwen3 schema R1 | Independent fresh-database consolidated 2560 schema | Not permission to reinitialize retained company data |

The maintained [transfer ledger](../../docs/company-context/transfer-revisions.md) and [archive index](../../output/transfers/README.md) contain exact prerequisites and historical exceptions. This table is orientation, not a copy/apply order for an unknown checkout.

## Latest OpenSearch dependency chain

For prepared shared search, the documented basis is evidence R5-R19, R22 (incorporating R20/R21), AI-agent R1-R6, Docling R9/R10, then R23 and R24, or verified equivalent merged source. R23/R24 are not cumulative. R22 is not cumulative for every earlier evidence, agent, conversion or database change.

The directly inspected transfer material for this handbook includes the READMEs and relevant archive member paths in R22, R23 and R24, and the R23/R24 loose-folder code/contracts alongside current local and snapshot source. No new production overlay, revision or archive was created for this documentation task.

## What October 19 actually established

1. One chat returned HTTP 200 and called `resolveSystemReference` then `recallLongTermMemory`; it did not call `searchUploadedEvidence`.
2. OpenSearch reached green. A `top_queries-*` index was not application evidence-index acceptance.
3. A CA bind path had been a directory. After repair, searches reached HTTPS but returned missing-index 404s.
4. Later logs showed creation of `evidence-chunks-v1`; no population count or successful application retrieval was supplied.
5. R23 memory backfill failed during imports, before reading Postgres. R24 was prepared to fix the cycle and missing worker configuration.

These observations do not prove completed R24 deployment, either index backfill, or successful document/mixed search. Record new live evidence as a dated update when the incoming owner completes those checks.

## Future transfer discipline

When company code needs to move, review the full relevant family history and current counterparts before preparing the next revision. Compare live edits; do not overwrite a newer Compose file with an old cumulative package. Package narrowly unless a cumulative package is explicitly requested or tightly coupled files are necessary.

Use a staging folder outside the checkout. Read the package README/preflight and compare only production paths from `FILES_TO_COPY.txt`; merge conflicts before copying. ZIPs transport files and must not be extracted over the live repository. Keep tests outside a production transfer unless explicitly requested. JSON transport files may require `.txt` suffixes and documented renaming. Preserve private env, certificates, credentials, dependencies and volumes.

At the eventual handover packaging stage, decide scope against the then-current live branch. This `handover/` folder does not replace the transfer manifest or authorize deployment.

Primary records: [October 19](../../docs/company-context/current-session-2026-10-19.md), [October 16](../../docs/company-context/current-session-2026-10-16.md), [R22 README](../../output/transfers/company_evidence_opensearch_single_compose_r22_2026-10-16/README.md), [R23 README](../../output/transfers/company_shared_knowledge_search_r23_2026-10-19/README.md), [R24 README](../../output/transfers/company_shared_knowledge_search_hotfix_r24_2026-10-19/README.md).
