from backend.app.services.evidence.service import EvidenceService
from types import SimpleNamespace
from uuid import uuid4


def test_event_csv_extracts_rows_and_searchable_chunks():
    service = EvidenceService.__new__(EvidenceService)

    result = service._extract(
        "event",
        ".csv",
        b"timestamp,type,message\n2026-08-19T10:00:00Z,incident,Payment API timed out\n",
    )

    assert result["preview"]["recordCount"] == 1
    assert result["rows"][0]["type"] == "incident"
    assert result["chunks"] == ["Payment API timed out"]


def test_metric_csv_requires_system_reference():
    service = EvidenceService.__new__(EvidenceService)

    try:
        service._extract("metric", ".csv", b"timestamp,metric,value\n2026-08-19T10:00:00Z,cpu,95\n")
    except ValueError as error:
        assert "timestamp, metric, value, system" in str(error)
    else:
        raise AssertionError("Expected metric validation to reject a missing system field.")


def test_memory_draft_is_generated_but_not_promoted(tmp_path):
    source_id = str(uuid4())
    report = tmp_path / "incident.txt"
    report.write_text("Payment Gateway timed out and Order Application orders were pending.", encoding="utf-8")

    class Repository:
        def source(self, requested_id, scope_id):
            return {"id": requested_id, "storage_path": str(report), "original_filename": "incident.txt", "metadata": {"categorySlug": "incident_report"}}

    class TextClient:
        def generate_text(self, prompt, purpose):
            assert "Payment Gateway timed out" in prompt
            assert purpose == "evidence memory draft"
            return '{"memoryType":"investigation_summary","title":"Payment Gateway timeout","summary":"Payment Gateway timeouts left Order Application orders pending."}'

    service = EvidenceService.__new__(EvidenceService)
    service.repository = Repository()
    service.text_client = TextClient()
    service.settings = SimpleNamespace(memory_pipeline_max_source_chars=12000)

    result = service.draft_memory(source_id, scope_id="default-team")

    assert result == {"memoryType": "investigation_summary", "title": "Payment Gateway timeout", "summary": "Payment Gateway timeouts left Order Application orders pending."}


def test_memory_draft_rejects_invalid_model_response():
    service = EvidenceService.__new__(EvidenceService)

    try:
        service._parse_memory_draft("not JSON")
    except ValueError as error:
        assert "invalid memory draft" in str(error)
    else:
        raise AssertionError("Expected malformed model output to be rejected.")
