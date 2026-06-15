# Graph Schema Reference

This project uses Neo4j as the source of truth for dependency graph data.

## Nodes

- Nodes use the `System` label.
- Each system is identified by stable `systemId`.
- System nodes may include:
  - `displayName`: human-readable system name.
  - `systemType`: classification such as `Internal` or `External`.
- `systemId` is the stable ID used by backend responses and frontend graph
  actions for selection, inspection, fit, and highlighting.
- The database should enforce `System.systemId` uniqueness.
- The database should index `System.systemType` for type filters.

## Relationships

- Relationships use the directed `AFFECTS` type.
- Shape: `(source:System)-[:AFFECTS]->(target:System)`.
- Direction matters: if `source` is down, degraded, or changed, `target` may be
  affected.
- Relationship properties:
  - `protocol`: dependency/interface type, such as `HTTPS`, `gRPC`, `Kafka`,
    `AMQP`, `JDBC`, `SFTP`, `SQL`, `OIDC`, `SAML`, `mTLS`, `SMTP`, `SMPP`, or
    `Webhook`.
  - `propagate`: boolean controlling multi-hop traversal.

## Propagation Semantics

- Direct one-hop affected targets are included even when `propagate` is
  `false`.
- Multi-hop traversal may continue only through relationships where
  `propagate = true`.
- App queries treat missing `propagate` as `true`.
- `propagate=false` stops continuation beyond that relationship; it does not
  hide the direct target.

## Query Semantics

- Impact analysis follows outgoing `AFFECTS` relationships from the failed or
  degraded system to downstream systems.
- Root-cause analysis follows incoming/upstream `AFFECTS` paths into the failed
  system.
- Root-cause results include `minHops`; lower values are closer upstream
  candidates.
- Downstream graph previews show direct one-hop outgoing `AFFECTS` edges.
- Protocol lookup matches relationship `protocol` case-insensitively.
- System type lookup matches `systemType` case-insensitively.
- Broad graph responses should include enough stable node and edge IDs for the
  frontend to select, inspect, fit, and highlight affected graph elements.

## Prompt Schema Block

Use this block in graph-agent prompts when the model needs schema context:

```js
"Graph schema:",
"- Nodes use the Neo4j label System.",
"- Each System node is identified by stable systemId.",
"- System nodes may have displayName and systemType.",
"- systemType is usually Internal or External.",
"- Relationships use the directed AFFECTS type: (source:System)-[:AFFECTS]->(target:System).",
"- A directed AFFECTS relationship from A to B means B may be affected if A is down, degraded, or changed.",
"- Relationship properties include protocol and propagate.",
"- protocol stores the dependency/interface type, such as HTTPS, gRPC, Kafka, AMQP, JDBC, SFTP, SQL, OIDC, SAML, mTLS, SMTP, SMPP, or Webhook.",
"- propagate controls transitive impact.",
"- Direct one-hop affected targets are included even when propagate=false.",
"- Multi-hop traversal may continue only through relationships where propagate=true.",
"- If propagate is missing, treat it as true.",
"- Impact analysis follows outgoing AFFECTS relationships from the failed/down system to downstream affected systems.",
"- Root-cause analysis follows incoming/upstream AFFECTS paths into the failed system.",
"- Root-cause results return candidate upstream systems and minHops, where lower minHops means a closer upstream candidate.",
"- Downstream graph preview returns direct one-hop outgoing AFFECTS edges only.",
"- Backend graph responses should preserve stable IDs for frontend graph selection, inspection, fit, and highlighting.",
```
