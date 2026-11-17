# Handbook R10: document evaluator guide and shortcuts

Additive, non-cumulative Markdown-only update to the existing R9/equivalent
company handbook. Five destination pages, plus this local-only transport README.
Contains the dedicated evaluator walkthrough, explained detailed/compact and
search-only shortcut commands, and the affected handbook/testing/reference links.
No application source, tests, private cases/reports, settings, JSON or tools.

## Prerequisites and scope

Keep the existing handbook R9 (incorporating R7/R8 and earlier R1-R6 Markdown
scope), or equivalent maintained handbook, for the unchanged linked chapters.
This overlay replaces only the five paths below; it is not a full handbook copy
or a replacement for the full R9 archive. The R8 shortcut content is retained
and extended; unchanged handbook chapters are not carried forward.

The commands describe evaluator report v23: install evidence **R39** or verified
equivalent source separately before running them. R39 requires the R25-R28
evaluator and R32 retrieval baseline with its documented earlier prerequisites.
Those code files are not included or installed by this documentation ZIP.
No new code revision or dependency is introduced here. R39 and earlier pending
packages remain separate; do not assume previous delivery/deployment is confirmed.

Existing rebuild/refresh/Docling shortcuts still require their configured company
Compose/host Docling and app.rag_refresh baseline. Keep private configuration,
TLS/Nexus settings, credentials, model assignments and all data/volumes intact.

## Copy individual Markdown files

1. Unzip **locally**, into a new folder outside all project checkouts.
2. Keep the ZIP and this root README local. Do not put/extract the ZIP in Coder
   or overwrite the repository's root README with this transport README.
3. In remote NGINe Coder, compare each destination with the live checkout; merge
   newer/conflicting documentation instead of overwriting it. Copy/paste only
   these individual files, creating the new quality guide at its exact path:

- `handover/README.md`
- `handover/shortcut-command.md`
- `handover/quality/document-retrieval-evaluator.md`
- `handover/quality/testing-and-search-evaluation.md`
- `handover/reference/glossary-and-source-map.md`

The nested handover/README.md is a destination page; the root README stays local.
No JSON filename conversions are needed. Copying these Markdown files requires
**no rebuild, restart, migration, backfill, document refresh or re-embedding**.
The commands printed inside them are operator reference, not installation steps
for this docs-only ZIP; do not run a workspace rebuild merely to copy docs.

## What to read and run later

Start at handover/quality/document-retrieval-evaluator.md. It explains private
case preparation, comprehensive/detailed versus non-comprehensive/compact output,
search-only versus context expansion, container/host paths, saving/reading reports,
per-case flow, metrics, fields, failures and interpretation limits.

handover/shortcut-command.md contains ready-to-copy commands and brief guidance.
When explicitly choosing to evaluate, run them in the verified company checkout
root in Coder, with the matching runtime already installed. Both report modes
set AI_JUDGE=0; embeddings and configured retrieval reranking can still call the
existing providers. No agent or answer-generation workflow is invoked. Detailed
versus compact changes reporting, not case count or the expansion policy.

## Verification and status

Source/command semantics were checked against the company v23 evaluator,
context service and refresh CLI. In both maintained local/company handbooks,
186 relative file/heading links resolved and 38 shell blocks passed bash -n.
JSON examples were parsed; company-specific existing links were preserved.
The five destination files match the company snapshot after LF normalization;
ZIP CRC, exact six-member scope and Markdown-only/no-private-file exclusions
were checked locally. No application tests/builds were rerun for prose-only
changes and no printed operator command was executed against live services.

Prepared only. Sending, live file comparison/copy and operator acceptance remain
unverified. Earlier R9 and R39 packages were not regenerated or removed.
