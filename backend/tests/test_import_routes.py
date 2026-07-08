"""Tests for import routes behavior."""

from fastapi.testclient import TestClient

from backend.app.api.import_routes import get_csv_import_service
from backend.app.main import create_app


# Provides a test double used to isolate behavior in this test module.
class StubCsvImportService:
    """Test double for stub csv import service scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.payload = None

    def import_dependencies(self, payload):
        """Perform import dependencies."""
        self.payload = payload
        return {
            "parsedRowCount": 1,
            "importedCount": 0,
            "skippedCount": 1,
            "hasValidationErrors": False,
            "editableCsv": "source_system_id,target_system_id",
            "rows": [],
        }


# Builds a FastAPI test client with route dependencies overridden.
def make_client(service):
    """Perform make client."""
    app = create_app()
    app.dependency_overrides[get_csv_import_service] = lambda: service
    return TestClient(app)


# Verifies that import csv json payload returns preview mode.
def test_import_csv_json_payload_returns_preview_mode():
    """Verify import csv json payload returns preview mode."""
    service = StubCsvImportService()
    client = make_client(service)

    response = client.post(
        "/api/import/csv",
        json={"csvText": "source,target\nA,B", "filename": "deps.csv", "apply": False},
    )

    assert response.status_code == 200
    assert response.json()["mode"] == "preview"
    assert service.payload == {
        "csvText": "source,target\nA,B",
        "filename": "deps.csv",
        "apply": False,
    }


# Verifies that import csv raw text payload returns apply mode.
def test_import_csv_raw_text_payload_returns_apply_mode():
    """Verify import csv raw text payload returns apply mode."""
    service = StubCsvImportService()
    client = make_client(service)

    response = client.post(
        "/api/import/csv?filename=deps.csv&apply=true",
        content="source,target\nA,B",
        headers={"Content-Type": "text/csv"},
    )

    assert response.status_code == 200
    assert response.json()["mode"] == "apply"
    assert service.payload == {
        "csvText": "source,target\nA,B",
        "filename": "deps.csv",
        "apply": True,
    }


# Verifies that import csv rejects missing csv text.
def test_import_csv_rejects_missing_csv_text():
    """Verify import csv rejects missing csv text."""
    service = StubCsvImportService()
    client = make_client(service)

    response = client.post("/api/import/csv", json={"csvText": ""})

    assert response.status_code == 400
    assert response.json() == {"error": "csvText is required."}