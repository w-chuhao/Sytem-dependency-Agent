"""Resolve approved recalled learnings to scoped original passages without search."""

from datetime import datetime, timezone
from uuid import UUID

from ....repositories.evidence_repository import EvidenceRepository
from ....repositories.long_term_memory_repository import LongTermMemoryRepository
from ...evidence.context import EvidenceContextService
from .admission import eligible


class MemorySourceEvidenceService:
    def __init__(self, memory_repository=None, evidence_repository=None):
        self.memories = memory_repository or LongTermMemoryRepository()
        self.evidence = evidence_repository or EvidenceRepository()

    def resolve(self, *, memory_ids: list[str], scope_id: str, allowed_ids: set[str],
                cache: dict, used_anchors: set[str]) -> dict:
        if not memory_ids or len(memory_ids) > 2 or any(value not in allowed_ids for value in memory_ids):
            raise ValueError("Choose at most two memoryIds actually recalled in this run.")
        results, outcomes = [], []
        for memory_id in dict.fromkeys(memory_ids):
            if memory_id in cache:
                saved = cache[memory_id]
                results.extend(saved["results"])
                outcomes.append(saved["outcome"])
                continue
            memory = self.memories.get_memory(UUID(memory_id), scope_id)
            if (not memory or memory.get("status") != "active" or not eligible(memory)
                    or (memory.get("expires_at") is not None and memory["expires_at"] <= datetime.now(timezone.utc))):
                outcomes.append({"memoryId": memory_id, "status": "unavailable", "reason": "inactive_or_outside_scope"})
                continue
            admission = (memory.get("details") or {}).get("admission") or {}
            refs = [ref for case in admission.get("cases") or [] for ref in case.get("references") or []]
            passages, missing = [], 0
            for ref in refs:
                anchor = str(ref.get("chunkId") or "")
                if not anchor or (anchor not in used_anchors and len(used_anchors) >= 6):
                    missing += 1
                    continue
                used_anchors.add(anchor)
                rows = self.evidence.active_chunks_by_ids(ids=[UUID(anchor)], scope_id=scope_id,
                    system_ids=[], source_id=None, filters={})
                row = rows[0] if rows else None
                if (not row or str(row["source_id"]) != str(ref.get("sourceId"))
                        or (ref.get("sourceChecksum") and ref["sourceChecksum"] != row.get("source_checksum"))
                        or not ref.get("quote") or ref["quote"] not in row["chunk_text"]):
                    missing += 1
                    continue
                context = EvidenceContextService(self.evidence).get_context(chunk_id=anchor, scope_id=scope_id, window=0)
                if not context["results"]:
                    missing += 1
                for item in context["results"]:
                    passages.append({**item, "supportingMemoryId": memory_id})
            outcome = {"memoryId": memory_id, "status": "available" if passages and not missing else "partial" if passages else "unavailable",
                       "requestedAnchors": len(refs), "includedAnchors": len(passages), "omittedAnchors": missing,
                       "reason": "original_passages" if passages else "no_active_original_support"}
            cache[memory_id] = {"results": passages, "outcome": outcome}
            results.extend(passages)
            outcomes.append(outcome)
        unique = {item["chunkId"]: item for item in results}
        return {"results": list(unique.values()), "sourceOutcomes": outcomes, "count": len(unique),
                "source": "uploaded_documents", "scopeId": scope_id,
                "coverage": "Bounded original passages, not complete documents. Missing support permits attributed summary-level history only; do not invent procedural details or current causes."}
