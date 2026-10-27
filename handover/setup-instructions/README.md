# Step-by-step setup instructions

Prepared **20 October 2026**, updated with company runtime evidence through
**20 October 2026**. The latest shared-search result and its verification limits
are recorded in the [company checkpoint](../../docs/company-context/current-session-2026-10-20.md).

This folder takes an incoming developer from obtaining the checkout and CA trust to running containers, restoring temporary Docling, and testing the application. It contains documentation and examples; none of the deployment commands below were executed against the company machine during preparation.

## Choose the right setup

| Your situation | Follow |
| --- | --- |
| Taking over the existing company Coder workspace/data | Chapters 01-07, using the **retained-data** database path |
| New company Coder workspace with a verified backup | Chapters 01-07, restore the approved volumes/cluster first; do not initialize replacement stores |
| Genuinely new empty company test environment | Chapters 01-07; chapter 03 has an explicit fresh-only initialization branch |
| Personal Windows/Linux development outside the company network | [08-local-development.md](08-local-development.md); uses separate test databases and the local Docling container |
| Converter stopped, `/tmp` disappeared, or workspace restarted | [04-temporary-docling.md](04-temporary-docling.md), then [07-recovery-and-maintenance.md](07-recovery-and-maintenance.md) |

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
