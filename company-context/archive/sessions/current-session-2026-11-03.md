# November 3: company snapshot reconciled with transfer history

## Authority and scope

The user moved the source reference to `company-context/company_code/` and
requested updating it from the available transfers. The existing user-designated
snapshot is the base; transfer manifests and revision-family dependencies supply
the later candidate code. The live company checkout was not accessed. No live
deployment, database change, index repair, model request or container operation
was performed.

## Selection and reconciliation

All 101 available package references were inventoried, including R1-through-latest
family history and earlier alternatives. Pre-September-8 references establish
the already-patched baseline; diagnostic smoke kits and `__zip_original` variants
remain history. For applicable overlays, production manifests (or older explicit
source layouts) determine the included paths. Later additive files preserve their
earlier prerequisites; latest means the combined source, not the highest R number
alone.

The candidate includes evidence R5–R19 and R20–R32, AI-agent R1–R6, Docling
R9/R10/R11, persistent-volume R2, handover R2, session JSON R1, chat-continuity
R1/R3, graph-workspace R1/R2/R4, reachability R1 and CSV pagination R1.
Superseded R2 regex follow-up and workspace R3 CSS-only behavior do not override
their replacements. R32 experiments retain their off-by-default settings.

The loose R11/R30 copies and their ZIPs have no differences after normalizing
CRLF to LF. Shell wrappers and requirements use LF in the refreshed snapshot,
avoiding the known Docling dependency-fingerprint mismatch without changing the
dependency lock. All original packages remain untouched.

The newer snapshot evaluator README and compatible sample were retained rather
than overwritten by older transfer versions. Existing snapshot files outside
the applicable overlays were preserved. No private configuration, build outputs,
dependency directories or transfer helpers were copied into production source.

## Tests and verification

The assembled candidate passed **615 backend tests, 9 skipped**, **25 frontend
tests**, TypeScript checking, a Vite production build, Python compilation, and
the R32 installed-source preflight/provider scan.

Three existing test files needed reconciliation: tool-loop units isolate R23's
knowledge-search preparation (tested independently by the added shared-search
suite), prompt assertions follow the transferred R5/R6 browser formatting, and
the memory pipeline fixture injects an offline evidence repository. The latter
failure also reproduced before this refresh: the old fixture reached a real
repository and returned `automatic_evidence_linking_failed`. Production behavior
was not changed to satisfy obsolete tests. Existing shared-search, OpenSearch
and V4-ranking suites were added to the company tests; Windows provider code
was not copied.

Vite's runner config loader was used to avoid the sandbox's config-bundling
directory restriction. Frontend dependencies/build artifacts remain outside the
snapshot. Live gateway/TLS, Podman, database, index population, Docling recovery
and company-browser acceptance remain unverified.

## Provenance and next use

Read the [snapshot README](../../company_code/README.md) and
[exact package origins and hashes](../maintenance/snapshot-refresh-2026-11-03.json).
The local reversible backup is kept outside the snapshot under `.codex-work/`.
This refresh creates no transfer revision or ZIP for deployment. Compare live
files and verify private settings before any later rollout.
