"""Reuse stored originals and a private raw-conversion cache for future refreshes."""

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from uuid import uuid4

from ..conversion.artifacts import ConversionArtifacts
from ..conversion.client import DoclingClient
from ..conversion.local import PythonDoclingConverter
from ..conversion.normalizer import DoclingNormalizer
from ..document_processor import EvidenceDocumentProcessor
from .policy import digest, select_reviewed_chunks


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + "." + uuid4().hex + ".tmp")
    try:
        temporary.write_text(json.dumps(value, default=str), encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


class StoredDocumentPreparation:
    def __init__(self, settings):
        self.settings = settings
        self.processor = EvidenceDocumentProcessor(settings.evidence_chunk_token_target, settings.evidence_chunk_token_overlap)

    def source_path(self, source):
        root = Path(self.settings.evidence_upload_dir).resolve()
        path = Path(source["storage_path"]).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError("Stored document is outside the configured upload directory.")
        checksum = (source.get("metadata") or {}).get("conversionChecksum", source["checksum"])
        if hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
            raise ValueError("Stored original checksum changed; refresh will not substitute another document.")
        return path

    def directory(self, source):
        return Path(self.settings.evidence_upload_dir) / ".rag-refresh" / str(source["id"])

    def prepare(self, source, version):
        path = self.source_path(source)
        filename = source["original_filename"]
        suffix = Path(filename).suffix.lower()
        metadata = source.get("metadata") or {}
        if suffix == ".txt":
            if metadata.get("selectedSectionIds"):
                raise ValueError("Selected plain-text sections need manual review.")
            return [asdict(c) for c in self.processor.process_text(path.read_text(encoding="utf-8", errors="replace"), filename)]
        if self.settings.evidence_conversion_engine != "docling":
            if metadata.get("selectedSectionIds"):
                raise ValueError("Native selected sections need manual review before re-chunking.")
            _, chunks = self.processor.process_document(path, filename)
            return [asdict(c) for c in chunks]
        old_document = ConversionArtifacts().read(source) if metadata.get("selectedSectionIds") else None
        cache_key = digest({"checksum": metadata.get("conversionChecksum", source["checksum"]),
                            "extraction": version["extraction"]})
        # Mixed children share an original upload: convert it once per extraction
        # version, while keeping embedding caches and histories source-specific.
        cache = Path(self.settings.evidence_upload_dir) / ".rag-refresh" / "raw" / (cache_key + ".json")
        if cache.exists():
            raw = json.loads(cache.read_text(encoding="utf-8"))
        else:
            converter = PythonDoclingConverter(self.settings) if self.settings.docling_backend == "python" else DoclingClient(self.settings)
            raw = converter.convert(path, filename)
            atomic_json(cache, raw)
        if old_document is not None:
            self._validate_selection(raw, old_document, metadata["selectedSectionIds"])
        document = DoclingNormalizer(self.processor).normalize(raw, filename)
        if suffix == ".docx":
            profile = self.processor._profile_from_docx(path, filename, document["text"])
            document["chunks"][0] = asdict(self.processor._profile_chunk(filename, profile))
        elif suffix == ".pdf":
            from ..document_processor import PdfReader
            if PdfReader is not None:
                profile = self.processor._profile_from_pdf(filename, PdfReader(path), document["text"])
                document["chunks"][0] = asdict(self.processor._profile_chunk(filename, profile))
        return select_reviewed_chunks(document, source, old_document)

    @staticmethod
    def _validate_selection(raw, old_document, selected_ids):
        """Do not trust element ordinals if a converter now points them at different text."""
        items = {item.get("self_ref"): item for group in ("texts", "tables", "pictures", "groups")
                 for item in raw.get(group, [])}
        for section in old_document["sections"]:
            if section["sectionId"] not in selected_ids:
                continue
            old_text = " ".join(section["text"].split())
            for origin in section["metadata"].get("provenance", []):
                ref = origin.get("elementRef")
                item = items.get(ref)
                if not ref or item is None:
                    raise ValueError("Selected section provenance changed; manual review is required.")
                values = [item["text"]] if item.get("text") else [c.get("text", "") for c in (item.get("data") or {}).get("table_cells", [])]
                if not values or any(" ".join(str(value).split()) not in old_text for value in values):
                    raise ValueError("Selected section content/provenance changed; manual review is required.")

    def backup(self, source, chunks, parents):
        # Private history supports citation/label review; never included in transfers.
        payload = {"source": source, "chunks": chunks, "parents": parents}
        path = self.directory(source) / ("before-" + digest(payload) + ".json")
        if not path.exists():
            atomic_json(path, payload)
        return str(path)
