"""Neo4j repository for dependency graph queries and response mapping."""

from collections.abc import Callable
import re
from typing import Any

from ..core.neo4j import get_session
from ..utils.plain_value import to_plain_value
from .graph_queries import (
    APPLY_SIMPLIFIED_SCHEMA_QUERY,
    CREATE_NORMALIZED_NAME_CONSTRAINT_QUERY,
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
    GET_SYSTEM_RECORDS_QUERY,
    GET_SYSTEM_TYPES_QUERY,
    GET_SYSTEMS_BY_TYPE_QUERY,
    GET_SYSTEMS_QUERY,
    INSPECT_SIMPLIFIED_SCHEMA_QUERY,
    MERGE_EDGE_QUERY,
    MERGE_SYSTEM_QUERY,
    UPSERT_DEPENDENCY_ROW_QUERY,
    UPSERT_SYSTEM_NODE_QUERY,
)

OMITTED_NODE_PROPERTIES = {"displayName", "tier", "componentKind", "ownerDomain", "environment"}
GENERIC_NODE_FIELDS = {
    "systemId": "node.systemId",
    "name": "node.name",
    "systemType": "node.systemType",
}
GENERIC_REL_FIELDS = {
    "protocol": "coalesce(rel.protocol, '')",
    "propagate": "coalesce(rel.propagate, true)",
}
NODE_GROUP_FIELDS = {"systemType"}
EDGE_GROUP_FIELDS = {"propagate"}


def _record_value(record: Any, key: str) -> Any:
    """Read a field from Neo4j records or test doubles."""

    if isinstance(record, dict):
        return record.get(key)

    if hasattr(record, "get"):
        return record.get(key)

    return record[key]


def _result_records(result: Any) -> list[Any]:
    """Materialize Neo4j query results across driver versions."""

    if hasattr(result, "records"):
        return list(result.records)

    return list(result)


class DownstreamGraphProjection:
    """Accumulate unique nodes and edges for downstream graph responses."""

    def __init__(self, root_system_id: str):
        self.root_system_id = root_system_id
        self.nodes: dict[str, dict[str, Any]] = {}
        self.edges: dict[str, dict[str, Any]] = {}

    def add_path(self, path: Any) -> None:
        """Add the nodes and relationships from one Neo4j path."""

        if not path:
            return

        for start, relationship, end in self._iter_path_segments(path):
            self._add_relationship(start, relationship, end)

    def _iter_path_segments(self, path: Any) -> list[tuple[Any, Any, Any]]:
        """Yield path triples across Neo4j driver versions and test doubles."""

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

    def _add_relationship(self, start: Any, relationship: Any, end: Any) -> None:
        """Add one relationship triple when both endpoint system IDs exist."""

        start_properties = dict(start)
        end_properties = dict(end)
        relationship_properties = dict(relationship)
        source = start_properties.get("systemId")
        target = end_properties.get("systemId")
        if not source or not target:
            return

        self.nodes[source] = self._map_node(source, start_properties)
        self.nodes[target] = self._map_node(target, end_properties)
        self.edges[f"{source}->{target}"] = {
            "from": source,
            "to": target,
            "protocol": relationship_properties.get("protocol", ""),
            "propagate": relationship_properties.get("propagate", True),
            "properties": {
                "source": source,
                "target": target,
                "protocol": relationship_properties.get("protocol", ""),
                "propagate": relationship_properties.get("propagate", True),
            },
        }

    def _map_node(self, node_id: str, properties: dict[str, Any]) -> dict[str, Any]:
        """Map one path node to the broad graph response shape."""

        return {
            "id": node_id,
            "properties": {
                "systemId": node_id,
                **_node_properties(properties),
            },
        }

    def build(self) -> dict[str, list[dict[str, Any]]]:
        """Build the final serialized projection."""

        self.nodes.setdefault(
            self.root_system_id,
            {"id": self.root_system_id, "properties": {"systemId": self.root_system_id}},
        )
        return {
            "nodes": list(self.nodes.values()),
            "edges": list(self.edges.values()),
        }


class Neo4jGraphRepository:
    """Own Neo4j read and write queries for the dependency graph."""

    def __init__(self, session_factory: Callable[[], Any] = get_session):
        self._session_factory = session_factory

    def _run_records(self, query: str, params: dict[str, Any] | None = None) -> list[Any]:
        """Execute a Cypher statement and return materialized result records."""

        with self._session_factory() as session:
            result = session.run(query, params or {})
            return _result_records(result)

    def _run_scalar_list(
        self,
        query: str,
        key: str,
        params: dict[str, Any] | None = None,
        *,
        omit_empty: bool = False,
    ) -> list[Any]:
        """Execute Cypher and return the requested column from each record."""

        values = [_record_value(record, key) for record in self._run_records(query, params)]
        if omit_empty:
            return [value for value in values if value not in ("", None)]
        return values

    def create_system_with_dependencies(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Merge a system node and any submitted dependency relationships."""

        system_id = payload["systemId"]
        system_type = payload["systemType"]
        edges = payload.get("edges", [])

        with self._session_factory() as session:
            session.run(
                MERGE_SYSTEM_QUERY,
                {
                    "systemId": system_id,
                    "name": str(payload.get("name") or system_id).strip(),
                    "normalizedName": _normalize_name(payload.get("name") or system_id),
                    "systemType": system_type,
                },
            )

            for edge in edges:
                session.run(
                    MERGE_EDGE_QUERY,
                    {
                        "systemId": system_id,
                    "targetSystemId": edge["targetSystemId"],
                    "protocol": edge.get("protocol", ""),
                    "propagate": edge["propagate"],
                    },
                )

            result = session.run(GET_SYSTEM_BY_ID_QUERY, {"systemId": system_id})
            record = _result_records(result)[0]
            return {
                "system": self._map_system(record),
                "edgeCount": len(edges),
            }

    def get_system_by_id(self, system_id: str) -> dict[str, Any] | None:
        """Return one system node by identifier when it exists."""

        records = self._run_records(GET_SYSTEM_BY_ID_QUERY, {"systemId": system_id})
        return self._map_system(records[0]) if records else None

    def list_systems(self) -> list[str]:
        """Return all known system identifiers for selectors and autocomplete."""

        return self._run_scalar_list(GET_SYSTEMS_QUERY, "systemId")

    def list_system_records(self) -> list[dict[str, Any]]:
        """Return canonical identity fields used by import name resolution."""

        return [
            {
                "systemId": _record_value(record, "systemId"),
                "name": _record_value(record, "name"),
                "normalizedName": _record_value(record, "normalizedName"),
                "systemType": _record_value(record, "systemType"),
            }
            for record in self._run_records(GET_SYSTEM_RECORDS_QUERY)
        ]

    def inspect_simplified_schema(self) -> list[dict[str, Any]]:
        """Return proposed canonical node identities without changing Neo4j."""

        return [
            {
                "systemId": _record_value(record, "systemId"),
                "name": _record_value(record, "name"),
                "normalizedName": _record_value(record, "normalizedName"),
                "systemType": _record_value(record, "systemType"),
            }
            for record in self._run_records(INSPECT_SIMPLIFIED_SCHEMA_QUERY)
        ]

    def apply_simplified_schema(self) -> dict[str, int]:
        """Backfill canonical properties, remove deprecated data, and constrain names."""

        records = self._run_records(APPLY_SIMPLIFIED_SCHEMA_QUERY)
        self._run_records(CREATE_NORMALIZED_NAME_CONSTRAINT_QUERY)
        record = records[0] if records else {}
        return {
            "nodeCount": int(_record_value(record, "nodeCount") or 0),
            "relationshipCount": int(_record_value(record, "relationshipCount") or 0),
        }

    def list_system_types(self) -> list[str]:
        """Return distinct system type values from the graph."""

        return self._run_scalar_list(GET_SYSTEM_TYPES_QUERY, "systemType", omit_empty=True)

    def list_system_candidates(self, raw_system_id: str, limit: int = 40) -> list[str]:
        """Return likely system IDs for fuzzy or partial user references."""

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

    def list_systems_by_type(self, system_type: str) -> list[str]:
        """Return systems matching the requested system type filter."""

        return self._run_scalar_list(
            GET_SYSTEMS_BY_TYPE_QUERY,
            "systemId",
            {"systemType": system_type},
        )

    def group_systems_by_type(self, system_ids: list[str]) -> dict[str, Any]:
        return self._group_systems_by_property(system_ids, "systemType")

    def group_systems_by_tier(self, system_ids: list[str]) -> dict[str, Any]:
        return {"groups": [], "count": 0, "missingSystemIds": list(system_ids)}

    def group_systems_by_component_kind(self, system_ids: list[str]) -> dict[str, Any]:
        return {"groups": [], "count": 0, "missingSystemIds": list(system_ids)}

    def group_systems_by_owner_domain(self, system_ids: list[str]) -> dict[str, Any]:
        return {"groups": [], "count": 0, "missingSystemIds": list(system_ids)}

    def _group_systems_by_property(self, system_ids: list[str], property_key: str) -> dict[str, Any]:
        """Group system IDs by one allowlisted node property from the fixed query."""

        normalized_ids = list(
            dict.fromkeys(
                str(system_id or "").strip()
                for system_id in system_ids
                if str(system_id or "").strip()
            )
        )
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

    def upsert_system_node(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Merge one source system node from a CSV import row."""

        with self._session_factory() as session:
            result = session.run(UPSERT_SYSTEM_NODE_QUERY, self._source_node_params(payload))
            return self._map_imported_system_node(_result_records(result)[0])

    def upsert_dependency_row(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Merge one dependency import row into source, target, and relationship data."""

        with self._session_factory() as session:
            result = session.run(
                UPSERT_DEPENDENCY_ROW_QUERY,
                {
                    "sourceSystemId": str(payload.get("sourceSystemId") or "").strip(),
                    "targetSystemId": str(payload.get("targetSystemId") or "").strip(),
                    "protocol": str(payload.get("protocol") or "").strip(),
                    "propagate": payload.get("propagate")
                    if isinstance(payload.get("propagate"), bool)
                    else True,
                },
            )
            records = _result_records(result)
            if not records:
                raise ValueError(f'Target system "{payload.get("targetSystemId")}" does not exist.')
            return self._map_dependency_row(records[0])

    def list_protocols(self) -> list[str]:
        """Return distinct dependency protocol values from graph relationships."""

        return self._run_scalar_list(GET_PROTOCOLS_QUERY, "protocol", omit_empty=True)

    def list_edges_by_protocol(self, protocol: str) -> list[dict[str, Any]]:
        """Return graph edges whose protocol matches the requested filter."""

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

    def get_downstream_graph(self, system_id: str) -> dict[str, Any]:
        """Return a focused downstream graph rooted at the requested system."""

        records = self._run_records(GET_DOWNSTREAM_QUERY, {"id": system_id})
        projection = DownstreamGraphProjection(system_id)
        for record in records:
            projection.add_path(_record_value(record, "p"))
        return projection.build()

    def list_affected_systems(self, system_id: str) -> list[str]:
        """Return systems affected by propagation from the requested failed system."""

        return self._run_scalar_list(GET_AFFECTED_QUERY, "systemId", {"id": system_id})

    def list_root_causes(self, system_id: str) -> list[dict[str, Any]]:
        """Return possible upstream root causes for the requested failed system."""

        records = self._run_records(GET_ROOT_CAUSES_QUERY, {"id": system_id})
        return [
            {
                "systemId": _record_value(record, "systemId"),
                "minHops": to_plain_value(_record_value(record, "minHops")),
            }
            for record in records
        ]

    def get_full_graph(self) -> dict[str, list[dict[str, Any]]]:
        """Return the complete graph projection used by the frontend visualization."""

        with self._session_factory() as session:
            node_result = session.run(GET_FULL_NODES_QUERY)
            edge_result = session.run(GET_FULL_EDGES_QUERY)
            return {
                "nodes": [self._map_full_node(record) for record in _result_records(node_result)],
                "edges": [self._map_full_edge(record) for record in _result_records(edge_result)],
            }

    def query_dependency_graph(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Run a bounded, parameterized graph query assembled from allowlisted fields."""

        query, params = self._build_dependency_graph_query(payload)
        records = self._run_records(query, params)
        graph = self._map_dependency_graph_query_records(records)
        return self._shape_dependency_graph_query_result(payload, graph)

    def _build_dependency_graph_query(self, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Build read-only Cypher from normalized structured query sections."""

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
        edges[f"{source}->{target}"] = {
            "from": source,
            "to": target,
            "protocol": relationship_properties.get("protocol", ""),
            "propagate": relationship_properties.get("propagate", True),
            "properties": {
                "source": source,
                "target": target,
                "protocol": relationship_properties.get("protocol", ""),
                "propagate": relationship_properties.get("propagate", True),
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

    def _source_node_params(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Build canonical node parameters for import upserts."""

        system_id = str(payload.get("systemId") or payload.get("sourceSystemId") or "").strip()
        name = str(payload.get("name") or payload.get("sourceNodeName") or system_id).strip()
        return {
            "systemId": system_id,
            "name": name,
            "normalizedName": _normalize_name(name),
            "systemType": str(payload.get("systemType") or payload.get("sourceNodeType") or "").strip(),
        }

    def _map_system(self, record: Any) -> dict[str, Any]:
        """Serialize a basic Neo4j system node into API-friendly fields."""

        return {
            "systemId": _record_value(record, "systemId"),
            "properties": _node_properties(_record_value(record, "properties") or {}),
        }

    def _map_imported_system_node(self, record: Any) -> dict[str, Any]:
        """Serialize a node-only CSV import response."""

        return {
            "systemId": _record_value(record, "systemId"),
            "sourceSystemId": _record_value(record, "systemId"),
            "targetSystemId": "",
            "name": _record_value(record, "name"),
            "normalizedName": _record_value(record, "normalizedName"),
            "systemType": _record_value(record, "systemType"),
        }

    def _map_dependency_row(self, record: Any) -> dict[str, Any]:
        """Serialize an imported dependency relationship response."""

        return {
            "sourceSystemId": _record_value(record, "sourceSystemId"),
            "targetSystemId": _record_value(record, "targetSystemId"),
            "protocol": _record_value(record, "protocol"),
            "sourceNodeName": _record_value(record, "sourceNodeName"),
            "sourceNodeType": _record_value(record, "sourceNodeType"),
            "targetNodeName": _record_value(record, "targetNodeName"),
            "targetNodeType": _record_value(record, "targetNodeType"),
            "propagate": to_plain_value(_record_value(record, "propagate")),
        }

    def _map_full_node(self, record: Any) -> dict[str, Any]:
        """Serialize a graph node with display and health metadata."""

        node_id = _record_value(record, "id")
        properties = to_plain_value(_record_value(record, "properties") or {})
        return {
            "id": node_id,
            "properties": {
                "systemId": node_id,
                **_node_properties(properties),
            },
        }

    def _map_full_edge(self, record: Any) -> dict[str, Any]:
        """Serialize a graph edge with relationship metadata."""

        source = _record_value(record, "from")
        target = _record_value(record, "to")
        propagate = _record_value(record, "propagate")

        return {
            "from": source,
            "to": target,
            "protocol": _record_value(record, "protocol"),
            "propagate": to_plain_value(propagate),
            "properties": {
                "source": source,
                "target": target,
                "protocol": _record_value(record, "protocol"),
                "propagate": to_plain_value(propagate),
            },
        }


def _split_identifier_tokens(value: str) -> list[str]:
    """Split identifiers into searchable lowercase tokens."""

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


def _normalize_name(value: Any) -> str:
    """Normalize node names without importing service-layer code."""

    return re.sub(r"[^a-z0-9]+", "", str(value or "").strip().lower())


def _node_properties(properties: dict[str, Any]) -> dict[str, Any]:
    """Remove deprecated node properties before returning graph data."""

    plain_properties = to_plain_value(properties)
    if not plain_properties.get("name"):
        plain_properties["name"] = plain_properties.get("displayName") or plain_properties.get("systemId")
    return {
        key: value
        for key, value in plain_properties.items()
        if key not in OMITTED_NODE_PROPERTIES
    }
