"""Tests for neo4j graph repository behavior."""

from backend.app.repositories.neo4j_graph_repository import (
    GET_DOWNSTREAM_QUERY,
    GET_AFFECTED_QUERY,
    GET_EDGES_BY_PROTOCOL_QUERY,
    GET_FULL_EDGES_QUERY,
    GET_FULL_NODES_QUERY,
    GET_SYSTEM_CANDIDATES_QUERY,
    GET_SYSTEMS_BY_IDS_QUERY,
    UPSERT_DEPENDENCY_ROW_QUERY,
    UPSERT_SYSTEM_NODE_QUERY,
    Neo4jGraphRepository,
)


# Provides a test double used to isolate behavior in this test module.
class FakeResult:
    """Test double for fake result scenarios."""
    def __init__(self, records):
        """Internal helper for initialize the instance."""
        self.records = records


# Provides a test double used to isolate behavior in this test module.
class FakeSession:
    """Test double for fake session scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.query = None
        self.params = None

    # Enters the fake context manager used by repository tests.
    def __enter__(self):
        """Internal helper for enter."""
        return self

    # Exits the fake context manager used by repository tests.
    def __exit__(self, _exc_type, _exc, _traceback):
        """Internal helper for exit."""
        return False

    # Records a fake Neo4j query execution and returns configured records.
    def run(self, query, params):
        """Perform run."""
        self.query = query
        self.params = params
        return FakeResult([{"systemId": "target-system"}])


# Provides a minimal Neo4j Path double using nodes/relationships but no segments.
class FakePath:
    """Test double for fake path scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.nodes = [
            {"systemId": "source-system", "displayName": "Source System", "tier": "app", "environment": "prod"},
            {"systemId": "target-system", "displayName": "Target System", "tier": "database", "environment": "prod"},
        ]
        self.relationships = [
            {
                "protocol": "HTTP",
                "interactionType": "sync_api_call",
                "impact": "critical",
                "propagate": True,
                "reason": "Target is required by source.",
            },
        ]


# Provides a fake session for downstream path projection tests.
class FakePathSession(FakeSession):
    """Test double for fake path session scenarios."""
    def run(self, query, params):
        """Perform run."""
        self.query = query
        self.params = params
        return FakeResult([{"p": FakePath()}])


# Provides a fake session for grouping explicit system IDs by type.
class FakeGroupSession(FakeSession):
    """Test double for fake group session scenarios."""
    def run(self, query, params):
        """Perform run."""
        self.query = query
        self.params = params
        return FakeResult(
            [
                {
                    "systemId": "PAYMENTS-SVC",
                    "systemType": "External",
                    "tier": "app",
                    "componentKind": "service",
                    "ownerDomain": "payment",
                },
                {
                    "systemId": "AUTH-SVC",
                    "systemType": "Internal",
                    "tier": "app",
                    "componentKind": "service",
                    "ownerDomain": "identity",
                },
            ]
        )


# Provides a fake session for dependency upsert mapping tests.
class FakeUpsertSession(FakeSession):
    """Test double for fake upsert session scenarios."""
    def run(self, query, params):
        """Perform run."""
        self.query = query
        self.params = params
        return FakeResult(
            [
                {
                    "sourceSystemId": params["sourceSystemId"],
                    "sourceDisplayName": params["sourceDisplayName"],
                    "sourceSystemType": params["sourceSystemType"],
                    "sourceTier": params["sourceTier"],
                    "sourceComponentKind": params["sourceComponentKind"],
                    "sourceOwnerDomain": params["sourceOwnerDomain"],
                    "targetSystemId": params["targetSystemId"],
                    "protocol": params["protocol"],
                    "interactionType": params["interactionType"],
                    "impact": params["impact"],
                    "propagate": params["propagate"],
                    "reason": params["reason"],
                }
            ]
        )


# Provides a fake session for node-only import upsert mapping tests.
class FakeNodeUpsertSession(FakeSession):
    """Test double for fake node upsert session scenarios."""
    def run(self, query, params):
        """Perform run."""
        self.query = query
        self.params = params
        return FakeResult(
            [
                {
                    "sourceSystemId": params["sourceSystemId"],
                    "sourceDisplayName": params["sourceDisplayName"],
                    "sourceSystemType": params["sourceSystemType"],
                    "sourceTier": params["sourceTier"],
                    "sourceComponentKind": params["sourceComponentKind"],
                    "sourceOwnerDomain": params["sourceOwnerDomain"],
                }
            ]
        )


# Provides fake records for protocol-specific edge metadata tests.
class FakeProtocolSession(FakeSession):
    """Test double for fake protocol session scenarios."""
    def run(self, query, params):
        """Perform run."""
        self.query = query
        self.params = params
        return FakeResult(
            [
                {
                    "fromSystem": "source-system",
                    "toSystem": "target-system",
                    "protocol": "HTTP",
                    "interactionType": "sync_api_call",
                    "impact": "critical",
                    "propagate": True,
                    "reason": "Target is required by source.",
                    "properties": {
                        "protocol": "HTTP",
                        "interactionType": "sync_api_call",
                        "impact": "critical",
                    },
                }
            ]
        )


# Provides fake records for full graph mapping tests.
class FakeFullGraphSession(FakeSession):
    """Test double for fake full graph session scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        super().__init__()
        self.queries = []

    def run(self, query, params=None):
        """Perform run."""
        self.queries.append(query)
        if query == GET_FULL_NODES_QUERY:
            return FakeResult(
                [
                    {
                        "id": "source-system",
                        "properties": {
                        "systemId": "source-system",
                        "displayName": "Source System",
                        "tier": "app",
                        "environment": "prod",
                        },
                    }
                ]
            )
        if query == GET_FULL_EDGES_QUERY:
            return FakeResult(
                [
                    {
                        "from": "source-system",
                        "to": "target-system",
                        "protocol": "HTTP",
                        "protocal": None,
                        "interactionType": "sync_api_call",
                        "impact": "critical",
                        "propagate": True,
                        "reason": "Target is required by source.",
                        "properties": {"protocol": "HTTP"},
                    }
                ]
            )
        return FakeResult([])


class FakeGenericGraphQuerySession(FakeSession):
    """Test double for fake generic graph query session scenarios."""
    def run(self, query, params):
        """Perform run."""
        self.query = query
        self.params = params
        return FakeResult(
            [
                {
                    "nodes": [
                        {
                            "systemId": "AUTH-SVC",
                            "systemType": "Internal",
                            "tier": "app",
                        },
                        {
                            "systemId": "PAYMENTS-SVC",
                            "systemType": "Internal",
                            "tier": "app",
                        },
                    ],
                    "relationships": [
                        {
                            "protocol": "HTTP",
                            "interactionType": "sync_api_call",
                            "impact": "critical",
                            "propagate": True,
                            "reason": "Payment depends on auth.",
                        }
                    ],
                }
            ]
        )


# Verifies that repository runs affected query with system id param.
def test_repository_runs_affected_query_with_system_id_param():
    """Verify repository runs affected query with system id param."""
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
    """Verify repository maps downstream path nodes and relationships."""
    session = FakePathSession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    graph = repository.get_downstream_graph("source-system")

    assert session.query == GET_DOWNSTREAM_QUERY
    assert graph["nodes"] == [
        {
            "id": "source-system",
            "properties": {
                "systemId": "source-system",
                "displayName": "Source System",
                "tier": "app",
            },
        },
        {
            "id": "target-system",
            "properties": {
                "systemId": "target-system",
                "displayName": "Target System",
                "tier": "database",
            },
        },
    ]
    assert graph["edges"] == [
        {
            "from": "source-system",
            "to": "target-system",
            "protocol": "HTTP",
            "interactionType": "sync_api_call",
            "impact": "critical",
            "propagate": True,
            "reason": "Target is required by source.",
            "properties": {
                "source": "source-system",
                "target": "target-system",
                "protocol": "HTTP",
                "interactionType": "sync_api_call",
                "impact": "critical",
                "propagate": True,
                "reason": "Target is required by source.",
            },
        }
    ]


# Verifies grouping by type maps found and missing systems from explicit IDs.
def test_repository_groups_systems_by_type():
    """Verify repository groups systems by type."""
    session = FakeGroupSession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    grouped = repository.group_systems_by_type(["PAYMENTS-SVC", "AUTH-SVC", "MISSING-SVC", "AUTH-SVC"])

    assert session.query == GET_SYSTEMS_BY_IDS_QUERY
    assert session.params == {"systemIds": ["PAYMENTS-SVC", "AUTH-SVC", "MISSING-SVC"]}
    assert grouped == {
        "groups": [
            {"systemType": "External", "systems": ["PAYMENTS-SVC"], "count": 1},
            {"systemType": "Internal", "systems": ["AUTH-SVC"], "count": 1},
        ],
        "count": 2,
        "missingSystemIds": ["MISSING-SVC"],
    }


# Verifies grouping by tier uses the stored tier property and preserves missing IDs.
def test_repository_groups_systems_by_tier():
    """Verify repository groups systems by tier."""
    session = FakeGroupSession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    grouped = repository.group_systems_by_tier(["PAYMENTS-SVC", "AUTH-SVC", "MISSING-SVC"])

    assert session.query == GET_SYSTEMS_BY_IDS_QUERY
    assert grouped == {
        "groups": [
            {"tier": "app", "systems": ["PAYMENTS-SVC", "AUTH-SVC"], "count": 2},
        ],
        "count": 2,
        "missingSystemIds": ["MISSING-SVC"],
    }


# Verifies grouping by componentKind uses the stored componentKind property.
def test_repository_groups_systems_by_component_kind():
    """Verify repository groups systems by component kind."""
    session = FakeGroupSession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    grouped = repository.group_systems_by_component_kind(["PAYMENTS-SVC", "AUTH-SVC"])

    assert grouped == {
        "groups": [
            {"componentKind": "service", "systems": ["PAYMENTS-SVC", "AUTH-SVC"], "count": 2},
        ],
        "count": 2,
        "missingSystemIds": [],
    }


# Verifies grouping by ownerDomain uses the stored ownerDomain property.
def test_repository_groups_systems_by_owner_domain():
    """Verify repository groups systems by owner domain."""
    session = FakeGroupSession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    grouped = repository.group_systems_by_owner_domain(["PAYMENTS-SVC", "AUTH-SVC"])

    assert grouped == {
        "groups": [
            {"ownerDomain": "identity", "systems": ["AUTH-SVC"], "count": 1},
            {"ownerDomain": "payment", "systems": ["PAYMENTS-SVC"], "count": 1},
        ],
        "count": 2,
        "missingSystemIds": [],
    }


# Verifies node-only import rows are passed to the source node upsert query.
def test_repository_upserts_imported_system_node():
    """Verify repository upserts imported system node."""
    session = FakeNodeUpsertSession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    row = repository.upsert_system_node(
        {
            "sourceSystemId": "PAYMENT_CACHE",
            "sourceDisplayName": "Payment Cache",
            "sourceSystemType": "Internal",
            "sourceTier": "app",
            "sourceComponentKind": "redis",
            "sourceOwnerDomain": "payment",
        }
    )

    assert session.query == UPSERT_SYSTEM_NODE_QUERY
    assert session.params == {
        "sourceSystemId": "PAYMENT_CACHE",
        "sourceDisplayName": "Payment Cache",
        "sourceSystemType": "Internal",
        "sourceTier": "app",
        "sourceComponentKind": "redis",
        "sourceOwnerDomain": "payment",
    }
    assert row["sourceSystemId"] == "PAYMENT_CACHE"
    assert row["targetSystemId"] == ""
    assert "REMOVE source.environment" in UPSERT_SYSTEM_NODE_QUERY


# Verifies lean dependency rows are passed to the parameterized upsert query.
def test_repository_upserts_lean_dependency_row():
    """Verify repository upserts lean dependency row."""
    session = FakeUpsertSession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    row = repository.upsert_dependency_row(
        {
            "sourceSystemId": "PAYMENT_APP",
            "sourceDisplayName": "Payment App",
            "sourceSystemType": "Internal",
            "sourceTier": "app",
            "sourceComponentKind": "fastapi_service",
            "sourceOwnerDomain": "payment",
            "targetSystemId": "ORDER_APP",
            "protocol": "HTTP",
            "interactionType": "sync_api_call",
            "impact": "critical",
            "propagate": True,
            "reason": "Order checkout requires payment authorization",
        }
    )

    assert session.query == UPSERT_DEPENDENCY_ROW_QUERY
    assert session.params["interactionType"] == "sync_api_call"
    assert session.params["impact"] == "critical"
    assert session.params["reason"] == "Order checkout requires payment authorization"
    assert "targetDisplayName" not in session.params
    assert row["sourceTier"] == "app"
    assert row["interactionType"] == "sync_api_call"
    assert "REMOVE source.environment" in UPSERT_DEPENDENCY_ROW_QUERY


# Verifies protocol edge lookup returns the new relationship metadata.
def test_repository_maps_protocol_edges_with_dependency_metadata():
    """Verify repository maps protocol edges with dependency metadata."""
    session = FakeProtocolSession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    edges = repository.list_edges_by_protocol("HTTP")

    assert session.query == GET_EDGES_BY_PROTOCOL_QUERY
    assert session.params == {"protocol": "HTTP"}
    assert edges == [
        {
            "fromSystem": "source-system",
            "toSystem": "target-system",
            "protocol": "HTTP",
            "interactionType": "sync_api_call",
            "impact": "critical",
            "propagate": True,
            "reason": "Target is required by source.",
            "properties": {
                "protocol": "HTTP",
                "interactionType": "sync_api_call",
                "impact": "critical",
            },
        }
    ]


# Verifies full graph edges expose tier-aware relationship metadata.
def test_repository_maps_full_graph_edge_metadata():
    """Verify repository maps full graph edge metadata."""
    session = FakeFullGraphSession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    graph = repository.get_full_graph()

    assert graph["edges"] == [
        {
            "from": "source-system",
            "to": "target-system",
            "protocol": "HTTP",
            "protocal": None,
            "interactionType": "sync_api_call",
            "impact": "critical",
            "propagate": True,
            "reason": "Target is required by source.",
            "properties": {
                "source": "source-system",
                "target": "target-system",
                "protocol": "HTTP",
                "protocal": None,
                "interactionType": "sync_api_call",
                "impact": "critical",
                "propagate": True,
                "reason": "Target is required by source.",
            },
        }
    ]


# Verifies system reference candidates search display names as well as IDs.
def test_repository_candidate_query_searches_display_name():
    """Verify repository candidate query searches display name."""
    assert "coalesce(s.displayName" in GET_SYSTEM_CANDIDATES_QUERY
    assert "nameLower CONTAINS $queryLower" in GET_SYSTEM_CANDIDATES_QUERY


# Verifies dependency imports do not create missing target systems.
def test_dependency_upsert_query_matches_existing_target():
    """Verify dependency upsert query matches existing target."""
    assert "MATCH (target:System {systemId: $targetSystemId})" in UPSERT_DEPENDENCY_ROW_QUERY
    assert "MERGE (target:System {systemId: $targetSystemId})" not in UPSERT_DEPENDENCY_ROW_QUERY


def test_repository_builds_bounded_generic_dependency_graph_query():
    """Verify repository builds bounded generic dependency graph query."""
    session = FakeGenericGraphQuerySession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    graph = repository.query_dependency_graph(
        {
            "startSystemId": "AUTH-SVC",
            "direction": "downstream",
            "maxDepth": 3,
            "systemFilters": [{"field": "ownerDomain", "operator": "equals", "value": "payment", "scope": "target"}],
            "dependencyFilters": [{"field": "impact", "operator": "equals", "value": "critical", "scope": "any"}],
            "returnShape": "graph",
            "groupBy": "",
            "limit": 25,
        }
    )

    assert "MATCH (start:System)" in session.query
    assert "[rels:AFFECTS*1..3]" in session.query
    assert "target.ownerDomain" in session.query
    assert "all(rel IN rels WHERE" in session.query
    assert "LIMIT $limit" in session.query
    assert session.params == {
        "limit": 25,
        "startSystemId": "AUTH-SVC",
        "systemFilter0": "payment",
        "dependencyFilter0": "critical",
    }
    assert graph["nodes"][0]["id"] == "AUTH-SVC"
    assert graph["edges"] == [
        {
            "from": "AUTH-SVC",
            "to": "PAYMENTS-SVC",
            "protocol": "HTTP",
            "interactionType": "sync_api_call",
            "impact": "critical",
            "propagate": True,
            "reason": "Payment depends on auth.",
            "properties": {
                "source": "AUTH-SVC",
                "target": "PAYMENTS-SVC",
                "protocol": "HTTP",
                "interactionType": "sync_api_call",
                "impact": "critical",
                "propagate": True,
                "reason": "Payment depends on auth.",
            },
        }
    ]


def test_repository_groups_generic_dependency_graph_query_results():
    """Verify repository groups generic dependency graph query results."""
    session = FakeGenericGraphQuerySession()
    repository = Neo4jGraphRepository(session_factory=lambda: session)

    grouped = repository.query_dependency_graph(
        {
            "startSystemId": "",
            "direction": "downstream",
            "maxDepth": 1,
            "systemFilters": [],
            "dependencyFilters": [{"field": "protocol", "operator": "equals", "value": "HTTP", "scope": "any"}],
            "returnShape": "groups",
            "groupBy": "impact",
            "limit": 100,
        }
    )

    assert "MATCH path = (source:System)-[rel:AFFECTS]->(target:System)" in session.query
    assert grouped == {
        "groups": [
            {
                "impact": "critical",
                "edges": [{"from": "AUTH-SVC", "to": "PAYMENTS-SVC"}],
                "count": 1,
            }
        ],
        "count": 1,
    }