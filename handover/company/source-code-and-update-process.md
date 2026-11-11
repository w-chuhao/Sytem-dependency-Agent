# Choose the correct source code and deliver changes

[Back to handbook](../README.md)

## Company checkout, local development, and reference snapshot

Company access is assumed. Open the shared company repository in Coder; its
root contains `compose.yaml`, `backend/`, `frontend/` and `scripts/company/`.
Use that checkout for builds and operations. For an existing deployment, preserve
working private settings, company-approved Dockerfiles/Nexus/CA configuration
and retained volumes while merging intended source updates. Start with the
[takeover setup guide](../setup-instructions/README.md).

In this Windows parent workspace, top-level `backend/` and `frontend/` are the
local development app; `company-context/company_code/` is the separate company
reference. In the shared company checkout, its own backend/frontend are the
company application. Do not substitute the local development stack for it.

Company integrations include host Docling, stored-document refresh, bounded
session context, and graph reachability. Local provider clients and networking
can differ; inspect the owning source tree when extending a component.

## Prepare and deliver a code change

1. Identify the owning API, service, repository, worker, or frontend component.
2. Compare intended edits with the company checkout. Preserve unrelated changes,
   approved Nexus/CA build settings, and private configuration.
3. Implement a focused change with compatible data contracts and relevant tests.
4. Follow the [update guide](../code-changes.md) to rebuild affected consumers.
5. Check a representative user flow and retain a rollback path.

For manual delivery to NGINe Coder, copy/paste selected files or their contents
into matching remote paths. ZIP upload is unavailable. Keep secrets, uploaded
sources, certificates, model assets, and runtime records outside source packages.

## Decide whether to rebuild, recreate, migrate, or refresh

| Change | Operation |
| --- | --- |
| Frontend code | Build and recreate frontend |
| Backend/worker code | Build shared image; recreate API and both workers |
| Environment settings | Recreate affected consumers |
| Durable database contract | Back up and apply a reviewed migration |
| Extraction/chunking/embedding | Update code, then preview/apply document refresh |
| Search projection | Reindex/backfill authoritative records |
| Converter dependency lock | Rebuild host Docling and smoke test |

Preserve named data/upload volumes. Target maintenance with source IDs, scoped
refresh, and projection repair.

## Update the documentation when behavior changes

Update the feature chapter when behavior changes, setup when configuration
changes, and operations when recovery changes. Keep future capabilities in the
[roadmap](../roadmap/future-platform.md). Historical delivery records remain in
the company archive and ledger, separate from this operating handbook.
