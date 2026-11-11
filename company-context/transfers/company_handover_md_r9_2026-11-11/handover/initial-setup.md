# Set up the company application: checklist

## Choose the setup step you need

Assume company access is already arranged. Open the shared company repository
in Coder and run these steps from its root, in the order described below.
The [code changes guide](code-changes.md) covers updates after installation.

| When | Concrete example | Main commands |
| --- | --- | --- |
| Before setup | A new Coder workspace has the project checkout, but you do not yet know whether its old database volumes are attached. | `pwd`, `git status --short`, `podman ps -a`, `podman volume ls` |
| Prepare document conversion | The converter is stopped after the workspace was created, so document uploads would fail. | `bash scripts/company/docling-runtime.sh start`, `status`, `smoke` |
| Start databases | The retained Postgres and Neo4j volumes are verified, but their containers are not running. | Build and start `postgres` and `neo4j`, then check Postgres readiness. |
| Empty test database only | You deliberately created a separate empty test database and confirmed it has no application tables. | Apply backend/memory SQL, then evidence SQL using the schema procedure in chapter 03. |
| Existing database needs an upgrade | The retained evidence database is missing the parent-passage table, but already contains uploaded documents. | Review the matching SQL migration, then preview and apply `parent_backfill` if needed. |
| Start the app | Databases, Docling and the OpenSearch CA are ready, but the API and UI have not been started. | Build `backend` and `frontend`, then start search, backend, workers and frontend in order. |
| Existing records need search indexes | Uploaded document rows and reviewed memories exist in Postgres, but a new OpenSearch index has no results. | Preview then apply the evidence and memory `opensearch_backfill` commands. |

Use this to take over an existing deployment or set up the shared repository
on another company Coder workspace. Follow the
[ordered setup guide](setup-instructions/README.md) for source authority,
CA/Nexus setup, private settings, retained-volume inspection, PostgreSQL 18,
and functional acceptance. The local Windows stack has a separate
[development setup](setup-instructions/08-local-development.md).

## Use the company checkout for these steps

Use the company checkout with approved build files and private settings.
See [source code and update process](company/source-code-and-update-process.md) for update practices.

## 1. Verify the checkout and existing data volumes

Follow [repository takeover and storage checks](setup-instructions/01-prerequisites-and-ca.md), then
[inspect retained volumes or choose the isolated fresh-test path](setup-instructions/03-company-containers-and-databases.md#2-choose-existing-data-volumes-or-isolated-empty-test-volumes).
If a retained store is missing, locate it or restore a verified backup before proceeding.

## 2. Prepare Docling and the OpenSearch CA

Use [Docling installation and verification](setup-instructions/04-docling-installation-and-recovery.md#2-start-docling-and-install-missing-dependencies)
to generate the runtime environment before Compose is parsed. Qualify PDF/OCR
separately if needed. After database setup, follow [OpenSearch startup and CA setup](setup-instructions/05-opensearch.md)
before starting app consumers.

## 3. Initialize an empty test database or migrate existing data

Follow [database setup](setup-instructions/03-company-containers-and-databases.md)
for image builds, retained PostgreSQL 18 inspection or explicit empty-test
bootstrap, Neo4j startup, and conditional SQL application. Existing stores need
reviewed additive migrations; the fresh schemas are only for empty test databases.

## 4. Start the application and verify search

Use [application startup](setup-instructions/06-testing-and-first-use.md#1-verify-prerequisites-and-start-backend-workers-and-frontend),
then [search population and verification](setup-instructions/05-opensearch.md#5-populate-parent-links-and-search-indexes-from-postgres).
Finish the graph, upload, search, and chat checks in chapter 06. Backend health
alone does not establish a working installation.
