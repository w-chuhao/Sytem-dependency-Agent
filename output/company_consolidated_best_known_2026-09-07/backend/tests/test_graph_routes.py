"""Tests for graph routes behavior."""

from fastapi.testclient import TestClient

from backend.app.api.graph_routes import get_graph_service
from backend.app.main import create_app


# Provides a test double used to isolate behavior in this test module.
class StubGraphService:
    """Test double for stub graph service scenarios."""
    def __init__(self, affected):
        """Internal helper for initialize the instance."""
        self.affected = affected
        self.received_system_id = None
        self.created_payload = None

    def list_affected_systems(self, system_id):
        """Return affected systems."""
        self.received_system_id = system_id
        return self.affected

    def create_system_with_dependencies(self, payload):
        """Create system with dependencies."""
        self.created_payload = payload
        return {"system": {"systemId": payload["systemId"], "properties": {}}, "edgeCount": len(payload["edges"])}

    def list_systems(self):
        """Return systems."""
        return ["source-system", "target-system"]

    def list_system_records(self):
        """Return stable identities for the import selector."""
        return [{"systemId": "source-system", "name": "Source System", "systemType": "Internal"}]

    def list_edges_by_protocol(self, protocol):
        """Return edges by protocol."""
        return [{"fromSystem": "source-system", "toSystem": "target-system", "protocol": protocol}]

    def list_systems_by_type(self, system_type):
        """Return systems by type."""
        return [f"{system_type}-system"]

    def get_downstream_graph(self, system_id):
        """Return downstream graph."""
        return {"nodes": [{"id": system_id}], "edges": []}

    def list_root_causes(self, system_id):
        """Return root causes."""
        return [{"systemId": "root-system", "minHops": 1}]

    def get_full_graph(self):
        """Return full graph."""
        return {"nodes": [{"id": "source-system"}], "edges": []}


# Builds a FastAPI test client with route dependencies overridden.
def make_client(service):
    """Perform make client."""
    app = create_app()
    app.dependency_overrides[get_graph_service] = lambda: service
    return TestClient(app)


# Verifies that affected endpoint returns service result.
def test_affected_endpoint_returns_service_result():
    """Verify affected endpoint returns service result."""
    service = StubGraphService(["system-a", "system-b"])
    client = make_client(service)

    response = client.get("/api/graph/affected/system-a")

    assert response.status_code == 200
    assert response.json() == {"affected": ["system-a", "system-b"]}
    assert service.received_system_id == "system-a"


# Verifies that health endpoint returns ok.
def test_health_endpoint_returns_ok():
    """Verify health endpoint returns ok."""
    app = create_app()
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"ok": True}


# Verifies that graph routes match express response shapes.
def test_graph_routes_match_express_response_shapes():
    """Verify graph routes match express response shapes."""
    service = StubGraphService(["target-system"])
    client = make_client(service)

    assert client.get("/api/graph/systems").json() == {"systems": ["source-system", "target-system"]}
    assert client.get("/api/graph/system-records").json() == {
        "systems": [{"systemId": "source-system", "name": "Source System", "systemType": "Internal"}]
    }
    assert client.get("/api/graph/edges/protocol/HTTP").json() == {
        "edges": [{"fromSystem": "source-system", "toSystem": "target-system", "protocol": "HTTP"}]
    }
    assert client.get("/api/graph/systems/type/Internal").json() == {"systems": ["Internal-system"]}
    assert client.get("/api/graph/downstream/source-system").json() == {
        "nodes": [{"id": "source-system"}],
        "edges": [],
    }
    assert client.get("/api/graph/root-causes/source-system").json() == {
        "rootCauses": [{"systemId": "root-system", "minHops": 1}]
    }
    assert client.get("/api/graph/full").json() == {
        "nodes": [{"id": "source-system"}],
        "edges": [],
    }


# Verifies that create system route returns created payload.
def test_create_system_route_returns_created_payload():
    """Verify create system route returns created payload."""
    service = StubGraphService([])
    client = make_client(service)

    response = client.post(
        "/api/graph/systems",
        json={
            "systemId": "source-system",
            "name": "Source System",
            "systemType": "Internal",
            "edges": [{"targetSystemId": "target-system", "propagate": True}],
        },
    )

    assert response.status_code == 201
    assert response.json() == {
        "system": {"systemId": "source-system", "properties": {}},
        "edgeCount": 1,
    }
    assert service.created_payload["systemId"] == "source-system"


# Verifies that affected endpoint accepts url encoded system ids.
def test_affected_endpoint_accepts_url_encoded_system_ids():
    """Verify affected endpoint accepts url encoded system ids."""
    service = StubGraphService(["target-system"])
    client = make_client(service)

    response = client.get("/api/graph/affected/source%20system")

    assert response.status_code == 200
    assert response.json() == {"affected": ["target-system"]}
    assert service.received_system_id == "source system"


# Verifies that affected endpoint returns empty list.
def test_affected_endpoint_returns_empty_list():
    """Verify affected endpoint returns empty list."""
    service = StubGraphService([])
    client = make_client(service)

    response = client.get("/api/graph/affected/unknown-system")

    assert response.status_code == 200
    assert response.json() == {"affected": []}
