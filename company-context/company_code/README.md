# Company code reference — November 3 baseline plus November 4 R33

This is the company-targeted source candidate reconstructed from the existing
user-designated snapshot and available transfer history through November 3.
It is not a fresh export of the live Coder checkout, and does not prove rollout
or production acceptance. Compare live files and private configuration before
deployment; do not replace a company checkout wholesale from this folder.

## November 4 V5 candidate

Evidence R33 merges conversational retrieval and structured evidence sufficiency
into seven production files, preserving company JSON parsing, diagnostics and
chat-continuity R3's model-selected session context. Focused tests and
[V5 documentation](docs/ai/conversational-retrieval.md) are synchronized.
156 offline tests passed across the changed workflow and adjacent graph/chat,
shared-search, session-context and V4 retrieval paths. This result is separate
from the earlier full-snapshot validation below.

The narrow [R33 transfer](../transfers/versions.md#company_evidence_v5_conversational_r33_2026-11-04)
requires R32's merged baseline plus chat-continuity R1/R3. It contains seven
production files and a README, without tests. No model/provider configuration,
schema, dependency or data change was made. Prepared locally; delivery and live
deployment/quality remain unverified. The dated
[November 4 handover](../archive/sessions/current-session-2026-11-04.md) records
the merge and verification; the November 3 hash inventory remains historical.

## Included source baseline

- Evidence-first R5 and subsequent memory/evaluator overlays; evidence R20–R24
  OpenSearch, parent passages and shared active-memory/document search.
- Evidence R25–R28 evaluator, R29 content quality, R30 stored-document refresh,
  R31 document review and R32 optional retrieval ranking (experiments default off).
- AI-agent R1–R6, session JSON R1, chat-continuity R1/R3, graph-workspace R1/R2/R4,
  independent reachability R1, and CSV preview pagination R1.
- Docling R9 cumulative baseline plus PostgreSQL 18 correction R10 and operator
  layout R11; persistent-volume R2 and handover/operator bundle R2.

All 101 available transfer package references were inventoried and reviewed.
Earlier revisions establish dependencies and history; later cumulative or
superseding files supply the applicable production paths. Diagnostic kits and
historical alternatives are not installed as application code. Files outside
the selected overlays remain from the original snapshot. Newer evaluator
documentation and its compatible sample were retained rather than replaced
with older packaged copies.

The distinct R11/R30 loose folders match their ZIPs after line-ending
normalization. Linux shell wrappers and Docling requirements use LF here;
the original archives are unchanged. No package was generated or deployed.

## Verification and boundaries

The assembled candidate passed 615 backend tests (9 skipped), 25 frontend
tests, TypeScript checking, a Vite production build, Python compilation and R32
installed-source preflight. Existing tool-loop units isolate the R23 preparation
step, covered independently by the shared-search tests. A pre-existing pipeline
fixture now injects a fake evidence repository so tests do not reach a database.
Prompt assertions follow the transferred R5/R6 browser presentation contract.

Live database, model/gateway, Podman, Docling recovery and browser acceptance
remain unverified. No migrations, record clearing, re-embedding, index rebuilds
or container operations were executed. Private `.env`, credentials, certificates,
volumes, dependencies and generated build outputs are not supplied by this refresh.

## Navigation

- [Company context hub](../README.md), [revision ledger](../transfers/versions.md)
  and [transfer index](../transfers/README.md).
- [Refresh provenance and file hashes](../archive/maintenance/snapshot-refresh-2026-11-03.json)
  and [dated handover](../archive/sessions/current-session-2026-11-03.md).
- [Maintained company setup handbook](../../handover/README.md), [agent guidance](AGENTS.md),
  [backend map](backend/AGENTS.md) and [frontend map](frontend/AGENTS.md).

### Handbook authority in this workspace

The maintained operator documentation is [the top-level handbook](../../handover/README.md),
audited against this candidate on November 3. The bundled `handover/` copy
predates that audit and is retained for provenance. Follow the maintained guide
for current source composition, transfer retirement and feature acceptance.
This navigation correction changes no application source or deployment status.
