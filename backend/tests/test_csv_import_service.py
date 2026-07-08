"""Tests for csv import service behavior."""

from backend.app.services.csv_import import CsvImportService


# Provides a test double used to isolate behavior in this test module.
class NoopCanonicalizer:
    # Returns the mapped record unchanged for import-service tests.
    """Test double for noop canonicalizer scenarios."""
    def canonicalize(self, _raw_row, mapped_record, _filename):
        """Perform canonicalize."""
        return mapped_record


# Provides a test double used to isolate behavior in this test module.
class SpyGraphService:
    """Test support class for spy graph service cases."""
    def __init__(self, existing_system_ids=None):
        """Internal helper for initialize the instance."""
        self.persisted_rows = []
        self.persisted_nodes = []
        self.existing_system_ids = {
            system_id.lower()
            for system_id in (existing_system_ids or ["PAYMENTS-SVC", "ORDER_APP"])
        }

    # Returns a fake system when a target already exists in the graph.
    def get_system_by_id(self, system_id):
        """Return system by id."""
        if str(system_id or "").lower() in self.existing_system_ids:
            return {"systemId": system_id}
        return None

    # Records source nodes that would be persisted by the graph service.
    def upsert_system_node(self, payload):
        """Perform upsert system node."""
        self.persisted_nodes.append(payload)
        return {
            "sourceSystemId": payload["sourceSystemId"],
            "targetSystemId": "",
        }

    # Records dependency rows that would be persisted by the graph service.
    def upsert_dependency_row(self, payload):
        """Perform upsert dependency row."""
        self.persisted_rows.append(payload)
        return {
            "sourceSystemId": payload["sourceSystemId"],
            "targetSystemId": payload["targetSystemId"],
            "protocol": payload["protocol"],
            "propagate": payload["propagate"],
        }


# Builds the service under test with fake collaborators.
def make_service(graph_service=None):
    """Perform make service."""
    return CsvImportService(
        graph_service=graph_service or SpyGraphService(),
        canonicalizer=NoopCanonicalizer(),
    )


# Verifies that csv import preview flags duplicate dependency rows.
def test_csv_import_preview_flags_duplicate_dependency_rows():
    """Verify csv import preview flags duplicate dependency rows."""
    service = make_service()
    csv_text = "\n".join(
        [
            "source_system_id,target_system_id,source_system_type,protocol,interaction_type,impact,propagate",
            "AUTH-SVC,PAYMENTS-SVC,Internal,HTTP,sync_api_call,critical,true",
            "auth-svc,payments-svc,Internal,http,sync_api_call,critical,true",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": False})

    assert result["hasValidationErrors"] is True
    assert result["importedCount"] == 0
    assert result["skippedCount"] == 2
    assert result["rows"][0]["issues"] == []
    assert result["rows"][1]["issues"] == ["Duplicate dependency row. Matches row 2."]
    assert result["rows"][1]["mapped"]["issues"] == ["Duplicate dependency row. Matches row 2."]


# Verifies that csv import apply does not persist when duplicate exists.
def test_csv_import_apply_does_not_persist_when_duplicate_exists():
    """Verify csv import apply does not persist when duplicate exists."""
    graph_service = SpyGraphService()
    service = make_service(graph_service)
    csv_text = "\n".join(
        [
            "source_system_id,target_system_id,source_system_type,protocol,interaction_type,impact,propagate",
            "AUTH-SVC,PAYMENTS-SVC,Internal,HTTP,sync_api_call,critical,true",
            "AUTH-SVC,PAYMENTS-SVC,Internal,HTTP,sync_api_call,critical,true",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": True})

    assert result["hasValidationErrors"] is True
    assert result["importedCount"] == 0
    assert result["skippedCount"] == 2
    assert graph_service.persisted_rows == []
    assert graph_service.persisted_nodes == []


# Verifies that the lean import format maps source and edge metadata.
def test_csv_import_preview_maps_lean_dependency_rows():
    """Verify csv import preview maps lean dependency rows."""
    service = make_service()
    csv_text = "\n".join(
        [
            "source_system_id,source_display_name,source_system_type,source_tier,source_component_kind,source_owner_domain,target_system_id,target_display_name,target_system_type,target_tier,target_component_kind,target_owner_domain,protocol,interaction_type,impact,propagate,reason",
            "PAYMENT_APP,Payment App,Internal,app,FastAPI Service,Payment,ORDER_APP,Order App,Internal,app,Spring Service,Order,HTTP,Sync API Call,Critical,true,Order checkout requires payment authorization",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": False})
    mapped = result["rows"][0]["mapped"]

    assert result["hasValidationErrors"] is False
    assert mapped == {
        "action": "upsert",
        "sourceSystemId": "PAYMENT_APP",
        "sourceDisplayName": "Payment App",
        "sourceSystemType": "Internal",
        "sourceTier": "app",
        "sourceComponentKind": "fastapi_service",
        "sourceOwnerDomain": "payment",
        "targetSystemId": "ORDER_APP",
        "targetDisplayName": "Order App",
        "targetSystemType": "Internal",
        "targetTier": "app",
        "targetComponentKind": "spring_service",
        "targetOwnerDomain": "order",
        "protocol": "HTTP",
        "interactionType": "sync_api_call",
        "impact": "critical",
        "propagate": True,
        "reason": "Order checkout requires payment authorization",
        "confidence": 0.65,
        "issues": [],
    }


# Verifies that node-only rows create or update the source system without edge metadata.
def test_csv_import_apply_persists_node_only_rows():
    """Verify csv import apply persists node only rows."""
    graph_service = SpyGraphService()
    service = make_service(graph_service)
    csv_text = "\n".join(
        [
            "source_system_id,source_display_name,source_system_type,source_tier,source_component_kind,source_owner_domain,target_system_id,protocol,interaction_type,impact,propagate,reason",
            "PAYMENT_CACHE,Payment Cache,Internal,app,redis,payment,,,,,,",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": True})

    assert result["hasValidationErrors"] is False
    assert result["importedCount"] == 1
    assert graph_service.persisted_nodes[0]["sourceSystemId"] == "PAYMENT_CACHE"
    assert graph_service.persisted_nodes[0]["sourceTier"] == "app"
    assert graph_service.persisted_rows == []
    assert result["editableCsv"].splitlines()[1].endswith("payment,,,,,,")


# Verifies that apply sends lean dependency payloads to graph persistence.
def test_csv_import_apply_persists_lean_dependency_rows():
    """Verify csv import apply persists lean dependency rows."""
    graph_service = SpyGraphService()
    service = make_service(graph_service)
    csv_text = "\n".join(
        [
            "source_system_id,source_tier,target_system_id,protocol,interaction_type,impact,propagate",
            "PAYMENT_DB,db,ORDER_APP,jdbc,database_dependency,critical,true",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": True})

    assert result["hasValidationErrors"] is False
    assert result["importedCount"] == 1
    assert graph_service.persisted_rows[0]["sourceTier"] == "database"
    assert graph_service.persisted_rows[0]["targetSystemId"] == "ORDER_APP"
    assert graph_service.persisted_rows[0]["interactionType"] == "database_dependency"
    assert graph_service.persisted_rows[0]["impact"] == "critical"


# Verifies that targets planned as source nodes in the same CSV batch are valid.
def test_csv_import_accepts_target_created_in_same_batch():
    """Verify csv import accepts target created in same batch."""
    graph_service = SpyGraphService(existing_system_ids=[])
    service = make_service(graph_service)
    csv_text = "\n".join(
        [
            "source_system_id,source_display_name,source_system_type,source_tier,source_component_kind,source_owner_domain,target_system_id,protocol,interaction_type,impact,propagate,reason",
            "PAYMENT_APP,Payment App,Internal,app,service,payment,,,,,,",
            "PAYMENT_DB,Payment DB,Internal,database,postgres,payment,PAYMENT_APP,jdbc,database_dependency,critical,true,Payment app requires payment DB",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": True})

    assert result["hasValidationErrors"] is False
    assert result["importedCount"] == 2
    assert [row["sourceSystemId"] for row in graph_service.persisted_nodes] == [
        "PAYMENT_APP",
        "PAYMENT_DB",
    ]
    assert graph_service.persisted_rows[0]["sourceSystemId"] == "PAYMENT_DB"
    assert graph_service.persisted_rows[0]["targetSystemId"] == "PAYMENT_APP"


# Verifies the preferred import shape: one row creates a node and optional edge.
def test_csv_import_imports_three_tier_system_with_edges_in_same_rows():
    """Verify csv import imports three tier system with edges in same rows."""
    graph_service = SpyGraphService(existing_system_ids=["ORDER_APP"])
    service = make_service(graph_service)
    csv_text = "\n".join(
        [
            "source_system_id,source_display_name,source_system_type,source_tier,source_component_kind,source_owner_domain,target_system_id,protocol,interaction_type,impact,propagate,reason",
            "AUTH_WEB,Auth Web Portal,Internal,web,frontend,auth,,,,,,",
            "AUTH_APP,Auth Application,Internal,app,service,auth,ORDER_APP,https,sync_api_call,critical,true,Order app depends on auth app for login and session validation",
            "AUTH_DB,Auth Database,Internal,database,postgres,auth,AUTH_APP,jdbc,database_dependency,critical,true,Auth app requires auth database for user sessions and credentials",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": True})

    assert result["hasValidationErrors"] is False
    assert result["importedCount"] == 3
    assert [row["sourceSystemId"] for row in graph_service.persisted_nodes] == [
        "AUTH_WEB",
        "AUTH_APP",
        "AUTH_DB",
    ]
    assert [
        (row["sourceSystemId"], row["targetSystemId"])
        for row in graph_service.persisted_rows
    ] == [
        ("AUTH_APP", "ORDER_APP"),
        ("AUTH_DB", "AUTH_APP"),
    ]


# Verifies edge rows can rely on existing source metadata instead of repeating it.
def test_csv_import_allows_sparse_existing_source_edge_rows():
    """Verify csv import allows sparse existing source edge rows."""
    graph_service = SpyGraphService(existing_system_ids=["PAYMENT_DB", "PAYMENT_APP"])
    service = make_service(graph_service)
    csv_text = "\n".join(
        [
            "source_system_id,target_system_id,protocol,interaction_type,impact,propagate,reason",
            "PAYMENT_DB,PAYMENT_APP,jdbc,database_dependency,critical,true,Payment app requires payment DB",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": True})

    assert result["hasValidationErrors"] is False
    assert result["importedCount"] == 1
    assert graph_service.persisted_nodes[0]["sourceSystemId"] == "PAYMENT_DB"
    assert graph_service.persisted_nodes[0]["sourceDisplayName"] == ""
    assert graph_service.persisted_rows[0]["sourceSystemId"] == "PAYMENT_DB"


# Verifies that invalid metadata blocks apply before any graph writes.
def test_csv_import_apply_rejects_invalid_tier_and_impact():
    """Verify csv import apply rejects invalid tier and impact."""
    graph_service = SpyGraphService()
    service = make_service(graph_service)
    csv_text = "\n".join(
        [
            "source_system_id,source_tier,target_system_id,target_tier,protocol,impact,propagate",
            "PAYMENT_APP,business,ORDER_APP,app,HTTP,blocking,true",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": True})

    assert result["hasValidationErrors"] is True
    assert result["importedCount"] == 0
    assert graph_service.persisted_rows == []
    assert graph_service.persisted_nodes == []
    assert result["rows"][0]["issues"] == [
        "Missing interaction type.",
        "Mapped row is missing interactionType.",
        "source_tier must be one of app, customer, database, external, queue, web.",
        "impact must be one of critical, degraded, informational, non_blocking.",
    ]


# Verifies that edge rows require an existing target system.
def test_csv_import_preview_rejects_missing_target_system():
    """Verify csv import preview rejects missing target system."""
    service = make_service(SpyGraphService(existing_system_ids=[]))
    csv_text = "\n".join(
        [
            "source_system_id,target_system_id,protocol,interaction_type,impact,propagate",
            "PAYMENT_DB,PAYMENT_APP,jdbc,database_dependency,critical,true",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": False})

    assert result["hasValidationErrors"] is True
    assert result["rows"][0]["issues"] == ['Target system "PAYMENT_APP" does not exist.']


# Verifies that target metadata in old full CSV rows is ignored by editable output.
def test_csv_import_editable_csv_uses_lean_headers_for_full_rows():
    """Verify csv import editable csv uses lean headers for full rows."""
    service = make_service()
    csv_text = "\n".join(
        [
            "source_system_id,source_tier,target_system_id,target_tier,protocol,interaction_type,impact,propagate",
            "PAYMENT_DB,database,ORDER_APP,app,jdbc,database_dependency,critical,true",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": False})

    assert result["hasValidationErrors"] is False
    assert result["editableCsv"].splitlines()[0] == (
        "source_system_id,source_display_name,source_system_type,source_tier,"
        "source_component_kind,source_owner_domain,target_system_id,"
        "protocol,interaction_type,impact,propagate,reason"
    )