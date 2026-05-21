from backend.app.repositories.neo4j_graph_repository import (
    GET_DOWNSTREAM_QUERY,
    GET_AFFECTED_QUERY,
    Neo4jGraphRepository,
)


# Provides a test double used to isolate behavior in this test module.
class FakeResult:
    # Initializes the test double with local state.
    def __init__(self, records):
        self.records = records


# Provides a test double used to isolate behavior in this test module.
class FakeSession:
    # Initializes the test double with local state.
    def __init__(self):
        self.query = None
        self.params = None

    # Enters the fake context manager used by repository tests.
    def __enter__(self):
        return self

    # Exits the fake context manager used by repository tests.
    def __exit__(self, _exc_type, _exc, _traceback):
        return False

    # Records a fake Neo4j query execution and returns configured records.
    def run(self, query, params):
        self.query = query
        self.params = params
        return FakeResult([{"systemId": "target-system"}])


# Provides a minimal Neo4j Path double using nodes/relationships but no segments.
class FakePath:
    def __init__(self):
        self.nodes = [
            {"systemId": "source-system"},
            {"systemId": "target-system"},
        ]
        self.relationships = [
            {"protocol": "HTTP"},
        ]


# Provides a fake session for downstream path projection tests.
class FakePathSession(FakeSession):
    def run(self, query, params):
        self.query = query
        self.params = params
        return FakeResult([{"p": FakePath()}])


# Verifies that repository runs affected query with system id param.
def test_repository_runs_affected_query_with_system_id_param():
    session = FakeSession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    affected = repository.list_affected_systems("source-system")

    assert affected == ["target-system"]
    assert session.query == GET_AFFECTED_QUERY
    assert session.params == {"id": "source-system"}
    assert "toLower(failed.systemId) = toLower($id)" in session.query
    assert "coalesce(rel.propagate, true) = true" in session.query


# Verifies downstream graph handles Neo4j paths without a segments attribute.
def test_repository_maps_downstream_path_nodes_and_relationships():
    session = FakePathSession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    graph = repository.get_downstream_graph("source-system")

    assert session.query == GET_DOWNSTREAM_QUERY
    assert graph["nodes"] == [{"id": "source-system"}, {"id": "target-system"}]
    assert graph["edges"] == [
        {"from": "source-system", "to": "target-system", "protocol": "HTTP"}
    ]
