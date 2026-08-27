from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.app.services.ai_agent.tool_execution_guard import ToolExecutionGuard
from backend.app.services.evidence import document_processor
from backend.app.services.evidence.document_processor import EvidenceChunk
from backend.app.services.evidence.document_processor import EvidenceDocumentProcessor
from backend.app.services.evidence.retrieval import EvidenceRetrievalService
from backend.app.repositories.evidence_repository import EvidenceRepository
from backend.app.services.evidence.service import EvidenceService


class FakeProcessor:
    def process_text(self, text, filename):
        return [EvidenceChunk(text=text, token_count=8, metadata={"filename": filename, "pageNumbers": [], "headings": ["Text"], "provenance": []})]

    def process_document(self, path, filename):
        suffix = path.suffix.lower()
        if path.read_bytes() == b"broken":
            raise ValueError("invalid document")
        return (
            "# Incident\n\nPayment API returned E-123.",
            [EvidenceChunk("Incident\nPayment API returned E-123.", 9, {"filename": filename, "pageNumbers": [2], "headings": ["Incident"], "provenance": [{"page": 2}]})],
        )


def evidence_service(processor):
    service = EvidenceService.__new__(EvidenceService)
    service.document_processor = processor
    return service


@pytest.mark.parametrize("suffix", [".pdf", ".docx"])
def test_document_metadata_flows_to_incident_chunks(suffix):
    result = evidence_service(FakeProcessor())._extract("incident_report", suffix, b"valid", f"report{suffix}")

    assert result["preview"]["chunkCount"] == 1
    assert result["chunks"][0]["metadata"]["pageNumbers"] == [2]
    assert result["chunks"][0]["metadata"]["headings"] == ["Incident"]


def test_text_upload_uses_configured_processor_and_preserves_metadata():
    result = evidence_service(FakeProcessor())._extract("incident_report", ".txt", b"Payment API incident", "report.txt")

    assert result["chunks"][0]["text"] == "Payment API incident"
    assert result["chunks"][0]["metadata"]["filename"] == "report.txt"


def test_system_profile_uses_the_same_cited_document_chunk_path():
    result = evidence_service(FakeProcessor())._extract("system_profile", ".txt", b"Payment API authorizes payments.", "payment-api.txt")

    assert result["preview"]["chunkCount"] == 1
    assert result["chunks"][0]["metadata"]["filename"] == "payment-api.txt"


def test_blank_upload_category_is_classified_by_gemini_for_system_profiles():
    class TextClient:
        def generate_text(self, *_args):
            return '{"category": "system_profile", "confidence": 0.93}'

    service = EvidenceService.__new__(EvidenceService)
    service.text_client = TextClient()

    category, classification = service._resolve_category("", "payment-api.txt", b"The Payment API authorizes payment requests.")

    assert category == "system_profile"
    assert classification == {"method": "gemini", "confidence": 0.93}


def test_low_confidence_upload_classification_is_rejected():
    class TextClient:
        def generate_text(self, *_args):
            return '{"category": "incident_report", "confidence": 0.50}'

    service = EvidenceService.__new__(EvidenceService)
    service.text_client = TextClient()

    with pytest.raises(ValueError, match="enough confidence"):
        service._resolve_category("", "report.txt", b"ambiguous document")


def test_text_chunking_without_a_local_tokenizer_uses_conservative_default_guard():
    chunks = EvidenceDocumentProcessor(150, 20).process_text(" ".join(["payment"] * 500), "report.txt")

    assert len(chunks) > 1
    assert all(chunk.metadata["tokenCountApproximate"] is True for chunk in chunks)
    assert all(chunk.token_count <= 150 for chunk in chunks)


def test_docx_extraction_preserves_headings_and_table_cells(tmp_path):
    Document = pytest.importorskip("docx").Document
    path = tmp_path / "incident.docx"
    document = Document()
    document.add_heading("Payment incident", level=1)
    document.add_paragraph("Gateway requests timed out.")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "System"
    table.cell(0, 1).text = "Status"
    table.cell(1, 0).text = "Payment API"
    table.cell(1, 1).text = "Timed out"
    document.save(path)

    text, chunks = EvidenceDocumentProcessor().process_document(path, "incident.docx")

    assert "Payment incident" in text
    assert "Payment API | Timed out" in text
    assert any(chunk.metadata["headings"] == ["Payment incident"] for chunk in chunks)
    assert any(chunk.metadata.get("tableNumbers") == [1] for chunk in chunks)


def test_docx_table_keeps_the_heading_that_precedes_it_in_document_order(tmp_path):
    Document = pytest.importorskip("docx").Document
    path = tmp_path / "maintenance.docx"
    document = Document()
    document.add_heading("Mitigation actions", level=1)
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Action"
    table.cell(0, 1).text = "Owner"
    table.cell(1, 0).text = "Increase retry timeout"
    table.cell(1, 1).text = "Operations"
    document.add_heading("Appendix", level=1)
    document.add_paragraph("System X is mentioned here.")
    document.save(path)

    _text, chunks = EvidenceDocumentProcessor().process_document(path, "maintenance.docx")

    mitigation_chunks = [chunk for chunk in chunks if "Increase retry timeout" in chunk.text]
    assert mitigation_chunks
    assert mitigation_chunks[0].metadata["headings"] == ["Mitigation actions"]
    assert mitigation_chunks[0].metadata["tableNumbers"] == [1]


def test_docx_sections_keep_heading_boundaries_and_selected_provenance(tmp_path):
    Document = pytest.importorskip("docx").Document
    path = tmp_path / "mixed.docx"
    document = Document()
    document.add_heading("Order Application profile", level=1)
    document.add_paragraph("Order Application owns checkout orchestration.")
    document.add_heading("Payment incident", level=1)
    document.add_paragraph("Payment Gateway timed out at 09:15 UTC.")
    document.save(path)

    processor = EvidenceDocumentProcessor()
    sections = processor.process_document_sections(path, "mixed.docx")
    text, chunks = processor.process_selected_sections(path, "mixed.docx", ["section-2"])

    assert [section.title for section in sections] == ["Order Application profile", "Payment incident"]
    assert "Payment Gateway timed out" in text
    assert "checkout orchestration" not in text
    assert all(chunk.metadata["sectionId"] == "section-2" for chunk in chunks)


def test_pdf_extraction_preserves_page_numbers_without_docling(tmp_path, monkeypatch):
    class Page:
        def __init__(self, text):
            self.text = text

        def extract_text(self):
            return self.text

    class Reader:
        pages = [Page("First page"), Page("Second page")]

    path = tmp_path / "incident.pdf"
    path.write_bytes(b"not-read-by-fake")
    monkeypatch.setattr(document_processor, "PdfReader", lambda _path: Reader())

    text, chunks = EvidenceDocumentProcessor().process_document(path, "incident.pdf")

    assert text == "First page\n\nSecond page"
    assert [chunk.metadata["pageNumbers"] for chunk in chunks] == [[1], [2]]


def test_document_processing_fails_without_legacy_parser_fallback():
    with pytest.raises(ValueError, match="invalid document"):
        evidence_service(FakeProcessor())._extract("incident_report", ".pdf", b"broken", "broken.pdf")


def test_evidence_job_rejects_wrong_dimension_embeddings(tmp_path):
    source_id = uuid4()
    document = tmp_path / "incident.txt"
    document.write_text("Payment API incident", encoding="utf-8")

    class Repository:
        def source_any(self, _source_id):
            return {"id": source_id, "storage_path": str(document), "original_filename": "incident.txt", "metadata": {"categorySlug": "incident_report"}}
        def set_source_status(self, *_args): pass
        def update_job(self, *_args, **_kwargs): pass
        def insert_chunks(self, _chunks): raise AssertionError("invalid vector must not be stored")

    class Embeddings:
        def embed_text(self, *_args): return [0.0] * 1024

    service = evidence_service(FakeProcessor())
    service.repository = Repository()
    service.embedding_client = Embeddings()
    service.settings = SimpleNamespace(ai_embedding_model="gemini-embedding-2", ai_embedding_dimensions=768)
    result = service._process_job({"id": uuid4(), "source_id": source_id})

    assert result["status"] == "failed"
    assert "768" in result["error"]


def test_hybrid_retrieval_merges_scores_and_passes_scoped_filters():
    class Repository:
        def search_hybrid_chunks(self, **kwargs):
            self.kwargs = kwargs
            return [
                {"id": "semantic", "source_id": "source", "chunk_text": "semantic paraphrase", "citation_label": "report.pdf · p. 1", "metadata": {"filename": "report.pdf", "pageNumbers": [1], "headings": ["Summary"]}, "semantic_score": 0.9, "lexical_score": 0},
                {"id": "lexical", "source_id": "source", "chunk_text": "E-123 exact error", "citation_label": "report.pdf · p. 2", "metadata": {"filename": "report.pdf", "pageNumbers": [2], "headings": ["Errors"]}, "semantic_score": 0.3, "lexical_score": 0.8},
            ]

    class Embeddings:
        def embed_text(self, *_args): return [0.0] * 768

    repository = Repository()
    results = EvidenceRetrievalService(repository, Embeddings(), embedding_dimensions=768).search(query="E-123", scope_id="team-a", system_ids=["payment-api"], source_id=None, limit=2)

    assert repository.kwargs["scope_id"] == "team-a"
    assert repository.kwargs["system_ids"] == ["payment-api"]
    assert {item["chunkId"] for item in results} == {"semantic", "lexical"}
    assert all(item["hybridScore"] > 0 for item in results)


def test_hybrid_retrieval_returns_table_and_system_context():
    class Repository:
        def search_hybrid_chunks(self, **_kwargs):
            return [{
                "id": "table-row", "source_id": "source", "chunk_text": "Mitigation: increase retry timeout",
                "citation_label": "maintenance.docx · Mitigation actions", "metadata": {
                    "filename": "maintenance.docx", "headings": ["Mitigation actions"], "tableNumbers": [2],
                }, "system_ids": ["payment-api"], "semantic_score": 0.9, "lexical_score": 0.8,
            }]

    class Embeddings:
        def embed_text(self, *_args): return [0.0] * 768

    result = EvidenceRetrievalService(Repository(), Embeddings(), embedding_dimensions=768).search(
        query="mitigation actions", scope_id="team-a", limit=1,
    )[0]

    assert result["tableNumbers"] == [2]
    assert result["systemIds"] == ["payment-api"]


def test_evidence_agent_tool_is_registered_as_read_only():
    decision = ToolExecutionGuard().metadata_by_tool["searchUploadedEvidence"]
    assert decision.mode == "read_only"
    assert decision.domain == "evidence"


def test_operational_data_read_uses_fixed_scope_bound_template():
    class Repository(EvidenceRepository):
        def __init__(self):
            self.sql = ""
            self.params = {}

        def _rows(self, sql, params):
            self.sql = sql
            self.params = params
            return [{"title": "Maintenance plan", "status": "active"}]

    repository = Repository()
    rows = repository.read_operational_data(
        dataset="evidence_sources",
        scope_id="team-a",
        filters=[{"field": "systemId", "value": "payment-api"}],
        limit=500,
    )

    assert rows == [{"title": "Maintenance plan", "status": "active"}]
    assert "source.scope_id = %(scope_id)s" in repository.sql
    assert repository.params["scope_id"] == "team-a"
    assert repository.params["system_id"] == "payment-api"
    assert repository.params["limit"] == 100


def test_operational_data_read_rejects_filters_outside_dataset_allowlist():
    repository = EvidenceRepository()

    try:
        repository.read_operational_data(
            dataset="metrics",
            scope_id="team-a",
            filters=[{"field": "status", "value": "active"}],
            limit=10,
        )
    except ValueError as error:
        assert "Unsupported filters for metrics" in str(error)
    else:
        raise AssertionError("Expected unsupported reporting filter to be rejected.")
