# Step-by-step setup instructions

Updated **27 October 2026**. Shared OpenSearch search was observed October 20;
one R28 evaluator smoke succeeded October 22 and a later full judged run failed.
R29/R30 are prepared candidates, not confirmed company rollouts. See the
[current refresh checkpoint](../../company-context/archive/sessions/current-session-2026-10-27.md)
and [evaluation evidence](../../company-context/archive/sessions/current-session-2026-10-22.md).

This folder takes an incoming developer from obtaining the checkout and CA trust to running containers, restoring temporary Docling, and testing the application. It contains documentation and examples; none of the deployment commands below were executed against the company machine during preparation.

Use the separate [initial setup commands](../initial-setup.md)
and [future changes and recovery commands](../future-changes.md)
for routine builds, conditional migrations, backfills, refresh and clearing.

## Choose the right setup

| Your situation | Follow |
| --- | --- |
| Taking over the existing company Coder workspace/data | Chapters 01-07, using the **retained-data** database path |
| New company Coder workspace with a verified backup | Chapters 01-07, restore the approved volumes/cluster first; do not initialize replacement stores |
| Genuinely new empty company test environment | Chapters 01-07; chapter 03 has an explicit fresh-only initialization branch |
| Personal Windows/Linux development outside the company network | [08-local-development.md](08-local-development.md); uses separate test databases and the local Docling container |
| Converter stopped, `/tmp` disappeared, or workspace restarted | [04-temporary-docling.md](04-temporary-docling.md), then [07-recovery-and-maintenance.md](07-recovery-and-maintenance.md) |
| Apply compatible chunking changes to existing documents | Install the R29/R30 baseline, then use [stored-document refresh](../company/operations.md#stored-document-refresh-r30); no manual re-upload or routine clearing |

Here, **company local setup** means running the company stack on the Coder host with host networking. It is different from the top-level Windows development stack. The temporary `/tmp` Docling manager is Linux-only and belongs to the company setup. Windows Docker Compose uses a pinned converter container instead.

## Ordered guide

1. [Access, source, prerequisites and CA certificates](01-prerequisites-and-ca.md).
2. [Private environment configuration and model roles](02-configuration.md).
3. [Company containers, database stores and schema](03-company-containers-and-databases.md).
4. [Docling installation under `/tmp`, models and recovery](04-temporary-docling.md).
5. [OpenSearch server, its separate CA and index population](05-opensearch.md).
6. [Start the app and perform functional/development tests](06-testing-and-first-use.md).
7. [Restart, updates, failures and maintenance](07-recovery-and-maintenance.md).
8. [Separate local development setup](08-local-development.md).
9. [Setup history: what changed and what supersedes it](09-setup-history.md).

The numbering groups the subjects. Chapter 03 first directs you to chapter 04 to generate Docling's runtime env before Compose is parsed, then builds images and starts only databases. Chapter 05 creates OpenSearch's CA file, and chapter 06 starts the app/workers. Starting everything at the beginning can turn a missing CA-file bind source into a directory and prevents reliable diagnosis.

## Prerequisite boundary

This is not a full company source distribution. `company_code/` is a reference snapshot; R22-R24 are later overlays, and company-approved frontend/backend Dockerfiles, Nexus configuration, private env files and approved certificates must come from the live environment/company owners. The snapshot's generic backend/frontend Dockerfiles do not implement the recorded company CA/Nexus build configuration. Stop and obtain the approved files if they are missing; do not use the generic Dockerfiles as a company replacement.

Read [company source authority](../company/source-and-revisions.md) before choosing files. R22 incorporates R20/R21 only; it still requires its evidence/agent/Docling baseline. R23 and R24 are additive. A prepared transfer is not a successful deployment.

R25-R28 update the evaluator; R29 updates quality processing; R30 adds the
refresh CLI. R30 requires the R29 application baseline and is not a cumulative
replacement. Only R30's ZIP is retained; historical source folders remain in
`company-context/transfers/`. Compare individual manifest paths from staging.

## Expected completion

You should finish with:

- Known source/image identities and retained volume names.
- Verified company CA/Nexus trust and separate OpenSearch server CA.
- PostgreSQL 18 plus vector extension, Neo4j, and the correct application schema.
- A ready authenticated host Docling runtime, with PDF/OCR capability reported separately.
- Backend, both workers and frontend using compatible settings and images.
- A sample graph and approved uploaded document, with inspectable citations.
- Direct search diagnostics proving the chosen backend, then a separate chat test.
- An understood stop/start and `/tmp` recovery procedure that preserves application data.

No real passwords, tokens, certificate contents, private evaluation cases, or company documents are supplied here. Example values must be filled privately, and every command operates on the selected environment rather than copying the outgoing developer's private settings.

[Back to handover](../README.md)
