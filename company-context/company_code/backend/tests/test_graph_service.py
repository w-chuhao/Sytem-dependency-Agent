"""Tests for graph service behavior."""

import pytest

from backend.app.services.graph import GraphService


# Provides a test double used to isolate behavior in this test module.
class SpyRepository:
    """Test support class for spy repository cases."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.received_system_id = None

    # Returns a deterministic affected-system list for service tests.
    def list_affected_systems(self, system_id):
        """Return affected systems."""
        self.received_system_id = system_id
        return ["downstream-system"]


# Verifies that graph service passes system id to repository.
def test_graph_service_passes_system_id_to_repository():
    """Verify graph service passes system id to repository."""
    repository = SpyRepository()
    service = GraphService(repository=repository)

    affected = service.list_affected_systems("source-system")

    assert affected == ["downstream-system"]
    assert repository.received_system_id == "source-system"


class SpyGenericQueryRepository:
    """Test support class for spy generic query repository cases."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.payload = None

    def query_dependency_graph(self, payload):
        """Perform query dependency graph."""
        self.payload = payload
        return {"nodes": [], "edges": []}


def test_graph_service_normalizes_generic_dependency_graph_query():
    """Verify graph service normalizes generic dependency graph query."""
    repository = SpyGenericQueryRepository()
    service = GraphService(repository=repository)

    result = service.query_dependency_graph(
        {
            "startSystemId": " AUTH-SVC ",
            "direction": "downstream",
            "maxDepth": 99,
            "systemFilters": [{"field": "name", "operator": "contains", "value": "payment"}],
            "dependencyFilters": [{"field": "propagate", "operator": "equals", "value": True}],
            "returnShape": "groups",
            "groupBy": "systemType",
            "limit": 999,
        }
    )

    assert result == {"nodes": [], "edges": []}
    assert repository.payload["startSystemId"] == "AUTH-SVC"
    assert repository.payload["maxDepth"] == 4
    assert repository.payload["limit"] == 200
    assert repository.payload["systemFilters"][0]["field"] == "name"
    assert repository.payload["dependencyFilters"][0]["field"] == "propagate"


def test_graph_service_rejects_unsupported_generic_query_fields():
    """Verify graph service rejects unsupported generic query fields."""
    service = GraphService(repository=SpyGenericQueryRepository())

    with pytest.raises(ValueError, match="Filter field is not supported"):
        service.query_dependency_graph(
            {
                "systemFilters": [{"field": "rawCypher", "operator": "equals", "value": "MATCH"}],
            }
        )


def test_graph_service_allows_protocol_dependency_filters():
    repository = SpyGenericQueryRepository()
    service = GraphService(repository=repository)

    service.query_dependency_graph(
        {"dependencyFilters": [{"field": "protocol", "operator": "equals", "value": "HTTPS"}]}
    )

    assert repository.payload["dependencyFilters"] == [
        {"field": "protocol", "operator": "equals", "value": "HTTPS", "scope": "any"}
    ]
