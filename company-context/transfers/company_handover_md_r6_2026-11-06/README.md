# Company handbook Markdown-only R6 — November 6, 2026

This replaces the Markdown-only R4 handoff with the latest synchronized company
candidate documents. It includes the later minimal-configuration explanations
from R5 and all 14 Markdown updates from the R36 V5 restoration, including the
new page explicitly marking V6 as a suggestion only, not implemented.

R6 is cumulative for the requested Markdown handoff: it incorporates R4's 104
destination Markdown files using current source and adds three related documents
from R36. R4 represented the Markdown subset of handover R1/R2/R3 and revised CSV
guide R1. Earlier documentation ZIPs are not needed for these 107 Markdown files.
The non-Markdown environment templates from R5 and application rollback files
from evidence R36 remain separate; neither code nor settings is bundled here.

## Scope

Only Markdown: the existing handover/ and supporting docs/ scope, structure.md,
plus backend/migrations/README.md, docs/ai/claim-grounding.md and the updated
legacy handover/future-changes.md. Interview material, code, SQL, CSV, .example
files, private .env, credentials, certificates and generated artifacts are excluded.
V6 runtime implementation is not included. Its proposal explains that it is only
a future suggestion, while current behavior is V5 with the earlier verifier.

All included documents match company-context/company_code in the parent workspace
at packaging time. Exact destination paths, hash and verification are recorded
in the single local transfer ledger. This is current candidate documentation,
not evidence that code or a rollback was installed in Coder.

## Copy individual Markdown files

Unzip locally into a separate folder outside every checkout. Keep the ZIP and
this transport README locally. Compare each destination with the live remote
NGINe Coder checkout and merge newer/conflicting local edits before copying.
Copy/paste individual files or full contents at their preserved relative paths.
Do not copy this README over the project's root README.md. No remote ZIP upload
or remote unzip is required. The existing application/infrastructure is retained.

Copying this Markdown package needs no rebuild, restart, migration, backfill,
refresh or re-embedding. It does not perform the V6 code rollback. If R34/V6 was
installed, use the separate R36 code/removal instructions and its rebuild steps;
reading/copying those instructions alone does not alter running code or data.

Prepared only: sending and live installation are unconfirmed. Older R4/R5/R36
artifacts are preserved; use R6 for the latest Markdown-only handoff.
