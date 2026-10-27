"""Build bounded parent passages from ordered, citeable child chunks."""

from __future__ import annotations

from typing import Any
from uuid import UUID, uuid5


class EvidenceChunkHierarchy:
    """Group adjacent chunks without crossing a known section or page boundary."""

    MAX_PARENT_CHARS = 2400

    def build(self, source_id: UUID, chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
        parents: list[dict[str, Any]] = []
        current: dict[str, Any] | None = None
        current_key: tuple[Any, ...] | None = None
        for chunk in chunks:
            metadata = chunk.get("metadata") or {}
            if metadata.get("chunkType") == "document_profile":
                continue
            key = self._boundary(metadata)
            text = str(chunk["chunk_text"]).strip()
            if not text:
                continue
            if current is None or key != current_key or len(current["parent_text"]) + len(text) + 2 > self.MAX_PARENT_CHARS:
                index = len(parents)
                current = {
                    "id": uuid5(source_id, f"evidence-parent:{index}"),
                    "source_id": source_id,
                    "parent_index": index,
                    "parent_text": text[:self.MAX_PARENT_CHARS],
                    "metadata": {"sectionId": metadata.get("sectionId"),
                                 "headings": metadata.get("headings") or [],
                                 "pageNumbers": metadata.get("pageNumbers") or [],
                                 "slideNumbers": metadata.get("slideNumbers") or [],
                                 "tableNumbers": metadata.get("tableNumbers") or [],
                                 "childCount": 0},
                }
                parents.append(current)
                current_key = key
            else:
                current["parent_text"] += "\n\n" + text
            current["metadata"]["childCount"] += 1
            for field in ("pageNumbers", "slideNumbers", "tableNumbers"):
                current["metadata"][field] = sorted(set(current["metadata"][field]) | set(metadata.get(field) or []))
            chunk["parent_id"] = current["id"]
        return parents

    @staticmethod
    def _boundary(metadata: dict[str, Any]) -> tuple[Any, ...]:
        section = metadata.get("sectionId")
        if section:
            return ("section", section)
        pages = tuple(metadata.get("pageNumbers") or [])
        slides = tuple(metadata.get("slideNumbers") or [])
        headings = tuple(metadata.get("headings") or [])
        return ("location", pages, slides, headings)
