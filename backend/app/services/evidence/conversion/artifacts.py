"""Source-local, atomic conversion artifacts reused by preview, indexing, and drafts."""

import json
from pathlib import Path
from typing import Any
from uuid import uuid4


class ConversionArtifacts:
    VERSION = 1

    @staticmethod
    def path(source: dict[str, Any]) -> Path:
        return Path(source["storage_path"]).with_suffix(".conversion.json")

    def write(self, source: dict[str, Any], document: dict[str, Any], fingerprint: str) -> None:
        target = self.path(source)
        temporary = target.with_name(f"{target.name}.{uuid4().hex}.tmp")
        payload = {"schemaVersion": self.VERSION, "scopeId": source["scope_id"],
                   "checksum": source["checksum"], "fingerprint": fingerprint, "document": document}
        try:
            temporary.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)

    def read(self, source: dict[str, Any], fingerprint: str | None = None) -> dict[str, Any] | None:
        path = self.path(source)
        if not path.exists():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as error:
            raise ValueError("The saved document conversion cannot be read. Re-upload the source.") from error
        checksum = (source.get("metadata") or {}).get("conversionChecksum", source["checksum"])
        if payload.get("schemaVersion") != self.VERSION or payload.get("scopeId") != source["scope_id"] or payload.get("checksum") != checksum:
            raise ValueError("The saved document conversion does not match this source.")
        if fingerprint is not None and payload.get("fingerprint") != fingerprint:
            return None
        return payload["document"]

    def extract(self, source: dict[str, Any]) -> dict[str, Any]:
        document = self.read(source)
        if document is None:
            raise ValueError("The prepared document is missing. Re-upload the source.")
        selected = set((source.get("metadata") or {}).get("selectedSectionIds") or [])
        if selected:
            sections = [section for section in document["sections"] if section["sectionId"] in selected]
            if {section["sectionId"] for section in sections} != selected:
                raise ValueError("A selected document section was not found in the saved conversion.")
            text = "\n\n".join(section["text"] for section in sections)
            chunks = [chunk for chunk in document["chunks"] if chunk["metadata"].get("sectionId") in selected]
        else:
            text, chunks = document["text"], document["chunks"]
        if not text.strip() or not chunks:
            raise ValueError("The selected document sections contain no usable evidence content.")
        return {"text": text, "chunks": chunks, "rows": [],
                "preview": {"textCharacters": len(text), "chunkCount": len(chunks)}}
