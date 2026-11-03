from backend.app.services.evidence.service import EvidenceService
from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.app.services.evidence.document_processor import EvidenceChunk, EvidenceDocumentProcessor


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


def test_system_candidates_match_stable_ids_and_display_names():
    class GraphRepository:
        def list_system_records(self):
            return [
                {"systemId": "payment-api", "name": "Payment API"},
                {"systemId": "order-api", "name": "Order API"},
            ]

    service = EvidenceService.__new__(EvidenceService)
    service.graph_repository = GraphRepository()

    assert service._system_candidates("payment-api affected the Order API") == [
        "payment-api",
        "order-api",
    ]


def test_preview_reuses_an_existing_non_failed_checksum_source():
    source_id = uuid4()

    class Repository:
        def reusable_source(self, scope_id, checksum):
            assert scope_id == "default-team"
            assert checksum
            return {
                "id": source_id, "status": "active",
                "metadata": {
                    "categorySlug": "incident_report", "classification": {"method": "ai", "confidence": 0.99},
                    "preview": {"textCharacters": 42, "chunkCount": 1}, "candidateSystemIds": ["payment-api"],
                },
            }

    service = EvidenceService.__new__(EvidenceService)
    service.repository = Repository()
    service.settings = SimpleNamespace(evidence_max_upload_bytes=10_000_000)

    result = service.preview_upload(user_id="user-a", scope_id="default-team", category_slug="", filename="report.txt", content_type="text/plain", content=b"same file")

    assert result["sourceId"] == str(source_id)
    assert result["status"] == "active"
    assert result["reused"] is True


def test_memory_draft_is_generated_but_not_promoted(tmp_path):
    source_id = str(uuid4())
    report = tmp_path / "incident.txt"
    report.write_text("Payment Gateway timed out and Order Application orders were pending.", encoding="utf-8")

    class Repository:
        def source(self, requested_id, scope_id):
            return {"id": requested_id, "storage_path": str(report), "original_filename": "incident.txt", "metadata": {"categorySlug": "incident_report"}}

        def source_systems(self, requested_source_id):
            assert str(requested_source_id) == source_id
            return [{"systemId": "payment-gateway"}, {"systemId": "order-app"}]

    class TextClient:
        def __init__(self):
            self.prompts = []

        def generate_text(self, prompt, purpose):
            self.prompts.append(prompt)
            assert "Payment Gateway timed out" in prompt
            if purpose == "evidence memory draft notes":
                return '{"notes":["Payment Gateway timed out.","Order Application orders were pending.","The source identifies a payment timeout.","The source identifies pending orders.","No resolution is stated in the source."]}'
            assert purpose == "evidence memory draft synthesis"
            return '{"memoryType":"investigation_summary","title":"Payment Gateway timeout","summary":"Payment Gateway timeouts left Order Application orders pending.","confidence":0.92}'

    service = EvidenceService.__new__(EvidenceService)
    service.repository = Repository()
    text_client = TextClient()
    service.text_client = text_client
    service.document_processor = EvidenceDocumentProcessor()
    service.settings = SimpleNamespace(memory_pipeline_max_source_chars=12000)

    result = service.draft_memory(source_id, scope_id="default-team")

    assert result == {"memoryType": "investigation_summary", "title": "Payment Gateway timeout", "summary": "Payment Gateway timeouts left Order Application orders pending.", "confidence": 0.92}
    assert 'Confirmed related system IDs: ["payment-gateway", "order-app"]' in text_client.prompts[-1]


def test_memory_draft_combines_selected_sources_with_their_system_ids(tmp_path):
    profile_id = uuid4()
    incident_id = uuid4()
    profile = tmp_path / "profile.txt"
    incident = tmp_path / "incident.txt"
    profile.write_text("Maintenance procedures are documented for the payment service.", encoding="utf-8")
    incident.write_text("A payment-service incident required a controlled restart.", encoding="utf-8")

    sources = {
        str(profile_id): {"id": profile_id, "storage_path": str(profile), "original_filename": "profile.txt", "metadata": {"categorySlug": "system_profile"}},
        str(incident_id): {"id": incident_id, "storage_path": str(incident), "original_filename": "incident.txt", "metadata": {"categorySlug": "incident_report"}},
    }

    class Repository:
        def source(self, requested_id, _scope_id):
            return sources[str(requested_id)]

        def source_systems(self, requested_id):
            return [{"systemId": "payment-service"}] if requested_id == profile_id else []

    class TextClient:
        def __init__(self):
            self.prompts = []

        def generate_text(self, prompt, purpose):
            self.prompts.append(prompt)
            if purpose == "evidence memory draft notes":
                return '{"notes":["The source contains operational evidence.","The source names a payment service.","The source describes maintenance or incident facts.","The source does not establish unrelated facts.","The source can support a reviewed summary."]}'
            return '{"memoryType":"investigation_summary","title":"Payment service evidence","summary":"The selected evidence documents payment-service maintenance and a controlled restart.","confidence":0.9}'

    text_client = TextClient()
    service = EvidenceService.__new__(EvidenceService)
    service.repository = Repository()
    service.text_client = text_client
    service.document_processor = EvidenceDocumentProcessor()
    service.settings = SimpleNamespace(memory_pipeline_max_source_chars=12000)

    result = service.draft_memory([str(profile_id), str(incident_id)], scope_id="default-team")

    assert result["title"] == "Payment service evidence"
    assert '"category": "system_profile"' in text_client.prompts[-1]
    assert '"category": "incident_report"' in text_client.prompts[-1]
    assert 'Confirmed related system IDs: ["payment-service"]' in text_client.prompts[-1]


def test_memory_draft_batches_a_large_document_before_synthesis(tmp_path):
    source_id = str(uuid4())
    report = tmp_path / "large.txt"
    report.write_text("x" * 25_000, encoding="utf-8")

    class Repository:
        def source(self, _requested_id, _scope_id):
            return {"id": source_id, "storage_path": str(report), "original_filename": "large.txt", "metadata": {"categorySlug": "incident_report"}}

        def source_systems(self, _requested_source_id):
            return []

    class Processor:
        def process_text(self, _text, filename):
            return [EvidenceChunk(f"batch-{index} " + "x" * 990, 334, {"filename": filename}) for index in range(25)]

    class TextClient:
        def __init__(self): self.calls = []
        def generate_text(self, prompt, purpose):
            self.calls.append((prompt, purpose))
            if purpose == "evidence memory draft notes":
                return '{"notes":["A bounded batch fact.","The report identifies the service.","The report records an incident.","The incident affected requests.","The report supports further review."]}'
            return '{"memoryType":"investigation_summary","title":"Large report","summary":"The report contains bounded batch facts.","confidence":0.8}'

    text_client = TextClient()
    service = EvidenceService.__new__(EvidenceService)
    service.repository = Repository()
    service.text_client = text_client
    service.document_processor = Processor()
    service.settings = SimpleNamespace(memory_pipeline_max_source_chars=120_000)

    result = service.draft_memory(source_id, scope_id="default-team")

    assert result["title"] == "Large report"
    assert [purpose for _prompt, purpose in text_client.calls] == [
        "evidence memory draft notes",
        "evidence memory draft notes",
        "evidence memory draft notes",
        "evidence memory draft synthesis",
    ]


def test_memory_draft_rejects_documents_that_exceed_twelve_batches(tmp_path):
    source_id = str(uuid4())
    report = tmp_path / "too-large.txt"
    report.write_text("x" * 156_000, encoding="utf-8")

    class Repository:
        def source(self, _requested_id, _scope_id):
            return {"id": source_id, "storage_path": str(report), "original_filename": "too-large.txt", "metadata": {"categorySlug": "incident_report"}}

        def source_systems(self, _requested_source_id):
            return []

    class Processor:
        def process_text(self, _text, filename):
            return [EvidenceChunk("x" * 12_000, 4_000, {"filename": filename}) for _ in range(13)]

    service = EvidenceService.__new__(EvidenceService)
    service.repository = Repository()
    service.document_processor = Processor()
    service.settings = SimpleNamespace(memory_pipeline_max_source_chars=200_000)

    with pytest.raises(ValueError, match="more than 12 memory-draft batches"):
        service.draft_memory(source_id, scope_id="default-team")


def test_memory_draft_repairs_invalid_notes_and_final_json_once(tmp_path):
    source_id = str(uuid4())
    report = tmp_path / "repair.txt"
    report.write_text("Payment incident", encoding="utf-8")

    class Repository:
        def source(self, _requested_id, _scope_id):
            return {"id": source_id, "storage_path": str(report), "original_filename": "repair.txt", "metadata": {"categorySlug": "incident_report"}}

        def source_systems(self, _requested_source_id):
            return []

    class TextClient:
        def __init__(self):
            self.calls = []
            self.responses = {
                "evidence memory draft notes": ["not-json", '{"notes":["Gateway timed out.","The report identifies the service.","The report records an incident.","The incident affected requests.","The report supports further review."]}'],
                "evidence memory draft synthesis": ["not-json", '```json\n{"memoryType":"failure_pattern","title":"Gateway timeout","summary":"Gateway timed out.","confidence":0.9}\n```'],
            }
        def generate_text(self, _prompt, purpose):
            self.calls.append(purpose)
            return self.responses[purpose].pop(0)

    text_client = TextClient()
    service = EvidenceService.__new__(EvidenceService)
    service.repository = Repository()
    service.text_client = text_client
    service.document_processor = EvidenceDocumentProcessor()
    service.settings = SimpleNamespace(memory_pipeline_max_source_chars=12_000)

    result = service.draft_memory(source_id, scope_id="default-team")

    assert result["memoryType"] == "failure_pattern"
    assert text_client.calls == [
        "evidence memory draft notes",
        "evidence memory draft notes",
        "evidence memory draft synthesis",
        "evidence memory draft synthesis",
    ]


def test_memory_draft_empty_model_response_retries_without_queuing_memory(tmp_path):
    source_id = str(uuid4())
    report = tmp_path / "empty.txt"
    report.write_text("Payment incident", encoding="utf-8")

    class Repository:
        def source(self, _requested_id, _scope_id):
            return {"id": source_id, "storage_path": str(report), "original_filename": "empty.txt", "metadata": {"categorySlug": "incident_report"}}

        def source_systems(self, _requested_source_id):
            return []

    class TextClient:
        def __init__(self): self.calls = 0
        def generate_text(self, _prompt, _purpose):
            self.calls += 1
            raise RuntimeError("The AI model returned no final response content.")

    text_client = TextClient()
    service = EvidenceService.__new__(EvidenceService)
    service.repository = Repository()
    service.text_client = text_client
    service.document_processor = EvidenceDocumentProcessor()
    service.settings = SimpleNamespace(memory_pipeline_max_source_chars=12_000)

    with pytest.raises(ValueError, match="batch notes service was unavailable"):
        service.draft_memory(source_id, scope_id="default-team")
    assert text_client.calls == 2


def test_memory_draft_rejects_invalid_model_response():
    service = EvidenceService.__new__(EvidenceService)

    try:
        service._parse_memory_draft("not JSON")
    except ValueError as error:
        assert "invalid memory draft" in str(error)
    else:
        raise AssertionError("Expected malformed model output to be rejected.")


def test_ai_json_parser_accepts_fenced_json_with_a_short_preamble():
    service = EvidenceService.__new__(EvidenceService)

    parsed = service._parse_ai_json('Here is the result:\n```json\n{"sections": []}\n```')

    assert parsed == {"sections": []}


def test_section_classification_marks_a_document_mixed_only_when_both_types_are_confident():
    service = EvidenceService.__new__(EvidenceService)
    sections = [
        {"sectionId": "section-1", "category": "system_profile", "confidence": 0.95},
        {"sectionId": "section-2", "category": "incident_report", "confidence": 0.92},
    ]

    category, classification = service._resolve_category("", "mixed.docx", b"unused", sections)

    assert category == "mixed_document"
    assert classification["mixed"] is True


def test_mixed_confirmation_creates_one_child_source_per_category():
    parent_id = uuid4()

    class Repository:
        def __init__(self): self.created = []; self.systems = []; self.jobs = []; self.statuses = []
        def category(self, slug): return {"id": uuid4(), "slug": slug}
        def create_source(self, source): self.created.append(source); return source
        def replace_systems(self, source_id, systems): self.systems.append((source_id, systems))
        def create_job(self, job_id, source_id): self.jobs.append((job_id, source_id)); return {"id": job_id}
        def set_source_status(self, source_id, status): self.statuses.append((source_id, status))

    service = EvidenceService.__new__(EvidenceService)
    service.repository = Repository()
    source = {
        "id": parent_id, "user_id": "user-a", "scope_id": "default-team", "title": "mixed", "original_filename": "mixed.docx",
        "content_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "storage_path": "/tmp/mixed.docx", "checksum": "checksum",
        "metadata": {"sections": [
            {"sectionId": "section-1", "candidateSystemIds": ["order-app"]},
            {"sectionId": "section-2", "candidateSystemIds": ["payment-gateway"]},
        ]},
    }

    result = service._confirm_mixed_source(source, "default-team", [
        {"sectionId": "section-1", "category": "system_profile", "systemIds": ["order-app"], "included": True},
        {"sectionId": "section-2", "category": "incident_report", "systemIds": ["payment-gateway"], "included": True},
    ])

    assert {child["category"] for child in result["children"]} == {"system_profile", "incident_report"}
    assert len(service.repository.created) == 2
    assert {tuple(item["metadata"]["selectedSectionIds"]) for item in service.repository.created} == {("section-1",), ("section-2",)}
