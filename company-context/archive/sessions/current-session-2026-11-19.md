# November 19: bounded context assembly company transfer

## Authority and source reconciliation

The user requested a ZIP for manual transfer and explicitly requested updating
the local company source snapshot. Reviewed the context hub, current snapshot,
provider/Coder guides, current ledger and frozen R-series histories, and available
R38 instructions. The next evidence-family revision is R42; unrelated evaluator
and handbook revisions are not repackaged. No live checkout/service was accessed.

Merged the approved local context-assembly delta into company source instead of
copying local provider/configuration/service implementations wholesale. Retained
company semantic session-context selection, tolerant JSON extraction,
OpenAI-compatible clients, retries, model/output settings, additional diagnostics
and unavailable-response behavior. The seven shared context modules match local
source. Sixteen runtime files and three owning guides form the narrow transfer.
Four affected/new test files stay in the snapshot and are excluded from the ZIP.
The maintained local investigation handbook is updated alongside its company copy.

## Verification

- **185 passed** across context assembly, AI pipeline, conversational retrieval,
  graph chat, memory coordinator/service, short-term builder, routes and company
  semantic follow-ups. Models/databases use doubles; no live calls were made.
- A local-only fallback expectation was adapted to assert the preserved company
  unavailable-response policy. No company runtime fallback behavior was changed.
- AST comparison proves provider classes and unrelated explanation methods are
  unchanged; the JSON parser AST, semantic selector and prompt constants retain
  their baseline. Active provider scan is clean. New modules parse successfully.
- ZIP CRC, exact inventory, LF-normalized source/staging/member equality and
  exclusions were checked. Twenty members: sixteen Python files, three owning
  guides and a root transport README. No tests, JSON, helpers, manifests, private
  settings, credentials or data are shipped.

Reference repository HEAD: `3281914fbbf67b26addc9bc09e274ca26d2b91e1`.
Exact candidate changes are uncommitted; no identifying candidate commit/tag.
Artifact:
`company-context/transfers/company_evidence_context_assembly_r42_2026-11-19.zip`,
55773 bytes; SHA-256
`4c41325927b8abdeb2b7e73d7bc686531635d09d37ba9518d77de4945cf87a04`.
See the [single revision ledger](../../transfers/versions.md#company_evidence_context_assembly_r42_2026-11-19)
and [copy/rebuild instructions](../../transfers/company_evidence_context_assembly_r42_2026-11-19/README.md).

## Delivery and pending checks

Prepared, not confirmed sent or deployed. Older pending packages are retained.
Extract on the company laptop outside checkouts, compare loose files with the
remote live source and merge conflicting edits, then copy individual files at
their preserved paths. The ZIP stays outside Coder. From the verified Coder
checkout, rebuild the backend image and recreate backend, memory-worker and
evidence-worker separately using the existing Podman Compose procedure.

No migration, data refresh, re-embedding, index rebuild, frontend build or private
configuration edit is required by this change. Live source conflicts, rebuild,
model/gateway token fit, answer quality and feature acceptance remain unverified.
Next evidence revision is R43; next handbook revision remains R12.

## Later follow-up: answer interpretation and historical-source labeling (R43)

The user reported that the Overview correctly used prior-incident knowledge,
while AI explanation claimed no historical memory was retrieved. Sensitive logs
were not requested or used; the exact live failure remains unconfirmed. The user
wanted explanation of the answer, rather than commentary on information retrieval.

Found conflicting recommendations-only fallback instructions and a writer rule
that requested internal memory type/match metadata in final prose. Added one
shared explanation contract used by the agent brief, writer, fallback explainer
and verifier. It requests meaningful interpretation, consequences and specific
uncertainty, preserving citations and historical/current boundaries. Incident
documents count as history independently of dedicated memory results. The verifier
checks both prose fields together and can revise only an erroneous explanation.
Ordinary documents do not automatically constitute prior incidents; an unknown
cause/resolution must not be generalized to an absence of incident history.

Local/company two-file prompt changes, three owning guides and synthetic tests
are synchronized. **176 local tests and 188 company tests passed**. New cases
check document-only and mixed-memory evidence reaching writer/verifier, shared
guidance in each role, fallback instructions, and explanation-only corrections.
Scripted outputs test contracts/plumbing, not live model semantic compliance.
No new model call, schema, UI/API, configuration, provider, retrieval or memory-write
change. Company semantic context instructions remain. No sensitive production
data or live provider/database/deployment call was used.

Prepared additive R43 requires R42 and its documented baseline. Original R42 ZIP
and loose staging remain unchanged; the snapshot's overlapping guides now reflect
the later R43 candidate. Five destination files plus a local-only README; tests
are kept in the snapshot and excluded from the transfer. Artifact
`company_evidence_answer_explanation_r43_2026-11-19.zip`: 30930 bytes; SHA-256
`ba0055c917312de6c0c677cda38fc9924c0155275b5ade9b0c438da5af4f146e`.
See [copy/rebuild instructions](../../transfers/company_evidence_answer_explanation_r43_2026-11-19/README.md).
Verified repository reference HEAD remains
`3281914fbbf67b26addc9bc09e274ca26d2b91e1`; exact candidate uncommitted, no tag.
Prepared, not confirmed sent or deployed. Live source comparison, rebuild and
real-model answer quality remain pending. Next evidence revision R44; handbook R12.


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
[Transfer instructions](../../transfers/company_evidence_reviewed_memory_r44_2026-11-19/README.md) list exact destinations and rebuild/acceptance steps.
The company snapshot is synchronized, preserving provider clients and semantic
session selection. Exact candidate uncommitted; no identifying commit/tag. Prepared,
not confirmed sent, copied or deployed. Prior R42/R43 artifacts remain unchanged.

Artifact `company_evidence_reviewed_memory_r44_2026-11-19.zip`: 126123 bytes; SHA-256
`dd206fcf7ce0df77f193afd3073e883dc2f265749f404a09cdab1bb2811b750e`. 36 production/docs destinations plus a local-only README;
[ledger](../../transfers/versions.md#company_evidence_reviewed_memory_r44_2026-11-19) records exact paths and prerequisites.
Next evidence R45, handbook R12. Existing R42/R43 ZIPs/staging retained unchanged.
