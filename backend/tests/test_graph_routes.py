from fastapi.testclient import TestClient

from backend.app.api.graph_routes import get_graph_service
from backend.app.main import create_app


# Provides a test double used to isolate behavior in this test module.
class StubGraphService:
    # Initializes the test double with local state.
    def __init__(self, affected):
        self.affected = affected
        self.received_system_id = None
        self.created_payload = None

    # Returns a deterministic affected-system list for service tests.
    def list_affected_systems(self, system_id):
        self.received_system_id = system_id
        return self.affected

    # Supports test behavior for create_system_with_dependencies.
    def create_system_with_dependencies(self, payload):
        self.created_payload = payload
        return {"system": {"systemId": payload["systemId"], "properties": {}}, "edgeCount": len(payload["edges"])}

    # Supports test behavior for list_systems.
    def list_systems(self):
        return ["source-system", "target-system"]

    # Supports test behavior for list_edges_by_protocol.
    def list_edges_by_protocol(self, protocol):
        return [{"fromSystem": "source-system", "toSystem": "target-system", "protocol": protocol}]

    # Supports test behavior for list_systems_by_type.
    def list_systems_by_type(self, system_type):
        return [f"{system_type}-system"]

    # Supports test behavior for get_downstream_graph.
    def get_downstream_graph(self, system_id):
        return {"nodes": [{"id": system_id}], "edges": []}

    # Supports test behavior for list_root_causes.
    def list_root_causes(self, system_id):
        return [{"systemId": "root-system", "minHops": 1}]

    # Supports test behavior for get_full_graph.
    def get_full_graph(self):
        return {"nodes": [{"id": "source-system"}], "edges": []}


# Builds a FastAPI test client with route dependencies overridden.
def make_client(service):
    app = create_app()
    app.dependency_overrides[get_graph_service] = lambda: service
    return TestClient(app)


# Verifies that affected endpoint returns service result.
def test_affected_endpoint_returns_service_result():
    service = StubGraphService(["system-a", "system-b"])
    client = make_client(service)

    response = client.get("/api/graph/affected/system-a")

    assert response.status_code == 200
    assert response.json() == {"affected": ["system-a", "system-b"]}
    assert service.received_system_id == "system-a"


# Verifies that health endpoint returns ok.
def test_health_endpoint_returns_ok():
    app = create_app()
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"ok": True}


# Verifies that graph routes match express response shapes.
def test_graph_routes_match_express_response_shapes():
    service = StubGraphService(["target-system"])
    client = make_client(service)

    assert client.get("/api/graph/systems").json() == {"systems": ["source-system", "target-system"]}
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
    service = StubGraphService([])
    client = make_client(service)

    response = client.post(
        "/api/graph/systems",
        json={
            "systemId": "source-system",
            "systemType": "Internal",
            "edges": [{"targetSystemId": "target-system", "protocol": "HTTP", "propagate": True}],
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
    service = StubGraphService(["target-system"])
    client = make_client(service)

    response = client.get("/api/graph/affected/source%20system")

    assert response.status_code == 200
    assert response.json() == {"affected": ["target-system"]}
    assert service.received_system_id == "source system"


# Verifies that affected endpoint returns empty list.
def test_affected_endpoint_returns_empty_list():
    service = StubGraphService([])
    client = make_client(service)

    response = client.get("/api/graph/affected/unknown-system")

    assert response.status_code == 200
    assert response.json() == {"affected": []}
