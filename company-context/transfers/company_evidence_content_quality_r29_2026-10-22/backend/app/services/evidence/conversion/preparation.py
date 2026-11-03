"""Prepare reviewable documents without indexing or promoting them."""

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from .artifacts import ConversionArtifacts
from .client import DoclingClient
from .normalizer import DoclingNormalizer
from .local import PythonDoclingConverter


class DocumentPreparationService:
    def __init__(self, service: Any):
        self.service = service
        self.artifacts = ConversionArtifacts()

    def enqueue(self, *, user_id: str, scope_id: str, category_slug: str, filename: str, content_type: str, content: bytes) -> dict[str, Any]:
        service = self.service
        category = service.repository.category(category_slug or "general_document")
        if not category:
            raise ValueError("Document preparation schema is missing. Apply the Docling migration.")
        source_id, job_id = uuid4(), uuid4()
        path = service._store_upload(source_id, Path(filename).suffix.lower(), content)
        source = {
            "id": source_id, "user_id": user_id, "scope_id": scope_id, "category_id": category["id"],
            "title": Path(filename).stem, "original_filename": filename, "content_type": content_type,
            "storage_path": str(path), "checksum": hashlib.sha256(content).hexdigest(),
            "metadata": {"preparationJobId": str(job_id), "requestedCategory": category_slug},
        }
        try:
            service.repository.create_preparation(source, job_id)
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return {"sourceId": str(source_id), "jobId": str(job_id), "status": "preparing"}

    def process(self, job: dict[str, Any], source: dict[str, Any]) -> dict[str, Any]:
        service = self.service
        settings = service.settings
        backend = getattr(settings, "docling_backend", "http")
        version = settings.docling_python_version if backend == "python" else settings.docling_version
        conversion_options = {"backend": backend, "version": version,
            "runtime": getattr(settings, "docling_http_runtime", "docling-serve") if backend == "http" else "python",
            "languages": getattr(settings, "docling_ocr_languages", ["en"]),
            "maxPages": getattr(settings, "docling_max_pages", 200),
            "threads": getattr(settings, "docling_num_threads", 2), "device": "cpu",
            "ocr": True, "tables": True, "remoteServices": False}
        options_hash = hashlib.sha256(json.dumps(conversion_options, sort_keys=True).encode()).hexdigest()[:16]
        fingerprint = f"docling-{options_hash}-normalizer-{DoclingNormalizer.VERSION}-{settings.evidence_chunk_token_target}-{settings.evidence_chunk_token_overlap}"
        document = self.artifacts.read(source, fingerprint)
        if document is None:
            path = Path(source["storage_path"])
            if path.suffix == ".txt":
                text = path.read_text(encoding="utf-8", errors="replace")
                chunks = [asdict(chunk) for chunk in service.document_processor.process_text(text, source["original_filename"])]
                if not text.strip():
                    raise ValueError("The document contains no extractable text.")
                document = {"text": text, "chunks": chunks, "sections": [], "conversion": {"engine": "text"}}
            else:
                converter = PythonDoclingConverter(settings) if backend == "python" else DoclingClient(settings)
                raw = converter.convert(path, source["original_filename"])
                document = DoclingNormalizer(service.document_processor).normalize(raw, source["original_filename"])
                # Retain existing explicit DOCX document-property retrieval without using native text extraction.
                if path.suffix == ".docx":
                    profile = service.document_processor._profile_from_docx(path, source["original_filename"], document["text"])
                    document["chunks"][0] = asdict(service.document_processor._profile_chunk(source["original_filename"], profile))
                elif path.suffix == ".pdf":
                    from ..document_processor import PdfReader
                    if PdfReader is not None:
                        # PDF information fields are explicit evidence; no second text extraction.
                        profile = service.document_processor._profile_from_pdf(source["original_filename"], PdfReader(path), document["text"])
                        document["chunks"][0] = asdict(service.document_processor._profile_chunk(source["original_filename"], profile))
            document["conversion"].update({"version": version, "backend": backend})
            self.artifacts.write(source, document, fingerprint)
        job["stage"] = "normalization"
        service.repository.update_job(job["id"], job["stage"])
        requested = (source.get("metadata") or {}).get("requestedCategory", "")
        sections = service._section_proposals(requested, source["original_filename"], b"", prepared_sections=document["sections"])
        category, classification = service._resolve_category(requested, source["original_filename"], b"", sections, sample_text=document["text"])
        category_row = service.repository.category(category)
        if not category_row:
            raise ValueError("The document category is unavailable. Apply the evidence migrations.")
        section_payload = [{**section, "candidateSystemIds": service._system_candidates(section["text"])} for section in sections]
        metadata = {
            **(source.get("metadata") or {}), "categorySlug": category, "classification": classification,
            "preview": {"textCharacters": len(document["text"]), "chunkCount": len(document["chunks"])},
            "candidateSystemIds": service._system_candidates(document["text"]), "sections": section_payload,
            "isMixedDocument": category == "mixed_document", "conversionReady": True,
            "conversion": document["conversion"],
        }
        service.repository.finish_preparation(source["id"], job["id"], category_row["id"], metadata)
        return {"jobId": str(job["id"]), "status": "completed"}
