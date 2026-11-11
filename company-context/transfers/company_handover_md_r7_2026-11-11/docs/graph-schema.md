# Graph Schema Reference

Neo4j is the source of truth for the dependency graph.

## Nodes

Nodes use the `System` label and contain only:

- `systemId`: immutable stable ID used by APIs, graph actions, and relationships.
- `name`: globally unique human-readable node name.
- `normalizedName`: lowercase alphanumeric comparison key with a uniqueness constraint.
- `systemType`: either `Internal` or `External`.

New IDs are collision-checked slugs derived from names. Existing IDs are never
changed by imports or schema migration.

## Relationships

Relationships use `(source:System)-[:AFFECTS]->(target:System)`. Source-to-target
means the target may be affected when the source is down, degraded, or changed.
The only stored relationship property is `propagate`.

- Direct targets are returned even when `propagate=false`.
- Multi-hop traversal continues only through relationships where `propagate=true`.
- Legacy relationships without the property are treated as `true` and backfilled by migration.

## CSV Import

```csv
source_node_name,source_node_type,target_node_name,target_node_type,propagate
Payment Application,Internal,Payment Web Portal,Internal,true
Payment Database,Internal,Payment Application,,true
```

- Source name and type are required.
- A blank target is a node-only row; target type and propagate must be blank.
- An existing target may omit type. A supplied conflicting type blocks apply.
- A new target requires type and a strict boolean propagate value.
- Exact and normalized target names resolve automatically.
- A typo within two edits resolves only when exactly one candidate qualifies.
- Multiple typo candidates and partial matches block apply and are shown in preview.
- Preview and apply use the same validation path; any invalid row prevents all writes.
- Transitional legacy CSV columns are accepted but deprecated metadata is ignored.

## Migration

Run `python backend/migrations/migrate_simplified_graph_schema.py` for a dry-run
audit. It reports missing names, invalid types, and normalized-name collisions.
The `--apply` form runs only after a clean audit, backfills canonical properties,
removes deprecated properties, and adds the normalized-name uniqueness constraint.
