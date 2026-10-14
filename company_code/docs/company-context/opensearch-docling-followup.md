# OpenSearch and Docling follow-up — 2026-10-06

Docling follow-up has advanced to the October 9 R8 source candidate; see
[current progress](../../../docs/company-context/current-session-2026-10-09.md). The temporary host converter
was chosen; earlier API-container/image options below are historical alternatives.
The production rollout remains unconfirmed, and OpenSearch availability remains open.

At this October 6 checkpoint, the user paused the Docling discussion and asked to remember it for next time.
This is a discussion checkpoint, not a deployment record.

## Confirmed by the user

- Company Nexus `public-pypi-pxy` contains `opensearch-py==3.2.0`, a Python client wheel, not the OpenSearch server.
- The user found an OpenSearch project with manifests and tags under `public-docker-pxy`. Its exact image path, server-versus-Dashboards identity, version, and pull command have not been supplied.
- No shared internal OpenSearch endpoint has been established. Availability of a package or image does not prove a running shared service.

## Where to resume

- Help locate Docling in company Nexus: search container repositories for `docling-serve`, `docling-serve-cpu`, or `docling-project`; search PyPI for `docling`.
- Official upstream service image references include `ghcr.io/docling-project/docling-serve` and `quay.io/docling-project/docling-serve`. Use company-approved Nexus references for deployment; the existing Docker proxy may not proxy these registries.
- Explain the choice between running Docling as a separate API container and installing the Python library in the backend/worker image. A separate server is optional for Docling.
- Establish approved internal availability of required model artifacts and offline configuration; do not assume the container includes every model.
- The user is concerned about Coder disk and RAM costs. Check resources and shared-service availability before choosing deployment.
- OpenSearch can be added before Docling using existing extracted evidence chunks. Keep Postgres authoritative for source/access/lifecycle and memory records, and Neo4j authoritative for dependencies.

No images were pulled, packages installed, code changed, or services deployed during this discussion.

References: [Docling Serve](https://github.com/docling-project/docling-serve/blob/main/README.md), [Docling offline setup](https://docling-project.github.io/docling/usage/advanced_options/).
