# Graph Schema Reference

This project uses Neo4j as the source of truth for dependency graph data.

## Nodes

- Nodes use the `System` label.
- Each system is identified by stable `systemId`.
- System nodes may include:
  - `displayName`: human-readable system name.
  - `systemType`: classification such as `Internal` or `External`.
  - `tier`: runtime tier such as `web`, `app`, `database`, `queue`,
    `external`, or `customer`.
  - `componentKind`: technical kind such as `postgres`, `fastapi_service`,
    `spring_service`, `kafka_topic`, or `external_api`.
  - `ownerDomain`: business or ownership domain such as `payment`, `order`,
    `inventory`, or `platform`.
- `systemId` is the stable ID used by backend responses and frontend graph
  actions for selection, inspection, fit, and highlighting.
- The database should enforce `System.systemId` uniqueness.
- The database should index `System.systemType` for type filters.

## Relationships

- Relationships use the directed `AFFECTS` type.
- Shape: `(source:System)-[:AFFECTS]->(target:System)`.
- Direction matters: if `source` is down, degraded, or changed, `target` may be
  affected.
- In a three-tier stack, failure-impact edges usually point
  `database -> app -> web`. Request/call direction is a separate concept and is
  not what `AFFECTS` stores.
- Relationship properties:
  - `protocol`: dependency/interface type, such as `HTTPS`, `gRPC`, `Kafka`,
    `AMQP`, `JDBC`, `SFTP`, `SQL`, `OIDC`, `SAML`, `mTLS`, `SMTP`, `SMPP`, or
    `Webhook`.
  - `interactionType`: dependency category such as `sync_api_call`,
    `database_dependency`, `event_publish_consume`, `file_transfer`, or
    `authentication_dependency`.
  - `impact`: expected failure impact such as `critical`, `degraded`,
    `non_blocking`, or `informational`.
  - `propagate`: boolean controlling multi-hop traversal.
  - `reason`: short human explanation for why source failure may affect target.

## CSV Import Shape

The CSV importer supports incremental graph updates. Every row creates or
updates the source `System` node. If `target_system_id` is present, the same row
also creates or updates one directed `AFFECTS` edge from the source to an
existing target node or to a node planned as a `source_system_id` elsewhere in
the same CSV import batch.

Recommended headers:

```csv
source_system_id,source_display_name,source_system_type,source_tier,source_component_kind,source_owner_domain,target_system_id,protocol,interaction_type,impact,propagate,reason
```

Three-row system example:

```csv
AUTH_WEB,Auth Web Portal,Internal,web,frontend,auth,,,,,,
AUTH_APP,Auth Application,Internal,app,service,auth,ORDER_APP,https,sync_api_call,critical,true,Order app depends on auth app for login and session validation
AUTH_DB,Auth Database,Internal,database,postgres,auth,AUTH_APP,jdbc,database_dependency,critical,true,Auth app requires auth database for user sessions and credentials
```

Edge rows require a target node plus `protocol`, `interaction_type`, `impact`,
and `propagate`. The target must already exist in Neo4j or appear as a
`source_system_id` somewhere in the same CSV. Target metadata columns from older
CSVs are accepted as input aliases for preview compatibility, but normal imports
do not update target node metadata from dependency rows.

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
"- System nodes may have displayName, systemType, tier, componentKind, and ownerDomain.",
"- systemType is usually Internal or External.",
"- tier describes runtime tier, such as web, app, database, queue, external, or customer.",
"- componentKind describes the technical component kind, such as postgres, fastapi_service, spring_service, kafka_topic, or external_api.",
"- ownerDomain describes business or team ownership, such as payment, order, inventory, or platform.",
"- Relationships use the directed AFFECTS type: (source:System)-[:AFFECTS]->(target:System).",
"- A directed AFFECTS relationship from A to B means B may be affected if A is down, degraded, or changed.",
"- Relationship properties include protocol, interactionType, impact, propagate, and reason.",
"- protocol stores the dependency/interface type, such as HTTPS, gRPC, Kafka, AMQP, JDBC, SFTP, SQL, OIDC, SAML, mTLS, SMTP, SMPP, or Webhook.",
"- interactionType stores the dependency category, such as sync_api_call, database_dependency, event_publish_consume, file_transfer, or authentication_dependency.",
"- impact stores expected failure impact, such as critical, degraded, non_blocking, or informational.",
"- propagate controls transitive impact.",
"- reason stores a short human explanation for why source failure may affect target.",
"- Direct one-hop affected targets are included even when propagate=false.",
"- Multi-hop traversal may continue only through relationships where propagate=true.",
"- If propagate is missing, treat it as true.",
"- Impact analysis follows outgoing AFFECTS relationships from the failed/down system to downstream affected systems.",
"- Root-cause analysis follows incoming/upstream AFFECTS paths into the failed system.",
"- Root-cause results return candidate upstream systems and minHops, where lower minHops means a closer upstream candidate.",
"- Downstream graph preview returns direct one-hop outgoing AFFECTS edges only.",
"- Backend graph responses should preserve stable IDs for frontend graph selection, inspection, fit, and highlighting.",
```
