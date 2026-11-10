# 09. Preserve setup rules when adding or changing features

[Setup index](README.md)

## Preserve these configuration and data rules

- Retain approved Nexus/package settings and company CA trust.
- Keep database, search, and upload data on persistent named volumes.
- Treat host Docling under `/tmp` as recoverable software, separate from stored data.
- Match PostgreSQL images to the retained cluster major version.
- Match embedding models/dimensions to the stored vector contract.
- Initialize only empty stores; migrate retained stores with reviewed scripts.
- Start stores/converter before consumers and mount certificates as regular files.
- Validate document and memory search separately, including backend diagnostics.

## Document and verify each new feature

Document entry points, configuration, ownership, startup requirements, user flow,
tests, and recovery. Identify consumers needing recreation and whether existing
evidence needs processing refresh or only search reindexing.

Preserve explicit CSV apply, source/memory review, stable graph IDs, citations,
and read-only investigation tools. Add operational integrations through backend
services with bounded queries and visible failures.

## Plan the remaining operational improvements

Expand backup/restore drills, readiness, request correlation, queue visibility,
capacity planning, and retention policies. Pair telemetry/discovery connectors
with scoped credentials, freshness, and diagnostics. See the
[future plan](../roadmap/future-platform.md) for the delivery sequence.
