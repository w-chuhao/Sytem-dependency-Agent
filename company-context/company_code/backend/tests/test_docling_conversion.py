"""Conversion and lifecycle regressions without a model server or database."""

from types import SimpleNamespace
import json
from uuid import UUID

import httpx
import pytest


def test_preparation_invalidates_cached_chunks_when_normalizer_version_changes(tmp_path, monkeypatch):
    service = build_service(tmp_path)
    calls = []
    monkeypatch.setattr(DoclingClient, "convert", lambda *args: calls.append(True) or document())
    queued = service.preview_upload(user_id="user", scope_id="team", category_slug="", filename="runbook.md", content_type="", content=b"runbook")
    source = service.repository.sources[UUID(queued["sourceId"])]
    job = service.repository.jobs[UUID(queued["jobId"])]
    preparation = DocumentPreparationService(service)
    preparation.process(job, source)
    monkeypatch.setattr(DoclingNormalizer, "VERSION", DoclingNormalizer.VERSION + 1)
    preparation.process(job, source)
    assert len(calls) == 2
    assert source["metadata"]["conversion"]["normalizerVersion"] == DoclingNormalizer.VERSION


def test_company_multi_source_draft_uses_saved_selected_sections(tmp_path):
    from uuid import uuid4
    parent = {"storage_path": str(tmp_path / "not-reopened.docx"), "scope_id": "team-a", "checksum": "parent", "metadata": {}}
    ConversionArtifacts().write(parent, DoclingNormalizer(EvidenceDocumentProcessor()).normalize(document(), "report.docx"), "v1")
    sources = []
    for index, category in enumerate(["system_profile", "incident_report"], start=1):
        sources.append({**parent, "id": uuid4(), "original_filename": "report.docx", "status": "active", "checksum": f"child-{index}",
            "metadata": {"categorySlug": category, "conversionReady": True, "conversionChecksum": "parent", "selectedSectionIds": [f"section-{index}"]}})

    class Repository:
        def source(self, source_id, scope):
            assert scope == "team-a"
            return next(item for item in sources if item["id"] == source_id)
        def source_systems(self, source_id):
            return [{"systemId": "payment-api"}]

    class TextClient:
        def __init__(self): self.notes = []; self.synthesis = ""
        def generate_text(self, prompt, purpose):
            if purpose == "evidence memory draft notes":
                self.notes.append(prompt)
                return json.dumps({"notes": ["Payment API accepts transactions.", "The API has an owner.", "The owner is the platform team.", "The report records timeouts.", "The timeouts followed deployment."]})
            self.synthesis = prompt
            return json.dumps({"memoryType": "investigation_summary", "title": "Payment", "summary": "Payment API timed out.", "confidence": 0.9})

    service = EvidenceService.__new__(EvidenceService)
    service.repository = Repository()
    service.text_client = TextClient()
    service.settings = SimpleNamespace(memory_pipeline_max_source_chars=12000)
    service.document_processor = EvidenceDocumentProcessor()
    result = service.draft_memory([str(item["id"]) for item in sources], scope_id="team-a")
    assert result["title"] == "Payment"
    assert len(service.text_client.notes) == 2
    assert "authorizes" in service.text_client.notes[0]
    assert "timed out" not in service.text_client.notes[0]
    assert "timed out" in service.text_client.notes[1]
    assert "authorizes" not in service.text_client.notes[1]
    assert all(str(item["id"]) in service.text_client.synthesis for item in sources)
    assert 'Confirmed related system IDs: ["payment-api"]' in service.text_client.synthesis


def test_company_docling_client_honors_company_ca(tmp_path, monkeypatch):
    from backend.app.services.evidence.conversion import client as module
    path = tmp_path / "report.pdf"
    path.write_bytes(b"file")
    calls = {}
    context = object()
    def ssl_context(*, cafile):
        calls["cafile"] = cafile
        return context
    class Client:
        def __init__(self, **kwargs): calls.update(kwargs)
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def post(self, *args, **kwargs):
            return httpx.Response(200, request=httpx.Request("POST", "https://internal.test/v1/convert/file"), json={"status": "success", "document": {"json_content": document()}})
    monkeypatch.setenv("SSL_CERT_FILE", "/company/root-ca.crt")
    monkeypatch.setattr(module.ssl, "create_default_context", ssl_context)
    monkeypatch.setattr(module.httpx, "Client", Client)
    DoclingClient(settings(tmp_path)).convert(path, "report.pdf")
    assert calls["cafile"] == "/company/root-ca.crt"
    assert calls["verify"] is context
    assert calls["trust_env"] is False

from backend.app.services.evidence.conversion.artifacts import ConversionArtifacts
from backend.app.services.evidence.conversion.client import DoclingClient
from backend.app.services.evidence.conversion.formats import supported_extensions
from backend.app.services.evidence.conversion.normalizer import DoclingNormalizer
from backend.app.services.evidence.conversion.preparation import DocumentPreparationService
from backend.app.services.evidence.document_processor import EvidenceDocumentProcessor
from backend.app.services.evidence.service import EvidenceService
from backend.app.repositories.evidence_repository import EvidenceRepository


def document():
    return {
        "version": "1.8.0",
        "body": {"children": [{"$ref": "#/texts/0"}, {"$ref": "#/texts/1"}, {"$ref": "#/tables/0"}, {"$ref": "#/texts/2"}, {"$ref": "#/texts/3"}]},
        "texts": [
            {"self_ref": "#/texts/0", "label": "section_header", "text": "Payment profile", "level": 1},
            {"self_ref": "#/texts/1", "label": "text", "text": "Payment API authorizes card transactions.", "prov": [{"page_no": 2}]},
            {"self_ref": "#/texts/2", "label": "section_header", "text": "Payment incident", "level": 1},
            {"self_ref": "#/texts/3", "label": "text", "text": "Payment API timed out after deployment.", "prov": [{"page_no": 3}]},
        ],
        "tables": [{"self_ref": "#/tables/0", "label": "table", "prov": [{"page_no": 2}], "data": {"table_cells": [
            {"text": "Service", "column_header": True, "start_row_offset_idx": 0, "end_row_offset_idx": 1, "start_col_offset_idx": 0, "end_col_offset_idx": 1},
            {"text": "Owner", "column_header": True, "start_row_offset_idx": 0, "end_row_offset_idx": 1, "start_col_offset_idx": 1, "end_col_offset_idx": 2},
            {"text": "Payment", "start_row_offset_idx": 1, "end_row_offset_idx": 2, "start_col_offset_idx": 0, "end_col_offset_idx": 1},
            {"text": "Platform team", "start_row_offset_idx": 1, "end_row_offset_idx": 2, "start_col_offset_idx": 1, "end_col_offset_idx": 2},
        ]}}],
    }


def settings(tmp_path):
    return SimpleNamespace(evidence_conversion_engine="docling", evidence_upload_dir=str(tmp_path),
        evidence_max_upload_bytes=100000, evidence_chunk_token_target=150, evidence_chunk_token_overlap=20,
        docling_url="http://docling.test", docling_api_key="", docling_version="1.36.0", docling_timeout_seconds=60,
        ai_embedding_model="test", ai_embedding_dimensions=2)


@pytest.mark.parametrize("filename", ["report.pdf", "deck.pptx", "runbook.md", "page.html", "scan.png", "scan.jpeg"])
def test_supported_documents_use_docling_and_preserve_locations(tmp_path, filename):
    path = tmp_path / filename
    path.write_bytes(b"document")

    def handle(request):
        assert request.url.path == "/v1/convert/file"
        assert b'name="to_formats"' in request.content
        assert b"json" in request.content
        return httpx.Response(200, json={"status": "success", "document": {"json_content": document()}})

    with httpx.Client(base_url="http://docling.test", transport=httpx.MockTransport(handle)) as client:
        raw = DoclingClient(settings(tmp_path), client).convert(path, filename)
    result = DoclingNormalizer(EvidenceDocumentProcessor()).normalize(raw, filename)
    chunks = [chunk for chunk in result["chunks"] if chunk["metadata"].get("chunkType") != "document_profile"]
    assert [section["sectionId"] for section in result["sections"]] == ["section-1", "section-2"]
    assert "Service: Payment; Owner: Platform team" in chunks[1]["text"]
    assert chunks[1]["metadata"]["tableNumbers"] == [1]
    assert chunks[0]["metadata"]["pageNumbers"] == ([2] if filename.endswith(".pdf") else [])
    assert chunks[0]["metadata"]["slideNumbers"] == ([2] if filename.endswith(".pptx") else [])


@pytest.mark.parametrize("status", ["partial_success", "failure", "skipped"])
def test_incomplete_conversion_is_not_silently_accepted(tmp_path, status):
    path = tmp_path / "scan.pdf"
    path.write_bytes(b"scan")
    with httpx.Client(base_url="http://docling.test", transport=httpx.MockTransport(
        lambda request: httpx.Response(200, json={"status": status, "document": {"json_content": document()}})
    )) as client:
        with pytest.raises(ValueError, match="did not complete"):
            DoclingClient(settings(tmp_path), client).convert(path, "scan.pdf")


def test_conversion_timeout_is_actionable(tmp_path):
    path = tmp_path / "scan.pdf"
    path.write_bytes(b"scan")
    def timeout(request):
        raise httpx.ReadTimeout("timeout", request=request)
    with httpx.Client(base_url="http://docling.test", transport=httpx.MockTransport(timeout)) as client:
        with pytest.raises(ValueError, match="timed out"):
            DoclingClient(settings(tmp_path), client).convert(path, "scan.pdf")


def test_saved_conversion_enforces_scope_and_selected_sections(tmp_path):
    source = {"storage_path": str(tmp_path / "upload.docx"), "scope_id": "team-a", "checksum": "original", "metadata": {}}
    store = ConversionArtifacts()
    store.write(source, DoclingNormalizer(EvidenceDocumentProcessor()).normalize(document(), "upload.docx"), "v1")
    assert store.read(source, "v2") is None
    with pytest.raises(ValueError, match="does not match"):
        store.read({**source, "scope_id": "team-b"})
    child = {**source, "checksum": "child", "metadata": {"conversionChecksum": "original", "selectedSectionIds": ["section-2"]}}
    extracted = store.extract(child)
    assert "timed out" in extracted["text"]
    assert "authorizes" not in extracted["text"]
    assert all(chunk["metadata"]["sectionId"] == "section-2" for chunk in extracted["chunks"])


class Repository:
    def __init__(self):
        self.sources, self.jobs, self.chunks, self.parents, self.systems = {}, {}, [], [], {}
    def category(self, slug): return {"id": slug}
    def reusable_source(self, scope, checksum): return None
    def create_preparation(self, source, job_id):
        self.sources[source["id"]] = {**source, "status": "preparing"}
        self.jobs[job_id] = {"id": job_id, "source_id": source["id"], "purpose": "preparation", "attempts": 1, "max_attempts": 3}
    def source(self, source_id, scope):
        source = self.sources.get(source_id)
        return source if source and source["scope_id"] == scope else None
    def source_any(self, source_id): return self.sources[source_id]
    def create_source(self, source):
        self.sources[source["id"]] = {**source, "status": "draft"}
        return self.sources[source["id"]]
    def update_job(self, job_id, stage, **values): self.jobs[job_id].update(stage=stage, **values)
    def finish_preparation(self, source_id, job_id, category_id, metadata):
        self.sources[source_id].update(status="draft", category_id=category_id, metadata=metadata)
        self.jobs[job_id]["status"] = "completed"
    def set_source_status(self, source_id, status): self.sources[source_id]["status"] = status
    def finish_indexing(self, source_id, job_id, record_count, chunk_count):
        self.sources[source_id]["status"] = "active"
        self.jobs[job_id].update(status="completed", record_count=record_count, chunk_count=chunk_count)
    def replace_systems(self, source_id, systems): self.systems[source_id] = systems
    def source_systems(self, source_id): return self.systems.get(source_id, [])
    def create_job(self, job_id, source_id):
        job = {"id": job_id, "source_id": source_id, "purpose": "indexing"}
        self.jobs[job_id] = job
        return job
    def insert_chunks(self, chunks): self.chunks.extend(chunks)
    def insert_chunk_parents(self, parents): self.parents.extend(parents)
    fail_job = EvidenceRepository.fail_job


def build_service(tmp_path):
    service = EvidenceService.__new__(EvidenceService)
    service.settings = settings(tmp_path)
    service.settings.memory_pipeline_max_source_chars = 100000
    service.repository = Repository()
    service.document_processor = EvidenceDocumentProcessor()
    service.text_client = SimpleNamespace(generate_text=lambda *args, **kwargs: '{"category":"general_document","confidence":0.95}')
    service.graph_repository = SimpleNamespace(list_system_records=lambda: [])
    service.embedding_client = SimpleNamespace(embed_text=lambda *args: [0.1, 0.2])
    return service


def test_preparation_is_reused_for_indexing_and_does_not_index_before_confirmation(tmp_path, monkeypatch):
    service = build_service(tmp_path)
    calls = []
    monkeypatch.setattr(DoclingClient, "convert", lambda *args: calls.append(True) or document())
    queued = service.preview_upload(user_id="user", scope_id="team", category_slug="", filename="runbook.md", content_type="text/markdown", content=b"runbook")
    assert queued["status"] == "preparing"
    source = next(iter(service.repository.sources.values()))
    with pytest.raises(ValueError, match="Only draft"):
        service.confirm(str(source["id"]), scope_id="team", system_ids=[])
    preparation = next(iter(service.repository.jobs.values()))
    DocumentPreparationService(service).process(preparation, source)
    # A retry after conversion/classification reuses the artifact.
    DocumentPreparationService(service).process(preparation, source)
    assert len(calls) == 1
    assert source["status"] == "draft"
    assert service.repository.chunks == []
    confirmed = service.confirm(str(source["id"]), scope_id="team", system_ids=[])
    job = next(job for job in service.repository.jobs.values() if str(job["id"]) == confirmed["jobId"])
    result = service._process_job(job)
    assert result["status"] == "completed"
    assert source["status"] == "active"
    assert service.repository.chunks
    assert len(calls) == 1
    # Draft generation must use the same saved content, even if the converter is offline.
    service._generate_draft_stage = lambda *args: {"summary": "Saved evidence"}
    assert service.draft_memory(str(source["id"]), scope_id="team")["summary"] == "Saved evidence"
    assert len(calls) == 1


def test_docx_section_confirmation_preserves_selected_content_and_properties(tmp_path, monkeypatch):
    from docx import Document
    path = tmp_path / "mixed.docx"
    office_document = Document()
    office_document.core_properties.author = "Operations team"
    office_document.add_paragraph("Mixed document")
    office_document.save(path)
    service = build_service(tmp_path)
    service.text_client = SimpleNamespace(generate_text=lambda *args, **kwargs: json.dumps({"sections": [
        {"sectionId": "section-1", "category": "system_profile", "confidence": 0.95, "reason": "Purpose"},
        {"sectionId": "section-2", "category": "incident_report", "confidence": 0.95, "reason": "Incident"},
    ]}))
    monkeypatch.setattr(DoclingClient, "convert", lambda *args: document())
    result = service.preview_upload(user_id="u", scope_id="team", category_slug="", filename="mixed.docx", content_type="", content=path.read_bytes())
    job = service.repository.jobs[UUID(result["jobId"])]
    assert service._process_job(job)["status"] == "completed"
    source = service.repository.sources[UUID(result["sourceId"])]
    assert source["metadata"]["isMixedDocument"]
    artifact = ConversionArtifacts().read(source)
    assert artifact["chunks"][0]["metadata"]["documentProfile"]["author"] == "Operations team"
    confirmed = service.confirm(result["sourceId"], scope_id="team", system_ids=[], section_selections=[
        {"sectionId": "section-2", "category": "incident_report", "systemIds": ["payment"], "included": True}
    ])
    child_job = service.repository.jobs[UUID(confirmed["children"][0]["jobId"])]
    assert service._process_job(child_job)["status"] == "completed"
    assert all("authorizes" not in chunk["chunk_text"] for chunk in service.repository.chunks)
    assert all(chunk["metadata"]["sectionId"] == "section-2" for chunk in service.repository.chunks)


def test_preparation_failure_retries_before_becoming_terminal(tmp_path, monkeypatch):
    service = build_service(tmp_path)
    def unavailable(*args):
        raise ValueError("Conversion unavailable")
    monkeypatch.setattr(DoclingClient, "convert", unavailable)
    queued = service.preview_upload(user_id="u", scope_id="team", category_slug="", filename="file.md", content_type="", content=b"content")
    job = service.repository.jobs[UUID(queued["jobId"])]
    assert service._process_job(job)["status"] == "queued"
    assert service.repository.sources[job["source_id"]]["status"] == "preparing"
    job["attempts"] = 3
    assert service._process_job(job)["status"] == "failed"
    assert service.repository.sources[job["source_id"]]["status"] == "failed"
    assert not service.repository.chunks


def test_worker_claims_only_one_evidence_job_and_does_not_run_memory(tmp_path):
    from backend.app.evidence_worker import process_once
    calls = []
    repository = SimpleNamespace(recover_stalled_jobs=lambda: calls.append("recover"),
        claim_jobs=lambda limit: calls.append(limit) or [{"id": "one"}])
    service = SimpleNamespace(repository=repository, _process_job=lambda job: {"jobId": job["id"], "status": "completed"})
    assert process_once(service) == [{"jobId": "one", "status": "completed"}]
    assert calls == ["recover", 1]


def test_native_mode_advertises_only_native_formats():
    assert ".pptx" in supported_extensions("docling")
    assert ".pptx" not in supported_extensions("native")
    assert ".csv" in supported_extensions("docling")


def test_preparation_api_preserves_scope_and_exposes_formats(tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from backend.app.api.evidence_routes import get_evidence_service, router
    service = build_service(tmp_path)
    application = FastAPI()
    application.include_router(router)
    application.dependency_overrides[get_evidence_service] = lambda: service
    with TestClient(application) as client:
        formats = client.get("/api/evidence/formats").json()["extensions"]
        assert ".pptx" in formats and ".xlsx" not in formats
        upload = client.post("/api/evidence/uploads/preview", data={"userId": "user", "scopeId": "team-a"},
            files={"file": ("runbook.md", b"Runbook content", "text/markdown")})
        assert upload.status_code == 200
        payload = upload.json()
        assert payload["status"] == "preparing" and payload["jobId"]
        source_id = payload["sourceId"]
        assert client.get(f"/api/evidence/sources/{source_id}/preview", params={"scopeId": "team-a"}).json()["status"] == "preparing"
        assert client.get(f"/api/evidence/sources/{source_id}/preview", params={"scopeId": "team-b"}).status_code == 400
        assert client.post(f"/api/evidence/sources/{source_id}/confirm", json={"scopeId": "team-a", "systemIds": []}).status_code == 400
        unsupported = client.post("/api/evidence/uploads/preview", data={"userId": "user"},
            files={"file": ("book.xlsx", b"workbook", "application/octet-stream")})
        assert unsupported.status_code == 400
