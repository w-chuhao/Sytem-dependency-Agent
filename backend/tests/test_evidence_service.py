import json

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


def test_preview_reuses_mixed_source_with_promotion_ready_children():
    parent_id = uuid4()
    child_id = uuid4()

    class Repository:
        def reusable_source(self, _scope_id, _checksum):
            return {
                "id": parent_id,
                "status": "active",
                "metadata": {
                    "categorySlug": "mixed_document",
                    "classification": {"method": "ai_sectioned", "confidence": 0},
                    "sections": [{
                        "sectionId": "section-1",
                        "title": "Payment incident",
                        "text": "Payment Gateway timed out.",
                        "category": "",
                        "confidence": 0,
                    }],
                    "isMixedDocument": True,
                },
            }

        def child_sources(self, requested_parent_id, scope_id):
            assert requested_parent_id == parent_id
            assert scope_id == "default-team"
            return [{
                "id": child_id,
                "status": "active",
                "metadata": {"categorySlug": "incident_report"},
            }]

        def source_systems(self, requested_source_id):
            assert requested_source_id == child_id
            return [{"systemId": "payment-gateway"}]

    service = EvidenceService.__new__(EvidenceService)
    service.repository = Repository()
    service.settings = SimpleNamespace(evidence_max_upload_bytes=10_000_000)

    result = service.preview_upload(
        user_id="user-a",
        scope_id="default-team",
        category_slug="",
        filename="mixed.docx",
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        content=b"same file",
    )

    assert result["mixed"] is True
    assert "text" not in result["sections"][0]
    assert result["sections"][0]["classificationStatus"] == "unavailable"
    assert result["childSources"] == [{
        "sourceId": str(child_id),
        "category": "incident_report",
        "systemIds": ["payment-gateway"],
        "status": "active",
    }]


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


def test_promotion_uses_explicit_subject_system_ids_when_source_has_none():
    source_id = uuid4()
    captured = {}

    class Repository:
        def source(self, requested_source_id, scope_id):
            assert requested_source_id == source_id
            assert scope_id == "default-team"
            return {"id": source_id}

        def source_systems(self, requested_source_id):
            assert requested_source_id == source_id
            return []

        def create_promotion(self, promotion):
            return promotion

    class MemoryPipeline:
        def enqueue_proposal(self, user_id, proposal, scope_id):
            captured["user_id"] = user_id
            captured["proposal"] = proposal
            captured["scope_id"] = scope_id
            return {"jobId": str(uuid4())}

    service = EvidenceService.__new__(EvidenceService)
    service.repository = Repository()
    service.memory_pipeline = MemoryPipeline()

    result = service.promote(
        str(source_id),
        user_id="local-user",
        scope_id="default-team",
        memory_type="investigation_summary",
        title="Gateway timeout",
        summary="The gateway timed out.",
        confidence=0.9,
        system_ids=["payment-gateway", "payment-gateway"],
        selected_references=[{"type": "evidence_source", "sourceId": str(source_id)}],
    )

    assert result["status"] == "queued"
    assert captured["proposal"]["systemIds"] == ["payment-gateway"]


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
                return '{"notes":["A bounded batch fact.","The batch is processed independently.","The batch contains source content.","The batch is within the configured limit.","The source remains available for synthesis."]}'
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
                "evidence memory draft notes": ["not-json", '{"notes":["Gateway timed out.","The incident concerns the gateway.","The source describes a timeout.","No additional root cause is stated.","The notes are factual."]}'],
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

    with pytest.raises(ValueError, match="AI memory batch notes service was unavailable"):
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


def test_unreadable_section_classification_stays_reviewable_with_a_short_preview():
    class TextClient:
        def generate_text(self, *_args, **_kwargs):
            return "This is not JSON"

    class Processor:
        def process_document_sections(self, *_args):
            return [SimpleNamespace(
                section_id="section-1",
                title="Payment incident",
                text="Payment Gateway timed out. " * 40,
                metadata={"provenance": [{"heading": "Payment incident"}]},
            )]

    service = EvidenceService.__new__(EvidenceService)
    service.text_client = TextClient()
    service.document_processor = Processor()

    sections = service._section_proposals("", "report.docx", b"document")

    assert sections[0]["category"] == ""
    assert sections[0]["confidence"] is None
    assert sections[0]["classificationStatus"] == "unavailable"
    assert sections[0]["preview"].endswith("…")
    assert len(sections[0]["preview"]) == 360


def test_section_classification_model_failure_stays_reviewable():
    class TextClient:
        def generate_text(self, *_args, **_kwargs):
            raise RuntimeError("model unavailable")

    class Processor:
        def process_document_sections(self, *_args):
            return [SimpleNamespace(
                section_id="section-1",
                title="Payment profile",
                text="The Payment API authorizes payment requests.",
                metadata={"provenance": []},
            )]

    service = EvidenceService.__new__(EvidenceService)
    service.text_client = TextClient()
    service.document_processor = Processor()

    sections = service._section_proposals("", "report.docx", b"document")

    assert sections[0]["classificationStatus"] == "unavailable"
    assert sections[0]["category"] == ""


def test_section_classification_repairs_malformed_json_once_with_a_bounded_output():
    class TextClient:
        def __init__(self):
            self.calls = []

        def generate_text(self, prompt, purpose, **kwargs):
            self.calls.append((prompt, purpose, kwargs))
            if len(self.calls) == 1:
                return "not JSON"
            return '{"sections":[{"sectionId":"section-1","category":"incident_report","confidence":0.91,"reason":"The section describes an outage."}]}'

    class Processor:
        def process_document_sections(self, *_args):
            return [SimpleNamespace(
                section_id="section-1",
                title="Payment incident",
                text="Payment Gateway timed out.",
                metadata={"provenance": []},
            )]

    text_client = TextClient()
    service = EvidenceService.__new__(EvidenceService)
    service.text_client = text_client
    service.document_processor = Processor()

    sections = service._section_proposals("", "report.docx", b"document")

    assert sections[0]["classificationStatus"] == "suggested"
    assert sections[0]["category"] == "incident_report"
    assert len(text_client.calls) == 2
    assert text_client.calls[0][1] == "evidence document section classification"
    assert text_client.calls[0][2] == {"max_output_tokens": 4096}
    assert "previous response did not match" in text_client.calls[1][0]


def test_section_classification_batches_long_documents_and_keeps_valid_batches():
    class TextClient:
        def __init__(self):
            self.calls = []

        def generate_text(self, prompt, _purpose, **_kwargs):
            self.calls.append(prompt)
            start = prompt.index("Sections:\\n---\\n") + len("Sections:\\n---\\n")
            payload = json.loads(prompt[start:].rsplit("\\n---", 1)[0])
            proposals = [
                {"sectionId": item["sectionId"], "category": "system_profile", "confidence": 0.8, "reason": "System documentation."}
                for item in payload
            ]
            return json.dumps({"sections": proposals})

    class Processor:
        def process_document_sections(self, *_args):
            return [SimpleNamespace(
                section_id=f"section-{index}",
                title=f"Section {index}",
                text="System details.",
                metadata={"provenance": []},
            ) for index in range(9)]

    text_client = TextClient()
    service = EvidenceService.__new__(EvidenceService)
    service.text_client = text_client
    service.document_processor = Processor()

    sections = service._section_proposals("", "report.docx", b"document")

    assert len(sections) == 9
    assert all(section["classificationStatus"] == "suggested" for section in sections)
    assert len(text_client.calls) == 2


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
