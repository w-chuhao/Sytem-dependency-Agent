from collections.abc import Callable
from typing import Any

from ..core.neo4j import get_session
from ..utils.plain_value import to_plain_value
from .graph_queries import (
    GET_AFFECTED_QUERY,
    GET_DOWNSTREAM_QUERY,
    GET_EDGES_BY_PROTOCOL_QUERY,
    GET_FULL_EDGES_QUERY,
    GET_FULL_NODES_QUERY,
    GET_PROTOCOLS_QUERY,
    GET_ROOT_CAUSES_QUERY,
    GET_SYSTEM_BY_ID_QUERY,
    GET_SYSTEM_CANDIDATES_QUERY,
    GET_SYSTEMS_BY_IDS_QUERY,
    GET_SYSTEM_TYPES_QUERY,
    GET_SYSTEMS_BY_TYPE_QUERY,
    GET_SYSTEMS_QUERY,
    MERGE_EDGE_QUERY,
    MERGE_SYSTEM_QUERY,
    UPSERT_DEPENDENCY_ROW_QUERY,
    UPSERT_SYSTEM_NODE_QUERY,
)

OMITTED_NODE_PROPERTIES = {"environment"}
GENERIC_NODE_FIELDS = {
    "systemId": "node.systemId",
    "displayName": "node.displayName",
    "systemType": "node.systemType",
    "tier": "node.tier",
    "componentKind": "node.componentKind",
    "ownerDomain": "node.ownerDomain",
}
GENERIC_REL_FIELDS = {
    "protocol": "coalesce(rel.protocol, rel.protocal)",
    "interactionType": "rel.interactionType",
    "impact": "rel.impact",
    "propagate": "coalesce(rel.propagate, true)",
    "reason": "rel.reason",
}
NODE_GROUP_FIELDS = {"systemType", "tier", "componentKind", "ownerDomain"}
EDGE_GROUP_FIELDS = {"protocol", "interactionType", "impact", "propagate"}


# Extracts a field from Neo4j records that may expose dict or object access.
def _record_value(record: Any, key: str) -> Any:
    if isinstance(record, dict):
        return record[key]

    if hasattr(record, "get"):
        return record.get(key)

    return record[key]


# Materializes Neo4j query results as a list of records.
def _result_records(result: Any) -> list[Any]:
    if hasattr(result, "records"):
        return list(result.records)

    return list(result)


# Accumulates unique nodes and edges for downstream graph responses.
class DownstreamGraphProjection:
    def __init__(self, root_system_id: str):
        self.root_system_id = root_system_id
        self.nodes: dict[str, dict[str, Any]] = {}
        self.edges: dict[str, dict[str, Any]] = {}

    # Adds the nodes and relationships from one Neo4j path into the projection.
    def add_path(self, path: Any) -> None:
        if not path:
            return

        for start, relationship, end in self._iter_path_segments(path):
            self._add_relationship(start, relationship, end)

    # Yields path triples across Neo4j driver versions and test doubles.
    def _iter_path_segments(self, path: Any) -> list[tuple[Any, Any, Any]]:
        if hasattr(path, "segments"):
            return [
                (segment.start, segment.relationship, segment.end)
                for segment in path.segments
            ]

        nodes = list(getattr(path, "nodes", []) or [])
        relationships = list(getattr(path, "relationships", []) or [])
        return [
            (nodes[index], relationship, nodes[index + 1])
            for index, relationship in enumerate(relationships)
            if index + 1 < len(nodes)
        ]

    # Adds one relationship triple to the projection if both endpoint IDs exist.
    def _add_relationship(self, start: Any, relationship: Any, end: Any) -> None:
        start_properties = dict(start)
        end_properties = dict(end)
        relationship_properties = dict(relationship)
        source = start_properties.get("systemId")
        target = end_properties.get("systemId")
        protocol = (
            relationship_properties.get("protocol")
            or relationship_properties.get("protocal")
            or "AFFECTS"
        )

        if not source or not target:
            return

        self.nodes[source] = self._map_node(source, start_properties)
        self.nodes[target] = self._map_node(target, end_properties)
        self.edges[f"{source}->{target}"] = {
            "from": source,
            "to": target,
            "protocol": protocol,
            "interactionType": relationship_properties.get("interactionType", ""),
            "impact": relationship_properties.get("impact", ""),
            "propagate": relationship_properties.get("propagate", True),
            "reason": relationship_properties.get("reason", ""),
            "properties": {
                "source": source,
                "target": target,
                "protocol": protocol,
                **to_plain_value(relationship_properties),
            },
        }

    # Maps one path node to the same shape used by broad graph responses.
    def _map_node(self, node_id: str, properties: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": node_id,
            "properties": {
                "systemId": node_id,
                **_node_properties(properties),
            },
        }

    # Builds the final serialized representation from accumulated rows.
    def build(self) -> dict[str, list[dict[str, Any]]]:
        self.nodes.setdefault(
            self.root_system_id,
            {"id": self.root_system_id, "properties": {"systemId": self.root_system_id}},
        )
        return {
            "nodes": list(self.nodes.values()),
            "edges": list(self.edges.values()),
        }


# Encapsulates all Neo4j read and write queries for the dependency graph.
class Neo4jGraphRepository:
    def __init__(self, session_factory: Callable[[], Any] = get_session):
        self._session_factory = session_factory

    # Executes a Cypher statement and returns materialized result records.
    def _run_records(self, query: str, params: dict[str, Any] | None = None) -> list[Any]:
        with self._session_factory() as session:
            result = session.run(query, params or {})
            return _result_records(result)

    # Executes a Cypher statement and returns the first column from each record.
    def _run_scalar_list(
        self,
        query: str,
        key: str,
        params: dict[str, Any] | None = None,
        *,
        omit_empty: bool = False,
    ) -> list[Any]:
        values = [_record_value(record, key) for record in self._run_records(query, params)]
        if omit_empty:
            return [value for value in values if value not in ("", None)]
        return values

    # System node operations.

    # Merges a system node and any submitted dependency relationships.
    def create_system_with_dependencies(self, payload: dict[str, Any]) -> dict[str, Any]:
        system_id = payload["systemId"]
        system_type = payload["systemType"]
        edges = payload.get("edges", [])

        with self._session_factory() as session:
            session.run(MERGE_SYSTEM_QUERY, {"systemId": system_id, "systemType": system_type})

            for edge in edges:
                session.run(
                    MERGE_EDGE_QUERY,
                    {
                        "systemId": system_id,
                        "targetSystemId": edge["targetSystemId"],
                        "protocol": edge["protocol"],
                        "propagate": edge["propagate"],
                    },
                )

            result = session.run(GET_SYSTEM_BY_ID_QUERY, {"systemId": system_id})
            record = _result_records(result)[0]
            return {
                "system": self._map_system(record),
                "edgeCount": len(edges),
            }

    # Returns one system node by identifier when it exists.
    def get_system_by_id(self, system_id: str) -> dict[str, Any] | None:
        records = self._run_records(GET_SYSTEM_BY_ID_QUERY, {"systemId": system_id})
        return self._map_system(records[0]) if records else None

    # Returns all known system identifiers for selectors and autocomplete.
    def list_systems(self) -> list[str]:
        return self._run_scalar_list(GET_SYSTEMS_QUERY, "systemId")

    # Returns distinct system type values from the graph.
    def list_system_types(self) -> list[str]:
        return self._run_scalar_list(GET_SYSTEM_TYPES_QUERY, "systemType", omit_empty=True)

    # Returns likely system IDs for fuzzy or partial user references.
    def list_system_candidates(self, raw_system_id: str, limit: int = 40) -> list[str]:
        query_lower = str(raw_system_id or "").lower().strip()
        if not query_lower:
            return []

        return self._run_scalar_list(
            GET_SYSTEM_CANDIDATES_QUERY,
            "systemId",
            {
                "queryLower": query_lower,
                "queryCompact": "".join(char for char in query_lower if char.isalnum()),
                "queryTokens": [
                    token
                    for token in _split_identifier_tokens(query_lower)
                    if token
                ][:8],
                "limit": int(limit) if limit > 0 else 40,
            },
        )

    # Returns systems matching the requested system type filter.
    def list_systems_by_type(self, system_type: str) -> list[str]:
        return self._run_scalar_list(
            GET_SYSTEMS_BY_TYPE_QUERY,
            "systemId",
            {"systemType": system_type},
        )

    # Groups a provided set of system IDs by stored systemType for follow-up questions.
    def group_systems_by_type(self, system_ids: list[str]) -> dict[str, Any]:
        return self._group_systems_by_property(system_ids, "systemType")

    # Groups a provided set of system IDs by stored tier for follow-up questions.
    def group_systems_by_tier(self, system_ids: list[str]) -> dict[str, Any]:
        return self._group_systems_by_property(system_ids, "tier")

    # Groups a provided set of system IDs by stored componentKind for follow-up questions.
    def group_systems_by_component_kind(self, system_ids: list[str]) -> dict[str, Any]:
        return self._group_systems_by_property(system_ids, "componentKind")

    # Groups a provided set of system IDs by stored ownerDomain for follow-up questions.
    def group_systems_by_owner_domain(self, system_ids: list[str]) -> dict[str, Any]:
        return self._group_systems_by_property(system_ids, "ownerDomain")

    # Groups a provided set of system IDs by one approved node property returned by the fixed query.
    def _group_systems_by_property(self, system_ids: list[str], property_key: str) -> dict[str, Any]:
        normalized_ids = list(dict.fromkeys(str(system_id or "").strip() for system_id in system_ids if str(system_id or "").strip()))
        if not normalized_ids:
            return {"groups": [], "count": 0, "missingSystemIds": []}

        records = self._run_records(GET_SYSTEMS_BY_IDS_QUERY, {"systemIds": normalized_ids})
        groups_by_value: dict[str, list[str]] = {}
        found_ids = set()
        for record in records:
            system_id = _record_value(record, "systemId")
            group_value = _record_value(record, property_key) or "Unknown"
            found_ids.add(str(system_id).lower())
            groups_by_value.setdefault(group_value, []).append(system_id)

        return {
            "groups": [
                {property_key: group_value, "systems": systems, "count": len(systems)}
                for group_value, systems in sorted(groups_by_value.items())
            ],
            "count": sum(len(systems) for systems in groups_by_value.values()),
            "missingSystemIds": [
                system_id for system_id in normalized_ids if system_id.lower() not in found_ids
            ],
        }

    # Relationship edge operations.

    # Merges one source system node from a CSV import row.
    def upsert_system_node(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._session_factory() as session:
            result = session.run(UPSERT_SYSTEM_NODE_QUERY, self._source_node_params(payload))
            return self._map_imported_system_node(_result_records(result)[0])

    # Merges one dependency import row into source, target, and relationship data.
    def upsert_dependency_row(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._session_factory() as session:
            result = session.run(
                UPSERT_DEPENDENCY_ROW_QUERY,
                {
                    **self._source_node_params(payload),
                    "targetSystemId": str(payload.get("targetSystemId") or "").strip(),
                    "protocol": str(payload.get("protocol") or "AFFECTS").strip() or "AFFECTS",
                    "interactionType": str(payload.get("interactionType") or "").strip(),
                    "impact": str(payload.get("impact") or "").strip(),
                    "propagate": payload.get("propagate")
                    if isinstance(payload.get("propagate"), bool)
                    else True,
                    "reason": str(payload.get("reason") or "").strip(),
                },
            )
            records = _result_records(result)
            if not records:
                raise ValueError(f'Target system "{payload.get("targetSystemId")}" does not exist.')
            return self._map_dependency_row(records[0])

    # Returns distinct dependency protocol values from graph relationships.
    def list_protocols(self) -> list[str]:
        return self._run_scalar_list(GET_PROTOCOLS_QUERY, "protocol", omit_empty=True)

    # Returns graph edges whose protocol matches the requested filter.
    def list_edges_by_protocol(self, protocol: str) -> list[dict[str, Any]]:
        records = self._run_records(GET_EDGES_BY_PROTOCOL_QUERY, {"protocol": protocol})
        return [
            {
                "fromSystem": _record_value(record, "fromSystem"),
                "toSystem": _record_value(record, "toSystem"),
                "protocol": _record_value(record, "protocol"),
                "interactionType": _record_value(record, "interactionType"),
                "impact": _record_value(record, "impact"),
                "propagate": to_plain_value(_record_value(record, "propagate")),
                "reason": _record_value(record, "reason"),
                "properties": to_plain_value(_record_value(record, "properties") or {}),
            }
            for record in records
        ]

    # Dependency traversal and graph projection operations.

    # Returns a focused downstream graph rooted at the requested system.
    def get_downstream_graph(self, system_id: str) -> dict[str, Any]:
        records = self._run_records(GET_DOWNSTREAM_QUERY, {"id": system_id})
        projection = DownstreamGraphProjection(system_id)
        for record in records:
            projection.add_path(_record_value(record, "p"))
        return projection.build()

    # Returns systems affected by propagation from the requested failed system.
    def list_affected_systems(self, system_id: str) -> list[str]:
        return self._run_scalar_list(GET_AFFECTED_QUERY, "systemId", {"id": system_id})

    # Returns possible upstream root causes for the requested failed system.
    def list_root_causes(self, system_id: str) -> list[dict[str, Any]]:
        records = self._run_records(GET_ROOT_CAUSES_QUERY, {"id": system_id})
        return [
            {
                "systemId": _record_value(record, "systemId"),
                "minHops": to_plain_value(_record_value(record, "minHops")),
            }
            for record in records
        ]

    # Returns the complete graph projection used by the frontend visualization.
    def get_full_graph(self) -> dict[str, list[dict[str, Any]]]:
        with self._session_factory() as session:
            node_result = session.run(GET_FULL_NODES_QUERY)
            edge_result = session.run(GET_FULL_EDGES_QUERY)
            return {
                "nodes": [self._map_full_node(record) for record in _result_records(node_result)],
                "edges": [self._map_full_edge(record) for record in _result_records(edge_result)],
            }

    # Runs a bounded, parameterized graph query assembled from allowlisted fields.
    def query_dependency_graph(self, payload: dict[str, Any]) -> dict[str, Any]:
        query, params = self._build_dependency_graph_query(payload)
        records = self._run_records(query, params)
        graph = self._map_dependency_graph_query_records(records)
        return self._shape_dependency_graph_query_result(payload, graph)

    # Builds read-only Cypher from normalized structured query sections.
    def _build_dependency_graph_query(self, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        params: dict[str, Any] = {"limit": payload["limit"]}
        max_depth = int(payload["maxDepth"])
        if payload.get("startSystemId"):
            params["startSystemId"] = payload["startSystemId"]
            pattern = "(start)-[rels:AFFECTS*1.." + str(max_depth) + "]->(target:System)"
            if payload.get("direction") == "upstream":
                pattern = "(target:System)-[rels:AFFECTS*1.." + str(max_depth) + "]->(start)"
            lines = [
                "MATCH (start:System)",
                "WHERE toLower(start.systemId) = toLower($startSystemId)",
                f"MATCH path = {pattern}",
                "WITH path, nodes(path) AS pathNodes, relationships(path) AS rels, start, target",
            ]
        else:
            lines = [
                "MATCH path = (source:System)-[rel:AFFECTS]->(target:System)",
                "WITH path, [source, target] AS pathNodes, [rel] AS rels, source AS start, target",
            ]

        filters = self._build_generic_filter_expressions(payload, params)
        if filters:
            lines.append("WHERE " + " AND ".join(filters))
        lines.extend(
            [
                "RETURN pathNodes AS nodes, rels AS relationships",
                "LIMIT $limit",
            ]
        )
        return "\n".join(lines), params

    def _build_generic_filter_expressions(self, payload: dict[str, Any], params: dict[str, Any]) -> list[str]:
        expressions = []
        for index, filter_item in enumerate(payload.get("systemFilters", [])):
            expressions.append(self._build_node_filter_expression(filter_item, f"systemFilter{index}", params))
        for index, filter_item in enumerate(payload.get("dependencyFilters", [])):
            expressions.append(self._build_relationship_filter_expression(filter_item, f"dependencyFilter{index}", params))
        return expressions

    def _build_node_filter_expression(self, filter_item: dict[str, Any], param_name: str, params: dict[str, Any]) -> str:
        scope = filter_item.get("scope") or "any"
        if scope == "source":
            return self._filter_expression(filter_item, "start", GENERIC_NODE_FIELDS, param_name, params)
        if scope == "target":
            return self._filter_expression(filter_item, "target", GENERIC_NODE_FIELDS, param_name, params)
        return (
            "any(node IN pathNodes WHERE "
            + self._filter_expression(filter_item, "node", GENERIC_NODE_FIELDS, param_name, params)
            + ")"
        )

    def _build_relationship_filter_expression(self, filter_item: dict[str, Any], param_name: str, params: dict[str, Any]) -> str:
        return (
            "all(rel IN rels WHERE "
            + self._filter_expression(filter_item, "rel", GENERIC_REL_FIELDS, param_name, params)
            + ")"
        )

    def _filter_expression(
        self,
        filter_item: dict[str, Any],
        variable_name: str,
        field_map: dict[str, str],
        param_name: str,
        params: dict[str, Any],
    ) -> str:
        field = filter_item["field"]
        expression = field_map[field].replace("node.", f"{variable_name}.").replace("rel.", f"{variable_name}.")
        operator = filter_item.get("operator") or "equals"
        if operator == "exists":
            return f"{expression} IS NOT NULL"

        value = filter_item.get("value")
        if operator == "in":
            values = value if isinstance(value, list) else [value]
            params[param_name] = [to_plain_value(item) for item in values]
            return f"toLower(toString({expression})) IN [item IN ${param_name} | toLower(toString(item))]"

        params[param_name] = to_plain_value(value)
        if operator == "contains":
            return f"toLower(toString(coalesce({expression}, ''))) CONTAINS toLower(toString(${param_name}))"
        return f"toLower(toString({expression})) = toLower(toString(${param_name}))"

    def _map_dependency_graph_query_records(self, records: list[Any]) -> dict[str, list[dict[str, Any]]]:
        nodes: dict[str, dict[str, Any]] = {}
        edges: dict[str, dict[str, Any]] = {}
        for record in records:
            path_nodes = list(_record_value(record, "nodes") or [])
            relationships = list(_record_value(record, "relationships") or [])
            for node in path_nodes:
                properties = dict(node)
                node_id = properties.get("systemId")
                if node_id:
                    nodes[node_id] = {
                        "id": node_id,
                        "properties": {"systemId": node_id, **_node_properties(properties)},
                    }
            for index, relationship in enumerate(relationships):
                if index + 1 >= len(path_nodes):
                    continue
                self._add_query_edge(edges, path_nodes[index], relationship, path_nodes[index + 1])
        return {"nodes": list(nodes.values()), "edges": list(edges.values())}

    def _add_query_edge(self, edges: dict[str, dict[str, Any]], source_node: Any, relationship: Any, target_node: Any) -> None:
        source = dict(source_node).get("systemId")
        target = dict(target_node).get("systemId")
        if not source or not target:
            return
        relationship_properties = dict(relationship)
        protocol = relationship_properties.get("protocol") or relationship_properties.get("protocal") or "AFFECTS"
        edges[f"{source}->{target}"] = {
            "from": source,
            "to": target,
            "protocol": protocol,
            "interactionType": relationship_properties.get("interactionType", ""),
            "impact": relationship_properties.get("impact", ""),
            "propagate": relationship_properties.get("propagate", True),
            "reason": relationship_properties.get("reason", ""),
            "properties": {
                "source": source,
                "target": target,
                "protocol": protocol,
                **to_plain_value(relationship_properties),
            },
        }

    def _shape_dependency_graph_query_result(
        self,
        payload: dict[str, Any],
        graph: dict[str, list[dict[str, Any]]],
    ) -> dict[str, Any]:
        return_shape = payload.get("returnShape") or "graph"
        if return_shape == "systems":
            return {"systems": [node["id"] for node in graph["nodes"]], "count": len(graph["nodes"])}
        if return_shape == "edges":
            return {"edges": graph["edges"], "count": len(graph["edges"])}
        if return_shape == "count":
            return {"nodeCount": len(graph["nodes"]), "edgeCount": len(graph["edges"])}
        if return_shape == "groups":
            return self._group_dependency_graph_query_result(payload.get("groupBy") or "", graph)
        return graph

    def _group_dependency_graph_query_result(
        self,
        group_by: str,
        graph: dict[str, list[dict[str, Any]]],
    ) -> dict[str, Any]:
        if group_by in NODE_GROUP_FIELDS:
            groups = self._group_items_by_property(graph["nodes"], group_by, "systems", lambda item: item["id"])
            return {"groups": groups, "count": sum(group["count"] for group in groups)}
        if group_by in EDGE_GROUP_FIELDS:
            groups = self._group_items_by_property(
                graph["edges"],
                group_by,
                "edges",
                lambda item: {"from": item["from"], "to": item["to"]},
            )
            return {"groups": groups, "count": sum(group["count"] for group in groups)}
        return {"groups": [], "count": 0}

    def _group_items_by_property(
        self,
        items: list[dict[str, Any]],
        property_key: str,
        item_key: str,
        item_mapper: Callable[[dict[str, Any]], Any],
    ) -> list[dict[str, Any]]:
        grouped: dict[str, list[Any]] = {}
        for item in items:
            properties = item.get("properties") if isinstance(item.get("properties"), dict) else item
            value = properties.get(property_key, "Unknown")
            grouped.setdefault(str(value if value not in (None, "") else "Unknown"), []).append(item_mapper(item))
        return [
            {property_key: group_value, item_key: values, "count": len(values)}
            for group_value, values in sorted(grouped.items())
        ]

    # Graph projection and response mapping helpers.

    # Builds non-empty-preserving source node parameters for import upsert queries.
    def _source_node_params(self, payload: dict[str, Any]) -> dict[str, Any]:
        return {
            "sourceSystemId": str(payload.get("sourceSystemId") or "").strip(),
            "sourceDisplayName": str(payload.get("sourceDisplayName") or "").strip(),
            "sourceSystemType": str(payload.get("sourceSystemType") or "").strip(),
            "sourceTier": str(payload.get("sourceTier") or "").strip(),
            "sourceComponentKind": str(payload.get("sourceComponentKind") or "").strip(),
            "sourceOwnerDomain": str(payload.get("sourceOwnerDomain") or "").strip(),
        }

    # Serializes a basic Neo4j system node into API-friendly fields.
    def _map_system(self, record: Any) -> dict[str, Any]:
        return {
            "systemId": _record_value(record, "systemId"),
            "properties": _node_properties(_record_value(record, "properties") or {}),
        }

    # Serializes a node-only CSV import response.
    def _map_imported_system_node(self, record: Any) -> dict[str, Any]:
        return {
            "sourceSystemId": _record_value(record, "sourceSystemId"),
            "targetSystemId": "",
            "sourceDisplayName": _record_value(record, "sourceDisplayName"),
            "sourceSystemType": _record_value(record, "sourceSystemType"),
            "sourceTier": _record_value(record, "sourceTier"),
            "sourceComponentKind": _record_value(record, "sourceComponentKind"),
            "sourceOwnerDomain": _record_value(record, "sourceOwnerDomain"),
        }

    # Serializes an imported dependency relationship response.
    def _map_dependency_row(self, record: Any) -> dict[str, Any]:
        return {
            "sourceSystemId": _record_value(record, "sourceSystemId"),
            "targetSystemId": _record_value(record, "targetSystemId"),
            "sourceDisplayName": _record_value(record, "sourceDisplayName"),
            "sourceSystemType": _record_value(record, "sourceSystemType"),
            "sourceTier": _record_value(record, "sourceTier"),
            "sourceComponentKind": _record_value(record, "sourceComponentKind"),
            "sourceOwnerDomain": _record_value(record, "sourceOwnerDomain"),
            "protocol": _record_value(record, "protocol"),
            "interactionType": _record_value(record, "interactionType"),
            "impact": _record_value(record, "impact"),
            "propagate": to_plain_value(_record_value(record, "propagate")),
            "reason": _record_value(record, "reason"),
        }

    # Serializes a graph node with display and health metadata.
    def _map_full_node(self, record: Any) -> dict[str, Any]:
        node_id = _record_value(record, "id")
        properties = to_plain_value(_record_value(record, "properties") or {})
        return {
            "id": node_id,
            "properties": {
                "systemId": node_id,
                **_node_properties(properties),
            },
        }

    # Serializes a graph edge with relationship metadata.
    def _map_full_edge(self, record: Any) -> dict[str, Any]:
        source = _record_value(record, "from")
        target = _record_value(record, "to")
        protocol = _record_value(record, "protocol") or "AFFECTS"
        protocal = _record_value(record, "protocal")
        interaction_type = _record_value(record, "interactionType")
        impact = _record_value(record, "impact")
        propagate = _record_value(record, "propagate")
        reason = _record_value(record, "reason")
        properties = to_plain_value(_record_value(record, "properties") or {})

        return {
            "from": source,
            "to": target,
            "protocol": protocol,
            "protocal": protocal,
            "interactionType": interaction_type,
            "impact": impact,
            "propagate": to_plain_value(propagate),
            "reason": reason,
            "properties": {
                "source": source,
                "target": target,
                "protocol": protocol,
                "protocal": protocal,
                "interactionType": interaction_type,
                "impact": impact,
                "propagate": to_plain_value(propagate),
                "reason": reason,
                **properties,
            },
        }


# Splits identifiers into searchable lowercase tokens.
def _split_identifier_tokens(value: str) -> list[str]:
    tokens: list[str] = []
    current = []
    for char in value:
        if char.isalnum():
            current.append(char)
        elif current:
            tokens.append("".join(current))
            current = []
    if current:
        tokens.append("".join(current))
    return tokens


# Removes deprecated node properties before returning graph data to callers.
def _node_properties(properties: dict[str, Any]) -> dict[str, Any]:
    plain_properties = to_plain_value(properties)
    return {
        key: value
        for key, value in plain_properties.items()
        if key not in OMITTED_NODE_PROPERTIES
    }
