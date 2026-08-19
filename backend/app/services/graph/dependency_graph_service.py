"""Service-layer logic for dependency graph service."""

from typing import Any

from ...repositories.neo4j_graph_repository import Neo4jGraphRepository


ALLOWED_SYSTEM_QUERY_FIELDS = {"systemId", "name", "systemType"}
ALLOWED_DEPENDENCY_QUERY_FIELDS = {"propagate", "protocol"}
ALLOWED_QUERY_OPERATORS = {"equals", "in", "contains", "exists"}
ALLOWED_QUERY_SCOPES = {"source", "target", "any"}
ALLOWED_RETURN_SHAPES = {"graph", "systems", "edges", "count", "groups"}
ALLOWED_GROUP_BY_FIELDS = {
    "",
    "systemType",
    "propagate",
}
MAX_GENERIC_QUERY_DEPTH = 4
MAX_GENERIC_QUERY_LIMIT = 200


# Normalizes and validates dependency edges submitted through the graph API.
class EdgeRequestMapper:
    # Converts raw edge payloads into trimmed edge dictionaries.
    """Encapsulates edge request mapper behavior."""
    @staticmethod
    def sanitize_many(raw_edges: Any) -> list[dict[str, Any]]:
        """Perform sanitize many."""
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
                or normalized["propagate"] is not None
            ):
                edges.append(normalized)
        return edges

    # Detects edge rows missing required target, protocol, or propagation fields.
    @staticmethod
    def has_invalid_rows(edges: list[dict[str, Any]]) -> bool:
        """Perform has invalid rows."""
        return any(
            not edge["targetSystemId"]
            or not isinstance(edge["propagate"], bool)
            for edge in edges
        )


# Provides validation and orchestration around dependency graph repository operations.
class DependencyGraphService:
    """Encapsulates dependency graph service behavior."""
    def __init__(self, repository: Neo4jGraphRepository | None = None):
        """Internal helper for initialize the instance."""
        self._repository = repository or Neo4jGraphRepository()

    # System node operations.

    # Merges a system node and any submitted dependency relationships.
    def create_system_with_dependencies(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Create system with dependencies."""
        edges = EdgeRequestMapper.sanitize_many(payload.get("edges"))
        normalized = {
            "systemId": str(payload.get("systemId") or "").strip(),
            "name": str(payload.get("name") or payload.get("systemId") or "").strip(),
            "systemType": str(payload.get("systemType") or "").strip(),
            "edges": edges,
        }

        if not normalized["systemId"] or not normalized["name"] or normalized["systemType"] not in {"Internal", "External"}:
            raise ValueError("systemId, name, and an Internal or External systemType are required.")

        if EdgeRequestMapper.has_invalid_rows(edges):
            raise ValueError("Each edge requires targetSystemId and propagate.")

        return self._repository.create_system_with_dependencies(normalized)

    # Returns one system node by identifier when it exists.
    def get_system_by_id(self, system_id: str) -> dict[str, Any] | None:
        """Return system by id."""
        return self._repository.get_system_by_id(system_id)

    # Returns all known system identifiers for selectors and autocomplete.
    def list_systems(self) -> list[str]:
        """Return systems."""
        return self._repository.list_systems()

    def list_system_records(self) -> list[dict[str, Any]]:
        """Return canonical node identity records for safe CSV matching."""

        return self._repository.list_system_records()

    # Returns distinct system type values from the graph.
    def list_system_types(self) -> list[str]:
        """Return system types."""
        return self._repository.list_system_types()

    # Returns likely system IDs for fuzzy or partial user references.
    def list_system_candidates(self, raw_system_id: str, limit: int = 40) -> list[str]:
        """Return system candidates."""
        return self._repository.list_system_candidates(raw_system_id, limit)

    # Returns systems matching the requested system type filter.
    def list_systems_by_type(self, system_type: str) -> list[str]:
        """Return systems by type."""
        return self._repository.list_systems_by_type(system_type)

    # Runs a bounded read-only graph query from validated structured arguments.
    def query_dependency_graph(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Perform query dependency graph."""
        return self._repository.query_dependency_graph(self._validate_dependency_graph_query(payload))

    # Normalizes and validates model-filled graph query sections before Cypher is built.
    def _validate_dependency_graph_query(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for validate dependency graph query."""
        normalized = {
            "startSystemId": str(payload.get("startSystemId") or "").strip(),
            "direction": str(payload.get("direction") or "downstream").strip(),
            "maxDepth": self._bounded_int(payload.get("maxDepth"), 1, MAX_GENERIC_QUERY_DEPTH, 1),
            "systemFilters": self._validate_filters(payload.get("systemFilters"), ALLOWED_SYSTEM_QUERY_FIELDS),
            "dependencyFilters": self._validate_filters(payload.get("dependencyFilters"), ALLOWED_DEPENDENCY_QUERY_FIELDS),
            "returnShape": str(payload.get("returnShape") or "graph").strip(),
            "groupBy": str(payload.get("groupBy") or "").strip(),
            "limit": self._bounded_int(payload.get("limit"), 1, MAX_GENERIC_QUERY_LIMIT, 100),
        }
        if normalized["direction"] not in {"downstream", "upstream"}:
            raise ValueError("direction must be downstream or upstream.")
        if normalized["returnShape"] not in ALLOWED_RETURN_SHAPES:
            raise ValueError("returnShape is not supported.")
        if normalized["groupBy"] not in ALLOWED_GROUP_BY_FIELDS:
            raise ValueError("groupBy field is not supported.")
        if normalized["returnShape"] == "groups" and not normalized["groupBy"]:
            raise ValueError("groupBy is required when returnShape is groups.")
        return normalized

    def _bounded_int(self, value: Any, minimum: int, maximum: int, fallback: int) -> int:
        """Internal helper for bounded int."""
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            parsed = fallback
        return max(minimum, min(maximum, parsed))

    def _validate_filters(self, raw_filters: Any, allowed_fields: set[str]) -> list[dict[str, Any]]:
        """Internal helper for validate filters."""
        if raw_filters in (None, ""):
            return []
        if not isinstance(raw_filters, list):
            raise ValueError("Filters must be a list.")

        filters = []
        for raw_filter in raw_filters:
            if hasattr(raw_filter, "model_dump"):
                raw_filter = raw_filter.model_dump()
            if not isinstance(raw_filter, dict):
                raise ValueError("Each filter must be an object.")
            field = str(raw_filter.get("field") or "").strip()
            operator = str(raw_filter.get("operator") or "equals").strip()
            scope = str(raw_filter.get("scope") or "any").strip()
            if field not in allowed_fields:
                raise ValueError(f"Filter field is not supported: {field}")
            if operator not in ALLOWED_QUERY_OPERATORS:
                raise ValueError(f"Filter operator is not supported: {operator}")
            if scope not in ALLOWED_QUERY_SCOPES:
                raise ValueError(f"Filter scope is not supported: {scope}")
            value = raw_filter.get("value")
            if operator != "exists" and value in (None, ""):
                raise ValueError(f"Filter value is required for {field}.")
            filters.append({"field": field, "operator": operator, "value": value, "scope": scope})
        return filters

    # Groups provided system IDs by systemType for follow-up analysis of prior result sets.
    def group_systems_by_type(self, system_ids: list[str]) -> dict[str, Any]:
        """Perform group systems by type."""
        return self._repository.group_systems_by_type(system_ids)

    # Groups provided system IDs by tier for follow-up analysis of prior result sets.
    def group_systems_by_tier(self, system_ids: list[str]) -> dict[str, Any]:
        """Perform group systems by tier."""
        return self._repository.group_systems_by_tier(system_ids)

    # Groups provided system IDs by componentKind for follow-up analysis of prior result sets.
    def group_systems_by_component_kind(self, system_ids: list[str]) -> dict[str, Any]:
        """Perform group systems by component kind."""
        return self._repository.group_systems_by_component_kind(system_ids)

    # Groups provided system IDs by ownerDomain for follow-up analysis of prior result sets.
    def group_systems_by_owner_domain(self, system_ids: list[str]) -> dict[str, Any]:
        """Perform group systems by owner domain."""
        return self._repository.group_systems_by_owner_domain(system_ids)

    # Relationship edge operations.

    # Merges one source system node from a CSV import row.
    def upsert_system_node(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Perform upsert system node."""
        return self._repository.upsert_system_node(payload)

    # Merges one dependency import row into source, target, and relationship data.
    def upsert_dependency_row(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Perform upsert dependency row."""
        return self._repository.upsert_dependency_row(payload)

    # Returns distinct dependency protocol values from graph relationships.
    def list_protocols(self) -> list[str]:
        """Return protocols."""
        return self._repository.list_protocols()

    # Returns graph edges whose protocol matches the requested filter.
    def list_edges_by_protocol(self, protocol: str) -> list[dict[str, Any]]:
        """Return edges by protocol."""
        return self._repository.list_edges_by_protocol(protocol)

    # Dependency traversal and graph projection operations.

    # Returns a focused downstream graph rooted at the requested system.
    def get_downstream_graph(self, system_id: str) -> dict[str, Any]:
        """Return downstream graph."""
        return self._repository.get_downstream_graph(system_id)

    # Returns systems affected by propagation from the requested failed system.
    def list_affected_systems(self, system_id: str) -> list[str]:
        """Return affected systems."""
        return self._repository.list_affected_systems(system_id)

    # Returns possible upstream root causes for the requested failed system.
    def list_root_causes(self, system_id: str) -> list[dict[str, Any]]:
        """Return root causes."""
        return self._repository.list_root_causes(system_id)

    # Returns the complete graph projection used by the frontend visualization.
    def get_full_graph(self) -> dict[str, list[dict[str, Any]]]:
        """Return full graph."""
        return self._repository.get_full_graph()


GraphService = DependencyGraphService
