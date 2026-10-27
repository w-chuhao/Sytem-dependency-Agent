"""Expand retrieved passages without re-running search or constructing model clients."""

from uuid import UUID

from ...repositories.evidence_repository import EvidenceRepository


class EvidenceContextService:
    def __init__(self, repository=None):
        self.repository = repository or EvidenceRepository()

    def get_context(self, *, chunk_id: str, scope_id: str, window: int = 1) -> dict:
        if not scope_id.strip() or not 0 <= window <= 2:
            raise ValueError("A team scope and window between 0 and 2 are required.")
        rows = self.repository.passage_context(UUID(chunk_id), scope_id, window)
        results = [{
            "chunkId": str(row["id"]), "sourceId": str(row["source_id"]),
            "chunkIndex": row["chunk_index"], "text": row["chunk_text"],
            "textTruncated": bool(row.get("text_truncated")),
            "citation": row["citation_label"], "title": row.get("title"),
            "filename": row.get("original_filename"), "systemIds": row.get("system_ids") or [],
            "page": (row.get("metadata") or {}).get("page"),
            "section": (row.get("metadata") or {}).get("section"),
        } for row in rows]
        return {"results": results, "count": len(results), "scopeId": scope_id,
                "anchorChunkId": chunk_id, "window": window,
                "source": "uploaded_documents", "truncated": any(r["textTruncated"] for r in results),
                "coverage": "Bounded neighboring passages, not the entire document."}
