# Graph Schema Reference

This project uses a Neo4j dependency graph seeded from Cypher.

## Nodes

- Nodes use the `System` label.
- Each system is uniquely identified by `systemId`.
- Seeded systems also have:
  - `displayName`: human-readable system name.
  - `systemType`: usually `Internal` or `External`.
- The database enforces `System.systemId` uniqueness.
- The database has an index on `System.systemType`.

## Relationships

- Relationships use the directed `AFFECTS` type.
- Shape: `(source:System)-[:AFFECTS]->(target:System)`.
- Direction matters: if `source` has an outage/problem/change, `target` may be affected.
- Relationship properties:
  - `protocol`: dependency/interface type, such as `HTTPS`, `gRPC`, `Kafka`, `AMQP`, `JDBC`, `SFTP`, `SQL`, `OIDC`, `SAML`, `mTLS`, `SMTP`, `SMPP`, or `Webhook`.
  - `propagate`: boolean controlling multi-hop blast-radius traversal.

## Propagation Semantics

- Direct one-hop affected targets are included even when `propagate` is `false`.
- For multi-hop impact/root-cause traversal, the path may continue only through relationships where `propagate = true`.
- If `propagate` is missing in app queries, treat it as `true`.

## Query Semantics

- Impact analysis follows outgoing `AFFECTS` relationships from the failed/down system to downstream systems.
- Root-cause analysis follows incoming/upstream `AFFECTS` paths into the failed system.
- Root-cause results include `minHops`; lower values are closer upstream candidates.
- Downstream graph previews show direct one-hop outgoing `AFFECTS` edges.
- Protocol lookup matches relationship `protocol` case-insensitively.
- System type lookup matches `systemType` case-insensitively.

## Prompt Schema Block

Use this block in graph-agent prompts when the model needs schema context:

```js
"Graph schema:",
"- Nodes use the Neo4j label System.",
"- Each System node is identified by systemId.",
"- System nodes may have displayName and systemType.",
"- systemType is usually Internal or External.",
"- Relationships use the directed AFFECTS type: (source:System)-[:AFFECTS]->(target:System).",
"- A directed AFFECTS relationship from A to B means B may be affected if A is down, degraded, or changed.",
"- Relationship properties include protocol and propagate.",
"- protocol stores the dependency/interface type, such as HTTPS, gRPC, Kafka, AMQP, JDBC, SFTP, SQL, OIDC, SAML, mTLS, SMTP, SMPP, or Webhook.",
"- propagate controls transitive impact.",
"- Direct one-hop affected targets are included even when propagate=false.",
"- Multi-hop impact/root-cause traversal may continue only through relationships where propagate=true.",
"- If propagate is missing, treat it as true.",
"- Impact analysis follows outgoing AFFECTS relationships from the failed/down system to downstream affected systems.",
"- Root-cause analysis follows incoming/upstream AFFECTS paths into the failed system.",
"- Root-cause results return candidate upstream systems and minHops, where lower minHops means a closer upstream candidate.",
"- Downstream graph preview returns direct one-hop outgoing AFFECTS edges only.",
```
