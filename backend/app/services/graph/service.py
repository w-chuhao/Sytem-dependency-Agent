from typing import Any

from ...repositories.neo4j_graph_repository import Neo4jGraphRepository


# Normalizes and validates dependency edges submitted through the graph API.
class EdgeRequestMapper:
    # Converts raw edge payloads into trimmed edge dictionaries.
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

    # Detects edge rows missing required target, protocol, or propagation fields.
    @staticmethod
    def has_invalid_rows(edges: list[dict[str, Any]]) -> bool:
        return any(
            not edge["targetSystemId"]
            or not edge["protocol"]
            or not isinstance(edge["propagate"], bool)
            for edge in edges
        )


# Provides validation and orchestration around dependency graph repository operations.
class GraphService:
    def __init__(self, repository: Neo4jGraphRepository | None = None):
        self._repository = repository or Neo4jGraphRepository()

    # System node operations.

    # Merges a system node and any submitted dependency relationships.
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

    # Returns one system node by identifier when it exists.
    def get_system_by_id(self, system_id: str) -> dict[str, Any] | None:
        return self._repository.get_system_by_id(system_id)

    # Returns all known system identifiers for selectors and autocomplete.
    def list_systems(self) -> list[str]:
        return self._repository.list_systems()

    # Returns distinct system type values from the graph.
    def list_system_types(self) -> list[str]:
        return self._repository.list_system_types()

    # Returns likely system IDs for fuzzy or partial user references.
    def list_system_candidates(self, raw_system_id: str, limit: int = 40) -> list[str]:
        return self._repository.list_system_candidates(raw_system_id, limit)

    # Returns systems matching the requested system type filter.
    def list_systems_by_type(self, system_type: str) -> list[str]:
        return self._repository.list_systems_by_type(system_type)

    # Groups provided system IDs by systemType for follow-up analysis of prior result sets.
    def group_systems_by_type(self, system_ids: list[str]) -> dict[str, Any]:
        return self._repository.group_systems_by_type(system_ids)

    # Groups provided system IDs by tier for follow-up analysis of prior result sets.
    def group_systems_by_tier(self, system_ids: list[str]) -> dict[str, Any]:
        return self._repository.group_systems_by_tier(system_ids)

    # Groups provided system IDs by componentKind for follow-up analysis of prior result sets.
    def group_systems_by_component_kind(self, system_ids: list[str]) -> dict[str, Any]:
        return self._repository.group_systems_by_component_kind(system_ids)

    # Groups provided system IDs by ownerDomain for follow-up analysis of prior result sets.
    def group_systems_by_owner_domain(self, system_ids: list[str]) -> dict[str, Any]:
        return self._repository.group_systems_by_owner_domain(system_ids)

    # Relationship edge operations.

    # Merges one source system node from a CSV import row.
    def upsert_system_node(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._repository.upsert_system_node(payload)

    # Merges one dependency import row into source, target, and relationship data.
    def upsert_dependency_row(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._repository.upsert_dependency_row(payload)

    # Returns distinct dependency protocol values from graph relationships.
    def list_protocols(self) -> list[str]:
        return self._repository.list_protocols()

    # Returns graph edges whose protocol matches the requested filter.
    def list_edges_by_protocol(self, protocol: str) -> list[dict[str, Any]]:
        return self._repository.list_edges_by_protocol(protocol)

    # Dependency traversal and graph projection operations.

    # Returns a focused downstream graph rooted at the requested system.
    def get_downstream_graph(self, system_id: str) -> dict[str, Any]:
        return self._repository.get_downstream_graph(system_id)

    # Returns systems affected by propagation from the requested failed system.
    def list_affected_systems(self, system_id: str) -> list[str]:
        return self._repository.list_affected_systems(system_id)

    # Returns possible upstream root causes for the requested failed system.
    def list_root_causes(self, system_id: str) -> list[dict[str, Any]]:
        return self._repository.list_root_causes(system_id)

    # Returns the complete graph projection used by the frontend visualization.
    def get_full_graph(self) -> dict[str, list[dict[str, Any]]]:
        return self._repository.get_full_graph()
