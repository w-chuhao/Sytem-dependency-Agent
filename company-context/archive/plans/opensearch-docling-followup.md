# OpenSearch and Docling follow-up — 2026-10-06

> Historical checkpoint. The October 16 R22 candidate now implements the
> uploaded-evidence OpenSearch path and places an OpenSearch 3.6.0 service in
> the main company Compose file. See
> [the October 20 handover](../sessions/current-session-2026-10-20.md). A live shared search
> now reports OpenSearch for documents and memories; corpus completeness and
> retrieval quality still need broader verification.

Docling follow-up has advanced to the October 9 R8 source candidate; see
[current progress](../sessions/current-session-2026-10-09.md). The temporary host converter
was chosen; earlier API-container/image options below are historical alternatives.
The production rollout was unconfirmed at this checkpoint.

At this October 6 checkpoint, the user paused the Docling discussion and asked to remember it for next time.
This is a discussion checkpoint, not a deployment record.

## Confirmed by the user

- Company Nexus `public-pypi-pxy` contains `opensearch-py==3.2.0`, a Python client wheel, not the OpenSearch server.
- The October 14 Nexus browse image shows the **server** image
  `opensearchproject/opensearch` under `public-docker-grp`, with tags including
  `2.19.0`, `3.5.0` and `3.6.0`. This establishes a candidate image reference,
  not a successful pull or running cluster. The separate `opensearch-py`
  package under `public-pypi-pxy` is only a client.
- No shared internal OpenSearch endpoint had been established at this
  checkpoint. Availability of a package or image did not prove a running
  service. The later evidence R22 implementation pins the main-Compose service
  to `3.6.0`; live capacity, TLS, Podman Compose, and vector-index validation
  remain required.

## Where to resume

- Help locate Docling in company Nexus: search container repositories for `docling-serve`, `docling-serve-cpu`, or `docling-project`; search PyPI for `docling`.
- Official upstream service image references include `ghcr.io/docling-project/docling-serve` and `quay.io/docling-project/docling-serve`. Use company-approved Nexus references for deployment; the existing Docker proxy may not proxy these registries.
- Explain the choice between running Docling as a separate API container and installing the Python library in the backend/worker image. A separate server is optional for Docling.
- Establish approved internal availability of required model artifacts and offline configuration; do not assume the container includes every model.
- The user is concerned about Coder disk and RAM costs. Check resources and shared-service availability before choosing deployment.
- OpenSearch can be added before Docling using existing extracted evidence chunks. Keep Postgres authoritative for source/access/lifecycle and memory records, and Neo4j authoritative for dependencies.

No images were pulled, packages installed, code changed, or services deployed during this discussion.

References: [Docling Serve](https://github.com/docling-project/docling-serve/blob/main/README.md), [Docling offline setup](https://docling-project.github.io/docling/usage/advanced_options/).
