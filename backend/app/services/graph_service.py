from typing import Any

from ..repositories.neo4j_graph_repository import Neo4jGraphRepository


class EdgeRequestMapper:
    @staticmethod
    def sanitize_many(raw_edges: Any) -> list[dict[str, Any]]:
        if not isinstance(raw_edges, list):
            return []

        edges = []
        for edge in raw_edges:
            normalized = {
                "targetSystemId": str((edge or {}).get("targetSystemId") or "").strip(),
                "protocol": str((edge or {}).get("protocol") or "").strip(),
                "propagate": (edge or {}).get("propagate"),
            }
            if (
                normalized["targetSystemId"]
                or normalized["protocol"]
                or normalized["propagate"] is not None
            ):
                edges.append(normalized)
        return edges

    @staticmethod
    def has_invalid_rows(edges: list[dict[str, Any]]) -> bool:
        return any(
            not edge["targetSystemId"]
            or not edge["protocol"]
            or not isinstance(edge["propagate"], bool)
            for edge in edges
        )


class GraphService:
    def __init__(self, repository: Neo4jGraphRepository | None = None):
        self._repository = repository or Neo4jGraphRepository()

    def create_system_with_dependencies(self, payload: dict[str, Any]) -> dict[str, Any]:
        edges = EdgeRequestMapper.sanitize_many(payload.get("edges"))
        normalized = {
            "systemId": str(payload.get("systemId") or "").strip(),
            "systemType": str(payload.get("systemType") or "").strip(),
            "edges": edges,
        }

        if not normalized["systemId"] or not normalized["systemType"]:
            raise ValueError("systemId and systemType are required.")

        if EdgeRequestMapper.has_invalid_rows(edges):
            raise ValueError("Each edge requires targetSystemId, protocol, and propagate.")

        return self._repository.create_system_with_dependencies(normalized)

    def get_system_by_id(self, system_id: str) -> dict[str, Any] | None:
        return self._repository.get_system_by_id(system_id)

    def list_systems(self) -> list[str]:
        return self._repository.list_systems()

    def list_system_types(self) -> list[str]:
        return self._repository.list_system_types()

    def list_protocols(self) -> list[str]:
        return self._repository.list_protocols()

    def list_system_candidates(self, raw_system_id: str, limit: int = 40) -> list[str]:
        return self._repository.list_system_candidates(raw_system_id, limit)

    def upsert_dependency_row(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._repository.upsert_dependency_row(payload)

    def list_edges_by_protocol(self, protocol: str) -> list[dict[str, Any]]:
        return self._repository.list_edges_by_protocol(protocol)

    def list_systems_by_type(self, system_type: str) -> list[str]:
        return self._repository.list_systems_by_type(system_type)

    def get_downstream_graph(self, system_id: str) -> dict[str, Any]:
        return self._repository.get_downstream_graph(system_id)

    def list_affected_systems(self, system_id: str) -> list[str]:
        return self._repository.list_affected_systems(system_id)

    def list_root_causes(self, system_id: str) -> list[dict[str, Any]]:
        return self._repository.list_root_causes(system_id)

    def get_full_graph(self) -> dict[str, list[dict[str, Any]]]:
        return self._repository.get_full_graph()
