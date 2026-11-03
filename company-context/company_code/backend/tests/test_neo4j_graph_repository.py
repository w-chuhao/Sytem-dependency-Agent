"""Tests for the simplified Neo4j dependency graph repository."""

from backend.app.repositories.graph_queries import (
    GET_DOWNSTREAM_QUERY,
    GET_FULL_EDGES_QUERY,
    GET_FULL_NODES_QUERY,
    GET_SYSTEM_CANDIDATES_QUERY,
    GET_SYSTEM_RECORDS_QUERY,
    UPSERT_DEPENDENCY_ROW_QUERY,
    UPSERT_SYSTEM_NODE_QUERY,
)
from backend.app.repositories.neo4j_graph_repository import Neo4jGraphRepository


class FakeResult:
    def __init__(self, records):
        self.records = records


class FakeSession:
    def __init__(self, responder=None):
        self.responder = responder or (lambda _query, _params: [])
        self.query = None
        self.params = None
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def run(self, query, params=None):
        self.query = query
        self.params = params or {}
        self.calls.append((query, self.params))
        return FakeResult(self.responder(query, self.params))


def test_repository_runs_cycle_safe_affected_query_with_system_id_param():
    from backend.app.repositories.graph_reachability import DEPENDENCY_EDGES_QUERY, MAX_SNAPSHOT_EDGES

    session = FakeSession(lambda _query, _params: [{
        "sourceKey": "1", "sourceIsSystem": True, "sourceSystemId": "source-system", "sourceIsRoot": True,
        "targetKey": "2", "targetIsSystem": True, "targetSystemId": "target-system", "targetIsRoot": False,
        "propagate": True,
    }])
    repository = Neo4jGraphRepository(session_factory=lambda: session)
    assert repository.list_affected_systems("source-system") == ["target-system"]
    assert session.query.text == DEPENDENCY_EDGES_QUERY
    assert session.query.timeout == 15.0
    assert session.params == {"id": "source-system", "edgeLimit": MAX_SNAPSHOT_EDGES + 1}


def test_repository_maps_canonical_downstream_projection():
    class Path:
        nodes = [
            {"systemId": "source", "name": "Source", "systemType": "Internal"},
            {"systemId": "target", "name": "Target", "systemType": "External"},
        ]
        relationships = [{"propagate": False}]

    session = FakeSession(lambda _query, _params: [{"p": Path()}])
    graph = Neo4jGraphRepository(session_factory=lambda: session).get_downstream_graph("source")
    assert session.query == GET_DOWNSTREAM_QUERY
    assert graph["nodes"][0]["properties"] == {"systemId": "source", "name": "Source", "systemType": "Internal"}
    assert graph["edges"][0]["propagate"] is False


def test_repository_lists_canonical_system_records():
    records = [{"systemId": "payment-app", "name": "Payment App", "normalizedName": "paymentapp", "systemType": "Internal"}]
    session = FakeSession(lambda _query, _params: records)
    repository = Neo4jGraphRepository(session_factory=lambda: session)
    assert repository.list_system_records() == records
    assert session.query == GET_SYSTEM_RECORDS_QUERY


def test_repository_upserts_canonical_node_properties_only():
    def respond(_query, params):
        return [{"systemId": params["systemId"], "name": params["name"], "normalizedName": params["normalizedName"], "systemType": params["systemType"]}]

    session = FakeSession(respond)
    row = Neo4jGraphRepository(session_factory=lambda: session).upsert_system_node(
        {"systemId": "payment-app", "name": "Payment App", "systemType": "Internal"}
    )
    assert session.query == UPSERT_SYSTEM_NODE_QUERY
    assert session.params == {"systemId": "payment-app", "name": "Payment App", "normalizedName": "paymentapp", "systemType": "Internal"}
    assert row["name"] == "Payment App"
    assert "REMOVE source.displayName" in UPSERT_SYSTEM_NODE_QUERY


def test_repository_upserts_protocol_and_propagate_on_dependency():
    def respond(_query, params):
        return [{**params, "sourceNodeName": "Payment DB", "sourceNodeType": "Internal", "targetNodeName": "Payment App", "targetNodeType": "Internal"}]

    session = FakeSession(respond)
    row = Neo4jGraphRepository(session_factory=lambda: session).upsert_dependency_row(
        {"sourceSystemId": "payment-db", "targetSystemId": "payment-app", "protocol": "HTTPS", "propagate": True}
    )
    assert session.query == UPSERT_DEPENDENCY_ROW_QUERY
    assert session.params == {"sourceSystemId": "payment-db", "targetSystemId": "payment-app", "protocol": "HTTPS", "propagate": True}
    assert row["propagate"] is True
    assert row["protocol"] == "HTTPS"
    assert "r.protocol = $protocol" in UPSERT_DEPENDENCY_ROW_QUERY


def test_repository_maps_full_graph_without_deprecated_storage_fields():
    def respond(query, _params):
        if query == GET_FULL_NODES_QUERY:
            return [{"id": "source", "properties": {"systemId": "source", "name": "Source", "systemType": "Internal"}}]
        if query == GET_FULL_EDGES_QUERY:
            return [{"from": "source", "to": "target", "protocol": "HTTPS", "protocal": None, "interactionType": "", "impact": "", "propagate": True, "reason": "", "properties": {"protocol": "HTTPS", "propagate": True}}]
        return []

    graph = Neo4jGraphRepository(session_factory=lambda: FakeSession(respond)).get_full_graph()
    assert graph["nodes"][0]["properties"] == {"systemId": "source", "name": "Source", "systemType": "Internal"}
    assert graph["edges"][0]["protocol"] == "HTTPS"
    assert graph["edges"][0]["properties"] == {"source": "source", "target": "target", "protocol": "HTTPS", "propagate": True}


def test_candidate_query_searches_canonical_name_with_legacy_fallback():
    assert "coalesce(s.name, s.displayName" in GET_SYSTEM_CANDIDATES_QUERY
    assert "nameLower CONTAINS $queryLower" in GET_SYSTEM_CANDIDATES_QUERY


def test_generic_query_accepts_only_canonical_fields():
    session = FakeSession(lambda _query, _params: [])
    repository = Neo4jGraphRepository(session_factory=lambda: session)
    repository.query_dependency_graph(
        {"startSystemId": "AUTH", "direction": "downstream", "maxDepth": 2, "systemFilters": [{"field": "name", "operator": "contains", "value": "Payment", "scope": "target"}], "dependencyFilters": [{"field": "propagate", "operator": "equals", "value": True, "scope": "any"}], "returnShape": "graph", "groupBy": "", "limit": 25}
    )
    assert "target.name" in session.query
    assert "coalesce(rel.propagate, true)" in session.query
    assert session.params["systemFilter0"] == "Payment"
    assert session.params["dependencyFilter0"] is True
