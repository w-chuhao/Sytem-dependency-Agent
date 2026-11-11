# Install, start, and verify the application

This guide assumes company access is already available and you are taking over
the shared company repository in Coder. Start at its project root, preserve
working private configuration and retained data, then configure missing inputs,
prepare Docling, start services and verify the application. Use the fresh-test
branch only for an intentionally empty test environment.

Use the [initial setup checklist](../initial-setup.md) for a short route through
these chapters. Use [code changes and recovery commands](../code-changes.md)
for later builds, backfills, refresh and deliberate clearing.

## Choose company setup, local development, or recovery

| Your situation | Follow |
| --- | --- |
| Taking over the existing company Coder workspace/data | Chapters 01-07, using the **retained-data** database path |
| New company Coder workspace with a verified backup | Chapters 01-07, restore the approved volumes/cluster first; do not initialize replacement stores |
| Genuinely new empty company test environment | Chapters 01-07; chapter 03 has an explicit fresh-only initialization branch |
| Personal Windows/Linux development outside the company network | [Local development setup](08-local-development.md); uses separate test databases and the local Docling container |
| Converter stopped, `/tmp` disappeared, or workspace restarted | [Docling installation and recovery](04-docling-installation-and-recovery.md), then [Service restart and recovery](07-recovery-and-maintenance.md) |
| Apply compatible chunking changes to existing documents | Use [stored-document refresh](../company/operations.md#understand-stored-document-refresh-and-handle-failures); no manual re-upload or routine clearing |

Here, **company local setup** means running the company stack on the Coder host with host networking. It is different from the top-level Windows development stack. The temporary `/tmp` Docling manager is Linux-only and belongs to the company setup. Windows Docker Compose uses a pinned converter container instead.

## Follow the setup chapters

1. [Open the shared repository, check storage, and retain configuration](01-prerequisites-and-ca.md).
2. [Configure private environment files and AI models](02-configuration.md).
3. [Build images and prepare existing or empty test databases](03-company-containers-and-databases.md).
4. [Install Docling, add model files, and recover the converter](04-docling-installation-and-recovery.md).
5. [Start OpenSearch, configure its certificate, and populate indexes](05-opensearch.md).
6. [Start the application and test the main workflows](06-testing-and-first-use.md).
7. [Restart services, troubleshoot failures, and plan rollback](07-recovery-and-maintenance.md).
8. [Run the isolated local development stack](08-local-development.md).
9. [Preserve setup rules when adding or changing features](09-setup-principles-and-feature-checklist.md).

The numbering groups the subjects. Chapter 03 first directs you to chapter 04 to generate Docling's runtime env before Compose is parsed, then builds images and starts only databases. Chapter 05 creates OpenSearch's CA file, and chapter 06 starts the app/workers. Starting everything at the beginning can turn a missing CA-file bind source into a directory and prevents reliable diagnosis.

## Use the approved company build files

Use the approved company frontend/backend Dockerfiles, Nexus settings, private
environment files, and certificates. The generic local Dockerfiles do not carry
the company build configuration. See [source code and update process](../company/source-code-and-update-process.md)
for the source boundaries and future update procedure.

## Check that setup is complete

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
