# November 27, 2026: document versioning implementation handover

The user requested the whole-document replacement design from the chat as a
Markdown plan under handover, related AGENTS.md guidance, and a company transfer
ZIP. Used workflow exploration, update-doc, and company-code-context skills.

Saved the plan under `handover/roadmap/document-versioning.md`, added the roadmap
agent guide, and linked handbook navigation. Proposed default: one current plus
two historical versions, with durable-reference exceptions. Complete-file
processing/embeddings, retryable activation, scoped OpenSearch updates, citation
access, cache currency, memory review and cleanup safeguards are future work.
The plan distinguishes uploaded content updates from stored-original refresh and
projection-only reindex, and preserves the newer reviewed-learning memory policy.

Synchronized the five destination docs to the company snapshot and prepared narrow
handbook R12, additive over R11/R10/R9 or the equivalent current handbook. Prior
runtime revisions remain separate; no implementation is included. Existing
unrelated interview-document working-tree edits were left untouched. Previous
pending delivery artifacts remain unchanged.

Verification: snapshot/staging/ZIP content equality, ZIP inventory/CRC,
relative links from changed handbook docs, future-status wording, and diff checks.
Company-specific handbook AGENTS.md wording is preserved; other transferred
local and snapshot docs match. Artifact metadata and exact paths are recorded
in the single transfer ledger.
No runtime tests/builds were needed for Markdown-only changes. No model, database,
live Coder, migration, index or deletion operation ran. Sending, live comparison,
copying and deployment are unverified.
