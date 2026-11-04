# Understand the dependency graph in Neo4j

[Back to handbook](../README.md)

## Read dependency direction and potential failure impact

Neo4j owns the dependency model. A directed edge is stored as:

```text
(source:System)-[:AFFECTS]->(target:System)
```

The direction is **failure impact**: a problem or change at source may affect target. For example, `Payment Database -> Payment Application -> Payment Portal` means a database problem can affect the application and then the portal. This can be the reverse of the direction in which application requests are sent. Establish direction before importing company dependency data.

Downstream queries answer what the selected system may affect. Upstream queries identify structural systems that could affect it. A returned upstream candidate is not a confirmed cause of a live incident.

## Local graph schema: systems, IDs, and propagation

The current [graph schema](../../docs/graph-schema.md) defines `System` nodes with:

| Property | Meaning |
| --- | --- |
| `systemId` | Immutable API/UI identity; preserve existing values |
| `name` | Globally unique human-readable name |
| `normalizedName` | Lowercase alphanumeric comparison key, with uniqueness constraint |
| `systemType` | `Internal` or `External` |

New IDs are collision-checked slugs derived from names. Renaming/import normalization must not silently regenerate existing identities. Evidence, memory and chat-driven graph actions reference these IDs.

The canonical local relationship stores `propagate`. A direct target is included even when that edge has `propagate=false`; traversal beyond a nonpropagating hop must stop. Legacy missing values are treated as true and can be backfilled by the schema migration. Tests should cover direct, transitive, missing-property, cycle and duplicate-path behavior.

## Preserve the company CSV and protocol format

The company snapshot still accepts `protocol` in CSV fields and maps legacy protocol properties from relationships. Its Neo4j repository and operational field catalogue include protocol compatibility. The local canonical five-column CSV and simplified relationship model therefore cannot be assumed to describe every live company path.

Before changing company graph behavior, compare the live CSV fields/service, graph repository, query module and UI expectations. Preserve protocol compatibility until a deliberate migration is reviewed. Do not run a local migration that removes deprecated properties over a company graph merely because this handbook describes the simplified target.

## How company impact and upstream traversal are bounded

The company graph repository uses bounded reachability.
`repositories/graph_reachability.py` replaces unbounded path enumeration for
`listAffectedSystems` and `listRootCauses` with a bounded edge read and
breadth-first traversal. It preserves direct neighbors regardless of propagation,
requires every edge on longer paths to propagate, and reports minimum positive
hop counts upstream. Cycles and alternate propagating routes must retain their
existing meaning.

The Neo4j edge read has a 15-second server timeout and refuses graphs above
100,000 edges rather than returning partial impact as complete. Use company `test_graph_reachability.py` plus actual Neo4j and UI checks
when changing traversal; measure runtime performance on representative graphs.

## CSV fields, validation, preview, and apply

Local canonical example:

```csv
source_node_name,source_node_type,target_node_name,target_node_type,propagate
Payment Database,Internal,Payment Application,Internal,true
Payment Application,Internal,Payment Portal,External,true
Reporting Service,Internal,,,
```

For the company snapshot's six-column parser, a representative equivalent is:

```csv
source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate
Payment Database,Internal,Payment Application,Internal,TCP,true
Payment Application,Internal,Payment Portal,External,HTTPS,true
```

These are fictional examples. Obtain the current template from the deployed UI/parser rather than using one format blindly across environments.

Source name/type are required. A blank target represents a node-only row. Existing targets may omit type; conflicting supplied types block apply. A new target requires a valid type and strict boolean propagation value. Exact and normalized names can resolve automatically; a unique typo within two edits can resolve, while ambiguity and partial matches must block apply and show candidates. Targets may also refer to nodes planned elsewhere in the same batch.

`POST /api/import/csv` accepts a JSON payload with `csvText`, `filename`, and `apply`, or supported raw CSV/text input. Preview uses `apply=false`; explicit application uses `apply=true`. Both must run consistent validation. An invalid batch must not partially write valid rows.

## Find graph code and schema migration instructions

- [Graph routes](../../backend/app/api/graph_routes.py): HTTP boundary.
- [Graph service](../../backend/app/services/graph/dependency_graph_service.py): graph payload and domain behavior.
- [Resolver](../../backend/app/services/graph/system_reference_resolver.py): real-ID resolution, ambiguity and optional reranking of actual candidates.
- [Repository](../../backend/app/repositories/neo4j_graph_repository.py) and [queries](../../backend/app/repositories/graph_queries.py): access and mapping.
- [Company repository](../../company-context/company_code/backend/app/repositories/neo4j_graph_repository.py): inspect compatibility before company changes.

For schema normalization, use the [audit and migration instructions](../code-changes.md#clear-test-data-or-migrate-the-graph-deliberately).
The audit reports collisions, invalid types, and missing names. Establish that
the intended schema matches the company branch before considering apply.

## Preserve graph volumes and existing passwords

Company graph data uses `cs-innovation_htx-neo4j-data`; logs use `cs-innovation_htx-neo4j-logs`. The current Neo4j image uses direct Java startup because the usual launcher/admin tooling had issues under rootless Podman. The persistent-volume authentication procedure uses interactive Cypher Shell for fresh-volume password setup.

Existing data-volume authentication wins over initialization variables. Changing `NEO4J_PASSWORD` does not reset the stored password. The recorded apparently fresh graph does not prove older graph data was recovered. Inventory and inspect volumes before any recovery action; preserve names and underlying Podman storage.
