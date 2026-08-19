"""Tests for the canonical six-column dependency CSV importer."""

from backend.app.services.csv_import import CsvImportService


class SpyGraphService:
    def __init__(self, records=None):
        self.records = list(records or [])
        self.persisted_nodes = []
        self.persisted_rows = []

    def list_system_records(self):
        return self.records

    def upsert_system_node(self, payload):
        self.persisted_nodes.append(dict(payload))
        return dict(payload)

    def upsert_dependency_row(self, payload):
        persisted = {**payload, "sourceNodeName": "", "targetNodeName": ""}
        self.persisted_rows.append(dict(payload))
        return persisted


def record(system_id, name, system_type="Internal"):
    return {"systemId": system_id, "name": name, "normalizedName": "", "systemType": system_type}


def csv(*rows):
    normalized_rows = []
    for row in rows:
        values = row.split(",")
        values.insert(4, "HTTPS" if values[2] else "")
        normalized_rows.append(",".join(values))
    return "\n".join(["source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate", *normalized_rows])


def test_preview_maps_canonical_node_only_row():
    result = CsvImportService(graph_service=SpyGraphService()).import_dependencies(
        {"csvText": csv("Payment Application,Internal,,,"), "apply": False}
    )
    mapped = result["rows"][0]["mapped"]
    assert result["hasValidationErrors"] is False
    assert mapped["sourceNodeName"] == "Payment Application"
    assert mapped["sourceSystemId"] == "payment-application"
    assert result["editableCsv"].splitlines()[0] == "source_system_id,source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate"


def test_preview_resolves_exact_target_and_allows_blank_type():
    service = CsvImportService(graph_service=SpyGraphService([record("payment-app", "Payment Application")]))
    result = service.import_dependencies({"csvText": csv("Payment DB,Internal,Payment Application,,true")})
    resolution = result["rows"][0]["mapped"]["targetResolution"]
    assert resolution["status"] == "resolved"
    assert resolution["resolvedSystemId"] == "payment-app"
    assert result["hasValidationErrors"] is False


def test_preview_resolves_one_small_target_typo():
    service = CsvImportService(graph_service=SpyGraphService([record("payment-app", "Payment Application")]))
    result = service.import_dependencies({"csvText": csv("Payment DB,Internal,Paymant Application,,true")})
    resolution = result["rows"][0]["mapped"]["targetResolution"]
    assert resolution["status"] == "resolved"
    assert resolution["matchReason"] == "Unique name typo within two edits"
    assert resolution["resolvedSystemId"] == "payment-app"


def test_preview_blocks_multiple_typo_candidates():
    systems = [record("payment-app", "Payment App"), record("payments-app", "Payments App")]
    result = CsvImportService(graph_service=SpyGraphService(systems)).import_dependencies(
        {"csvText": csv("Payment DB,Internal,Paymant App,,true")}
    )
    resolution = result["rows"][0]["mapped"]["targetResolution"]
    assert result["hasValidationErrors"] is True
    assert resolution["status"] == "ambiguous"
    assert len(resolution["candidates"]) == 2


def test_preview_blocks_partial_match_instead_of_auto_connecting():
    service = CsvImportService(graph_service=SpyGraphService([record("payment-app", "Payment Application")]))
    result = service.import_dependencies({"csvText": csv("Order App,Internal,Payment,,true")})
    assert result["hasValidationErrors"] is True
    assert result["rows"][0]["mapped"]["targetResolution"]["status"] == "ambiguous"


def test_new_target_requires_type():
    result = CsvImportService(graph_service=SpyGraphService()).import_dependencies(
        {"csvText": csv("Payment DB,Internal,New Queue,,true")}
    )
    assert result["rows"][0]["issues"] == ["Target node type is required when creating a new target."]


def test_apply_creates_new_target_before_edge():
    graph = SpyGraphService()
    result = CsvImportService(graph_service=graph).import_dependencies(
        {"csvText": csv("Payment DB,Internal,Payment Application,Internal,true"), "apply": True}
    )
    assert result["hasValidationErrors"] is False
    assert [node["systemId"] for node in graph.persisted_nodes] == ["payment-db", "payment-application"]
    assert graph.persisted_rows == [{"sourceSystemId": "payment-db", "targetSystemId": "payment-application", "protocol": "HTTPS", "propagate": True}]


def test_typed_target_with_a_nearby_name_creates_a_distinct_node():
    graph = SpyGraphService()
    result = CsvImportService(graph_service=graph).import_dependencies(
        {"csvText": csv("system_a,Internal,system_b,Internal,true"), "apply": True}
    )

    resolution = result["rows"][0]["mapped"]["targetResolution"]
    assert result["hasValidationErrors"] is False
    assert resolution["status"] == "created"
    assert resolution["resolvedSystemId"] == "system-b"
    assert [node["systemId"] for node in graph.persisted_nodes] == ["system-a", "system-b"]
    assert graph.persisted_rows == [{"sourceSystemId": "system-a", "targetSystemId": "system-b", "protocol": "HTTPS", "propagate": True}]


def test_target_created_as_source_in_same_batch_is_reused():
    graph = SpyGraphService()
    result = CsvImportService(graph_service=graph).import_dependencies(
        {"csvText": csv("Payment Application,Internal,,,", "Payment DB,Internal,Payment Application,,true"), "apply": True}
    )
    assert result["hasValidationErrors"] is False
    assert graph.persisted_rows[0]["targetSystemId"] == "payment-application"


def test_type_conflict_blocks_atomic_apply():
    graph = SpyGraphService([record("payment-app", "Payment Application", "External")])
    result = CsvImportService(graph_service=graph).import_dependencies(
        {"csvText": csv("Payment DB,Internal,Payment Application,Internal,true"), "apply": True}
    )
    assert result["hasValidationErrors"] is True
    assert graph.persisted_nodes == []
    assert graph.persisted_rows == []


def test_duplicate_edge_blocks_atomic_apply():
    graph = SpyGraphService([record("payment-app", "Payment Application")])
    result = CsvImportService(graph_service=graph).import_dependencies(
        {"csvText": csv("Payment DB,Internal,Payment Application,,true", "Payment DB,Internal,Payment Application,,false"), "apply": True}
    )
    assert result["hasValidationErrors"] is True
    assert "Duplicate dependency row" in result["rows"][1]["issues"][0]
    assert graph.persisted_nodes == []


def test_target_fields_and_boolean_validation():
    service = CsvImportService(graph_service=SpyGraphService())
    node_only = service.import_dependencies({"csvText": csv("Payment App,Internal,,External,true")})
    edge = service.import_dependencies({"csvText": csv("Payment App,Internal,Payment DB,Internal,yes")})
    assert node_only["hasValidationErrors"] is True
    assert edge["hasValidationErrors"] is True
    assert any("Invalid propagate" in issue for issue in edge["rows"][0]["issues"])


def test_source_id_is_preserved_in_the_editable_csv():
    graph = SpyGraphService()
    legacy = "source_system_id,source_display_name,source_system_type,source_tier,target_system_id,protocol,propagate\nPAYMENT_APP,Payment Application,Internal,app,,,"
    result = CsvImportService(graph_service=graph).import_dependencies({"csvText": legacy})
    assert result["hasWarnings"] is True
    assert result["rows"][0]["mapped"]["sourceSystemId"] == "PAYMENT_APP"
    assert result["editableCsv"] == "source_system_id,source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate\nPAYMENT_APP,Payment Application,Internal,,,,"


def test_existing_source_system_id_uses_the_database_identity():
    graph = SpyGraphService([record("payment-app", "Payment Application", "Internal")])
    csv_text = "source_system_id,source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate\npayment-app,Wrong name,External,Payment Database,Internal,PostgreSQL,true"

    result = CsvImportService(graph_service=graph).import_dependencies({"csvText": csv_text, "apply": True})

    mapped = result["rows"][0]["mapped"]
    assert result["hasValidationErrors"] is False
    assert mapped["sourceSystemId"] == "payment-app"
    assert mapped["sourceNodeName"] == "Payment Application"
    assert mapped["sourceNodeType"] == "Internal"
    assert graph.persisted_rows == [{"sourceSystemId": "payment-app", "targetSystemId": "payment-database", "protocol": "PostgreSQL", "propagate": True}]


def test_edge_row_requires_a_communication_protocol():
    raw_csv = "source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate\nPayment App,Internal,Payment DB,Internal,,true"

    result = CsvImportService(graph_service=SpyGraphService()).import_dependencies({"csvText": raw_csv})

    assert result["hasValidationErrors"] is True
    assert "Missing protocol value." in result["rows"][0]["issues"]
