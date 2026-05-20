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
    GET_SYSTEM_TYPES_QUERY,
    GET_SYSTEMS_BY_TYPE_QUERY,
    GET_SYSTEMS_QUERY,
    MERGE_EDGE_QUERY,
    MERGE_SYSTEM_QUERY,
    UPSERT_DEPENDENCY_ROW_QUERY,
)


def _record_value(record: Any, key: str) -> Any:
    if isinstance(record, dict):
        return record[key]

    if hasattr(record, "get"):
        return record.get(key)

    return record[key]


def _result_records(result: Any) -> list[Any]:
    if hasattr(result, "records"):
        return list(result.records)

    return list(result)


class DownstreamGraphProjection:
    def __init__(self, root_system_id: str):
        self.root_system_id = root_system_id
        self.nodes: dict[str, dict[str, str]] = {}
        self.edges: dict[str, dict[str, str]] = {}

    def add_path(self, path: Any) -> None:
        if not path:
            return

        for segment in path.segments:
            start_properties = dict(segment.start)
            end_properties = dict(segment.end)
            relationship_properties = dict(segment.relationship)
            source = start_properties.get("systemId")
            target = end_properties.get("systemId")
            protocol = (
                relationship_properties.get("protocol")
                or relationship_properties.get("protocal")
                or "AFFECTS"
            )

            if not source or not target:
                continue

            self.nodes[source] = {"id": source}
            self.nodes[target] = {"id": target}
            self.edges[f"{source}->{target}"] = {
                "from": source,
                "to": target,
                "protocol": protocol,
            }

    def build(self) -> dict[str, list[dict[str, Any]]]:
        self.nodes[self.root_system_id] = {"id": self.root_system_id}
        return {
            "nodes": list(self.nodes.values()),
            "edges": list(self.edges.values()),
        }


class Neo4jGraphRepository:
    def __init__(self, session_factory: Callable[[], Any] = get_session):
        self._session_factory = session_factory

    def _run_records(self, query: str, params: dict[str, Any] | None = None) -> list[Any]:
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
        values = [_record_value(record, key) for record in self._run_records(query, params)]
        if omit_empty:
            return [value for value in values if value not in ("", None)]
        return values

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

    def get_system_by_id(self, system_id: str) -> dict[str, Any] | None:
        records = self._run_records(GET_SYSTEM_BY_ID_QUERY, {"systemId": system_id})
        return self._map_system(records[0]) if records else None

    def list_systems(self) -> list[str]:
        return self._run_scalar_list(GET_SYSTEMS_QUERY, "systemId")

    def list_system_types(self) -> list[str]:
        return self._run_scalar_list(GET_SYSTEM_TYPES_QUERY, "systemType", omit_empty=True)

    def list_protocols(self) -> list[str]:
        return self._run_scalar_list(GET_PROTOCOLS_QUERY, "protocol", omit_empty=True)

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

    def upsert_dependency_row(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._session_factory() as session:
            result = session.run(
                UPSERT_DEPENDENCY_ROW_QUERY,
                {
                    "sourceSystemId": str(payload.get("sourceSystemId") or "").strip(),
                    "sourceSystemType": str(payload.get("sourceSystemType") or "").strip(),
                    "targetSystemId": str(payload.get("targetSystemId") or "").strip(),
                    "targetSystemType": str(payload.get("targetSystemType") or "").strip(),
                    "protocol": str(payload.get("protocol") or "AFFECTS").strip() or "AFFECTS",
                    "propagate": payload.get("propagate")
                    if isinstance(payload.get("propagate"), bool)
                    else True,
                },
            )
            return self._map_dependency_row(_result_records(result)[0])

    def list_edges_by_protocol(self, protocol: str) -> list[dict[str, Any]]:
        records = self._run_records(GET_EDGES_BY_PROTOCOL_QUERY, {"protocol": protocol})
        return [
            {
                "fromSystem": _record_value(record, "fromSystem"),
                "toSystem": _record_value(record, "toSystem"),
                "protocol": _record_value(record, "protocol"),
            }
            for record in records
        ]

    def list_systems_by_type(self, system_type: str) -> list[str]:
        return self._run_scalar_list(
            GET_SYSTEMS_BY_TYPE_QUERY,
            "systemId",
            {"systemType": system_type},
        )

    def get_downstream_graph(self, system_id: str) -> dict[str, Any]:
        records = self._run_records(GET_DOWNSTREAM_QUERY, {"id": system_id})
        projection = DownstreamGraphProjection(system_id)
        for record in records:
            projection.add_path(_record_value(record, "p"))
        return projection.build()

    def list_affected_systems(self, system_id: str) -> list[str]:
        return self._run_scalar_list(GET_AFFECTED_QUERY, "systemId", {"id": system_id})

    def list_root_causes(self, system_id: str) -> list[dict[str, Any]]:
        records = self._run_records(GET_ROOT_CAUSES_QUERY, {"id": system_id})
        return [
            {
                "systemId": _record_value(record, "systemId"),
                "minHops": to_plain_value(_record_value(record, "minHops")),
            }
            for record in records
        ]

    def get_full_graph(self) -> dict[str, list[dict[str, Any]]]:
        with self._session_factory() as session:
            node_result = session.run(GET_FULL_NODES_QUERY)
            edge_result = session.run(GET_FULL_EDGES_QUERY)
            return {
                "nodes": [self._map_full_node(record) for record in _result_records(node_result)],
                "edges": [self._map_full_edge(record) for record in _result_records(edge_result)],
            }

    def _map_system(self, record: Any) -> dict[str, Any]:
        return {
            "systemId": _record_value(record, "systemId"),
            "properties": to_plain_value(_record_value(record, "properties") or {}),
        }

    def _map_dependency_row(self, record: Any) -> dict[str, Any]:
        return {
            "sourceSystemId": _record_value(record, "sourceSystemId"),
            "targetSystemId": _record_value(record, "targetSystemId"),
            "sourceSystemType": _record_value(record, "sourceSystemType"),
            "targetSystemType": _record_value(record, "targetSystemType"),
            "protocol": _record_value(record, "protocol"),
            "propagate": to_plain_value(_record_value(record, "propagate")),
        }

    def _map_full_node(self, record: Any) -> dict[str, Any]:
        node_id = _record_value(record, "id")
        properties = to_plain_value(_record_value(record, "properties") or {})
        return {
            "id": node_id,
            "properties": {
                "systemId": node_id,
                **properties,
            },
        }

    def _map_full_edge(self, record: Any) -> dict[str, Any]:
        source = _record_value(record, "from")
        target = _record_value(record, "to")
        protocol = _record_value(record, "protocol") or "AFFECTS"
        protocal = _record_value(record, "protocal")
        propagate = _record_value(record, "propagate")
        properties = to_plain_value(_record_value(record, "properties") or {})

        return {
            "from": source,
            "to": target,
            "protocol": protocol,
            "protocal": protocal,
            "propagate": to_plain_value(propagate),
            "properties": {
                "source": source,
                "target": target,
                "protocol": protocol,
                "protocal": protocal,
                "propagate": to_plain_value(propagate),
                **properties,
            },
        }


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
