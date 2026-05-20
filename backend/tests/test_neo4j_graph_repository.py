from backend.app.repositories.neo4j_graph_repository import (
    GET_AFFECTED_QUERY,
    Neo4jGraphRepository,
)


class FakeResult:
    def __init__(self, records):
        self.records = records


class FakeSession:
    def __init__(self):
        self.query = None
        self.params = None

    def __enter__(self):
        return self

    def __exit__(self, _exc_type, _exc, _traceback):
        return False

    def run(self, query, params):
        self.query = query
        self.params = params
        return FakeResult([{"systemId": "target-system"}])


def test_repository_runs_affected_query_with_system_id_param():
    session = FakeSession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    affected = repository.list_affected_systems("source-system")

    assert affected == ["target-system"]
    assert session.query == GET_AFFECTED_QUERY
    assert session.params == {"id": "source-system"}
    assert "toLower(failed.systemId) = toLower($id)" in session.query
    assert "coalesce(rel.propagate, true) = true" in session.query
