from backend.app.services.graph_service import GraphService


class SpyRepository:
    def __init__(self):
        self.received_system_id = None

    def list_affected_systems(self, system_id):
        self.received_system_id = system_id
        return ["downstream-system"]


def test_graph_service_passes_system_id_to_repository():
    repository = SpyRepository()
    service = GraphService(repository=repository)

    affected = service.list_affected_systems("source-system")

    assert affected == ["downstream-system"]
    assert repository.received_system_id == "source-system"
