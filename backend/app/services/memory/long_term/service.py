"""Service-layer logic for long term memory."""

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from ....core.config import get_settings
from ....repositories.ingestion_pipeline_repository import IngestionPipelineRepository
from ....repositories.long_term_memory_repository import LongTermMemoryRepository
from ...ai_model import GeminiEmbeddingClient
from .recall_verifier import LongTermMemoryRecallVerifier


LONG_TERM_MEMORY_TYPES = {
    "durable_preference",
    "investigation_summary",
    "resolution_note",
    "failure_pattern",
}
DEFAULT_MEMORY_SCOPE_ID = "default-team"
MIN_LONG_TERM_MEMORY_CONFIDENCE = 0.75
MAX_TITLE_LENGTH = 120
MAX_SUMMARY_LENGTH = 1200
MAX_EMBEDDING_TEXT_LENGTH = 2000
RECALL_STOPWORDS = {
    "about",
    "after",
    "also",
    "and",
    "are",
    "because",
    "before",
    "between",
    "check",
    "during",
    "first",
    "for",
    "from",
    "has",
    "have",
    "impact",
    "into",
    "likely",
    "next",
    "not",
    "outage",
    "related",
    "system",
    "systems",
    "that",
    "the",
    "this",
    "time",
    "was",
    "when",
    "with",
}


@dataclass(frozen=True)
class LongTermMemoryDecision:
    """Encapsulates long term memory decision behavior."""
    allowed: bool
    proposal: dict[str, Any] | None = None
    reason: str = ""


@dataclass
class LongTermMemoryWriteGuard:
    """Encapsulates long term memory write guard behavior."""
    _secret_patterns: list[re.Pattern[str]] = field(
        default_factory=lambda: [
            re.compile(r"(?i)\b(api[_ -]?key|token|password|secret|credential)\s*[:=]\s*\S+"),
            re.compile(r"(?i)\b(postgresql|postgres|neo4j|mysql|mongodb)://\S+"),
            re.compile(r"(?i)\bsk-[A-Za-z0-9_-]+"),
        ]
    )

    def validate_many(
        self,
        proposals: list[Any],
        response: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Perform validate many."""
        return [
            decision.proposal
            for proposal in proposals
            if (decision := self.validate(proposal, response)).allowed and decision.proposal
        ]

    def validate_many_with_results(
        self,
        proposals: list[Any],
        response: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Perform validate many with results."""
        results = []
        for proposal in proposals:
            decision = self.validate(proposal, response)
            proposal_dict = proposal if isinstance(proposal, dict) else {}
            result = {
                "type": "long_term_memory",
                "accepted": decision.allowed,
                "reason": decision.reason,
                "memoryType": proposal_dict.get("memoryType"),
                "title": proposal_dict.get("title"),
            }
            if decision.allowed and decision.proposal:
                result["proposal"] = decision.proposal
            results.append(result)
        return results

    def validate(self, proposal: Any, response: dict[str, Any] | None = None) -> LongTermMemoryDecision:
        """Perform validate."""
        if not isinstance(proposal, dict):
            return self._reject("Proposal must be an object.")

        memory_type = str(proposal.get("memoryType") or "").strip()
        if memory_type not in LONG_TERM_MEMORY_TYPES:
            return self._reject("Unsupported long-term memory type.")

        confidence = self._bounded_confidence(proposal.get("confidence"))
        if confidence < MIN_LONG_TERM_MEMORY_CONFIDENCE:
            return self._reject("Long-term memory confidence is too low.")

        title = self._compact(proposal.get("title"), MAX_TITLE_LENGTH)
        summary = self._compact(proposal.get("summary"), MAX_SUMMARY_LENGTH)
        if not title or not summary:
            return self._reject("Long-term memory requires title and summary.")
        if self._contains_secret(title) or self._contains_secret(summary):
            return self._reject("Long-term memory contains a secret-like value.")

        details = proposal.get("details") if isinstance(proposal.get("details"), dict) else {}
        evidence_references = self._normalize_evidence_references(proposal.get("evidenceReferences"))
        system_ids = self._normalize_system_ids(proposal.get("systemIds"))
        if not system_ids:
            return self._reject("Long-term memory requires at least one subject system ID.")

        if memory_type in {"investigation_summary", "resolution_note", "failure_pattern"}:
            if not evidence_references and not self._has_current_evidence(response):
                return self._reject("Investigation memories require evidence references.")

        embedding_text = self._compact(
            proposal.get("embeddingText") or self._build_embedding_text(memory_type, title, summary, details),
            MAX_EMBEDDING_TEXT_LENGTH,
        )
        if not embedding_text or self._contains_secret(embedding_text):
            return self._reject("Long-term memory embedding text is invalid.")

        source_text = self._compact(proposal.get("sourceText"), MAX_EMBEDDING_TEXT_LENGTH * 6)
        if source_text and self._contains_secret(source_text):
            return self._reject("Long-term memory source text contains a secret-like value.")

        return self._allow(
            {
                "memoryType": memory_type,
                "title": title,
                "summary": summary,
                "details": details,
                "systemIds": system_ids,
                "evidenceReferences": evidence_references or self._evidence_from_response(response),
                "confidence": confidence,
                "embeddingText": embedding_text,
                "sourceText": source_text,
                "expiresAt": proposal.get("expiresAt"),
            }
        )

    def _build_embedding_text(self, memory_type: str, title: str, summary: str, details: dict[str, Any]) -> str:
        """Internal helper for build embedding text."""
        detail_parts = []
        for key in ("likelyCause", "impact", "resolution", "dependencyPath", "observedSignals"):
            value = details.get(key)
            if value:
                detail_parts.append(f"{key}: {value}")
        return "\n".join([f"type: {memory_type}", f"title: {title}", f"summary: {summary}", *detail_parts])

    def _normalize_system_ids(self, value: Any) -> list[str]:
        """Internal helper for normalize system ids."""
        if not isinstance(value, list):
            return []
        normalized = []
        for item in value:
            system_id = str(item or "").strip()
            if system_id and len(system_id) <= 120 and not self._contains_secret(system_id):
                normalized.append(system_id)
        return list(dict.fromkeys(normalized))[:20]

    def _normalize_evidence_references(self, value: Any) -> list[dict[str, Any]]:
        """Internal helper for normalize evidence references."""
        if not isinstance(value, list):
            return []
        return [item for item in value[:20] if isinstance(item, dict)]

    def _has_current_evidence(self, response: dict[str, Any] | None) -> bool:
        """Internal helper for has current evidence."""
        return bool(response and (response.get("evidence") or response.get("toolTrace") or response.get("references")))

    def _evidence_from_response(self, response: dict[str, Any] | None) -> list[dict[str, Any]]:
        """Internal helper for evidence from response."""
        if not response:
            return []
        evidence = response.get("evidence") if isinstance(response.get("evidence"), list) else []
        references = response.get("references") if isinstance(response.get("references"), list) else []
        tool_trace = response.get("toolTrace") if isinstance(response.get("toolTrace"), list) else []
        compact_tools = [
            {
                "type": "tool_trace",
                "tool": item.get("tool"),
                "status": item.get("status"),
                "args": item.get("args"),
            }
            for item in tool_trace[:10]
            if isinstance(item, dict)
        ]
        return [*evidence[:10], *references[:10], *compact_tools][:20]

    def _compact(self, value: Any, max_length: int) -> str:
        """Internal helper for compact."""
        text = " ".join(str(value or "").split())
        return text[:max_length].rstrip()

    def _contains_secret(self, text: str) -> bool:
        """Internal helper for contains secret."""
        return any(pattern.search(str(text or "")) for pattern in self._secret_patterns)

    def _bounded_confidence(self, value: Any) -> float:
        """Internal helper for bounded confidence."""
        try:
            return max(0.0, min(1.0, float(value)))
        except (TypeError, ValueError):
            return 0.0

    def _allow(self, proposal: dict[str, Any]) -> LongTermMemoryDecision:
        """Internal helper for allow."""
        return LongTermMemoryDecision(allowed=True, proposal=proposal)

    def _reject(self, reason: str) -> LongTermMemoryDecision:
        """Internal helper for reject."""
        return LongTermMemoryDecision(allowed=False, reason=reason)


# Coordinates validation, embedding generation, persistence, and response mapping.
class LongTermMemoryService:
    """Encapsulates long term memory service behavior."""
    def __init__(
        self,
        repository: LongTermMemoryRepository | None = None,
        embedding_client: GeminiEmbeddingClient | None = None,
        pipeline_repository: IngestionPipelineRepository | None = None,
        recall_verifier: LongTermMemoryRecallVerifier | None = None,
    ):
        """Internal helper for initialize the instance."""
        self.repository = repository or LongTermMemoryRepository()
        self.embedding_client = embedding_client or GeminiEmbeddingClient()
        self.pipeline_repository = pipeline_repository or IngestionPipelineRepository()
        self.recall_verifier = recall_verifier or LongTermMemoryRecallVerifier()
        self.settings = get_settings()
        self.write_guard = LongTermMemoryWriteGuard()

    def save_memory(
        self,
        user_id: str,
        proposal: dict[str, Any],
        source_session_id: str | None = None,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> dict[str, Any]:
        """Perform save memory."""
        normalized_user_id = self._required_user_id(user_id)
        normalized_scope_id = self._normalize_scope_id(scope_id)
        embedding_text = str(proposal.get("embeddingText") or "").strip()
        embedding = proposal.get("_embedding") if isinstance(proposal.get("_embedding"), list) else None
        if embedding is None:
            embedding = self.embedding_client.embed_text(embedding_text, "long-term memory embedding")
        row = self.repository.insert_memory(
            {
                "id": uuid4(),
                "user_id": normalized_user_id,
                "scope_id": normalized_scope_id,
                "memory_type": proposal["memoryType"],
                "title": proposal["title"],
                "summary": proposal["summary"],
                "details": proposal.get("details") or {},
                "system_ids": proposal.get("systemIds") or [],
                "source_session_id": self._optional_uuid(source_session_id),
                "source_event_ids": [],
                "evidence_references": proposal.get("evidenceReferences") or [],
                "confidence": proposal.get("confidence") or MIN_LONG_TERM_MEMORY_CONFIDENCE,
                "embedding_text": embedding_text,
                "embedding_provider": "gemini",
                "embedding_model": self.settings.ai_embedding_model,
                "embedding": embedding,
                "status": proposal.get("status") or "active",
                "expires_at": self._optional_datetime(proposal.get("expiresAt")),
            }
        )
        return self._map_memory(row)

    def update_status(self, memory_id: str | UUID, status: str) -> dict[str, Any] | None:
        """Update status."""
        row = self.repository.update_status(UUID(str(memory_id)), status)
        return self._map_memory(row) if row else None

    def list_pending_review_memories(
        self,
        user_id: str,
        memory_type: str = "",
        limit: int = 30,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> list[dict[str, Any]]:
        """Return pending review memories."""
        self._required_user_id(user_id)
        normalized_scope_id = self._normalize_scope_id(scope_id)
        normalized_type = str(memory_type or "").strip()
        if normalized_type and normalized_type not in LONG_TERM_MEMORY_TYPES:
            raise ValueError("Unsupported long-term memory type.")
        rows = self.repository.list_memories_by_status(
            normalized_scope_id,
            "pending_review",
            normalized_type,
            max(1, min(100, int(limit or 30))),
        )
        return [self._map_memory(row) for row in rows]

    def get_memory_for_review(
        self,
        user_id: str,
        memory_id: str | UUID,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> dict[str, Any] | None:
        """Return memory for review."""
        self._required_user_id(user_id)
        row = self.repository.get_memory(UUID(str(memory_id)), self._normalize_scope_id(scope_id))
        return self._map_memory(row) if row else None

    def approve_pending_memory(
        self,
        user_id: str,
        memory_id: str | UUID,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> dict[str, Any]:
        """Perform approve pending memory."""
        self._required_user_id(user_id)
        normalized_scope_id = self._normalize_scope_id(scope_id)
        row = self.repository.get_memory(UUID(str(memory_id)), normalized_scope_id)
        if not row:
            raise ValueError("Long-term memory was not found.")
        if row.get("status") != "pending_review":
            raise ValueError("Only pending_review memories can be approved.")

        decision = self.write_guard.validate(self._proposal_from_row(row), {})
        if not decision.allowed:
            raise ValueError(f"Long-term memory cannot be approved: {decision.reason}")

        updated = self.repository.update_review_status(UUID(str(memory_id)), normalized_scope_id, "active")
        if not updated:
            raise ValueError("Long-term memory review status changed before approval.")
        return self._map_memory(updated)

    def reject_pending_memory(
        self,
        user_id: str,
        memory_id: str | UUID,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> dict[str, Any]:
        """Perform reject pending memory."""
        self._required_user_id(user_id)
        normalized_scope_id = self._normalize_scope_id(scope_id)
        row = self.repository.get_memory(UUID(str(memory_id)), normalized_scope_id)
        if not row:
            raise ValueError("Long-term memory was not found.")
        if row.get("status") != "pending_review":
            raise ValueError("Only pending_review memories can be rejected.")

        updated = self.repository.update_review_status(UUID(str(memory_id)), normalized_scope_id, "rejected")
        if not updated:
            raise ValueError("Long-term memory review status changed before rejection.")
        return self._map_memory(updated)

    def save_many(
        self,
        user_id: str,
        proposals: list[dict[str, Any]],
        source_session_id: str | None = None,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> list[dict[str, Any]]:
        """Perform save many."""
        saved = []
        for proposal in proposals:
            try:
                saved.append(self.save_memory(user_id, proposal, source_session_id, scope_id))
            except Exception as error:
                print("[MemoryTool] saveLongTermMemory failed:", str(error))
        return saved

    def recall_memories(
        self,
        user_id: str,
        query: str,
        memory_type: str = "",
        system_ids: list[str] | None = None,
        limit: int = 5,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> list[dict[str, Any]]:
        """Perform recall memories."""
        self._required_user_id(user_id)
        normalized_scope_id = self._normalize_scope_id(scope_id)
        normalized_type = str(memory_type or "").strip()
        normalized_system_ids = [str(item).strip() for item in (system_ids or []) if str(item).strip()]
        normalized_limit = max(1, min(10, int(limit or 5)))
        query_text = " ".join(str(query or "").split())
        if not query_text:
            rows = self.repository.list_memories(
                normalized_scope_id,
                normalized_type,
                normalized_system_ids,
                normalized_limit,
            )
            rows = [self._with_match_reason(row, "system_id_match" if normalized_system_ids else "recent_active") for row in rows]
        else:
            embedding = self.embedding_client.embed_text(query_text, "long-term memory recall")
            try:
                rows = self._with_match_reason_many(
                    self._filter_recalled_rows(
                        self.pipeline_repository.search_chunks(
                            normalized_scope_id,
                            embedding,
                            normalized_type,
                            normalized_system_ids,
                            normalized_limit,
                        ),
                        query_text,
                    ),
                    "semantic_chunk_match",
                )
            except Exception as error:
                print("[MemoryPipeline] chunk recall fallback:", str(error))
                rows = []
            if not rows:
                rows = self._with_match_reason_many(
                    self._filter_recalled_rows(
                        self.repository.search_memories(
                            normalized_scope_id,
                            embedding,
                            normalized_type,
                            normalized_system_ids,
                            normalized_limit,
                        ),
                        query_text,
                    ),
                    "semantic_memory_match",
                )
            if normalized_system_ids:
                rows = self._merge_recall_rows(
                    rows,
                    self._with_match_reason_many(
                        self.repository.list_memories(
                            normalized_scope_id,
                            normalized_type,
                            normalized_system_ids,
                            normalized_limit,
                        ),
                        "system_id_match",
                    ),
                    normalized_limit,
                )
        rows = self._evaluate_recalled_rows(rows, query_text, normalized_type, normalized_system_ids)
        return [self._map_memory(row) for row in rows]

    def _evaluate_recalled_rows(
        self,
        rows: list[dict[str, Any]],
        query_text: str,
        memory_type: str,
        system_ids: list[str],
    ) -> list[dict[str, Any]]:
        """Gate live recall results before they can become agent context."""
        if not rows or not query_text or not getattr(self.settings, "long_term_memory_recall_verifier_enabled", True):
            return rows

        result = self.recall_verifier.verify(
            {
                "query": query_text,
                "memoryType": memory_type,
                "systemIds": system_ids,
                "memories": [self._summarize_recall_row(row) for row in rows],
            }
        )
        status = str(result.get("status") or "")
        if status in {"skipped", "unverified"}:
            return self._handle_unverified_recall(rows, result)

        judgments = self._recall_judgments_by_key(result)
        evaluated_rows = []
        for row in rows:
            judgment = self._judgment_for_row(row, judgments)
            if self._allows_recalled_memory(status, judgment):
                evaluated_rows.append(
                    {
                        **row,
                        "retrieval_evaluation": self._memory_retrieval_evaluation(result, judgment),
                    }
                )
        if evaluated_rows or getattr(self.settings, "long_term_memory_recall_verifier_fail_closed", False):
            return evaluated_rows
        return self._handle_unverified_recall(rows, result)

    def _handle_unverified_recall(
        self,
        rows: list[dict[str, Any]],
        result: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Handle unavailable recall verification according to fail-open settings."""
        if getattr(self.settings, "long_term_memory_recall_verifier_fail_closed", False):
            return []
        return [
            {
                **row,
                "retrieval_evaluation": {
                    "status": result.get("status") or "unverified",
                    "model": result.get("model") or "",
                    "relevance": "unverified",
                    "reason": "; ".join(result.get("issues") or [])[:300],
                    "issues": result.get("issues") or [],
                },
            }
            for row in rows
        ]

    def _allows_recalled_memory(self, status: str, judgment: dict[str, str] | None) -> bool:
        """Return whether a verified memory may be exposed to the agent."""
        if judgment is None:
            return False
        relevance = judgment.get("relevance")
        if relevance in {"relevant", "weak"}:
            return True
        return False

    def _memory_retrieval_evaluation(
        self,
        result: dict[str, Any],
        judgment: dict[str, str] | None,
    ) -> dict[str, Any]:
        """Build compact per-memory recall evaluation metadata."""
        return {
            "status": result.get("status") or "unverified",
            "model": result.get("model") or "",
            "relevance": (judgment or {}).get("relevance") or "unknown",
            "reason": (judgment or {}).get("reason") or "",
            "issues": result.get("issues") or [],
        }

    def _recall_judgments_by_key(self, result: dict[str, Any]) -> dict[str, dict[str, str]]:
        """Index verifier judgments by memory id and title."""
        judgments = {}
        for item in result.get("judgments") or []:
            if not isinstance(item, dict):
                continue
            memory_id = str(item.get("memoryId") or "").strip().lower()
            title = str(item.get("title") or "").strip().casefold()
            if memory_id:
                judgments[f"id:{memory_id}"] = item
            if title:
                judgments[f"title:{title}"] = item
        return judgments

    def _judgment_for_row(
        self,
        row: dict[str, Any],
        judgments: dict[str, dict[str, str]],
    ) -> dict[str, str] | None:
        """Find the verifier judgment for a recalled row."""
        memory_id = str(row.get("id") or "").strip().lower()
        if memory_id and f"id:{memory_id}" in judgments:
            return judgments[f"id:{memory_id}"]
        title = str(row.get("title") or "").strip().casefold()
        if title and f"title:{title}" in judgments:
            return judgments[f"title:{title}"]
        return None

    def _summarize_recall_row(self, row: dict[str, Any]) -> dict[str, Any]:
        """Keep recall verifier input compact."""
        return {
            "memoryId": str(row.get("id") or ""),
            "memoryType": row.get("memory_type"),
            "title": row.get("title"),
            "summary": row.get("summary"),
            "systemIds": list(row.get("system_ids") or []),
            "confidence": row.get("confidence"),
            "similarity": row.get("similarity"),
            "matchReason": row.get("match_reason"),
            "chunkText": row.get("chunk_text"),
        }

    def _with_match_reason_many(self, rows: list[dict[str, Any]], match_reason: str) -> list[dict[str, Any]]:
        """Internal helper for with match reason many."""
        return [self._with_match_reason(row, match_reason) for row in rows]

    def _with_match_reason(self, row: dict[str, Any], match_reason: str) -> dict[str, Any]:
        """Internal helper for with match reason."""
        if row.get("match_reason"):
            return row
        return {**row, "match_reason": match_reason}

    def _merge_recall_rows(
        self,
        primary_rows: list[dict[str, Any]],
        fallback_rows: list[dict[str, Any]],
        limit: int,
    ) -> list[dict[str, Any]]:
        """Internal helper for merge recall rows."""
        merged = []
        seen_ids = set()
        for row in [*primary_rows, *fallback_rows]:
            memory_id = str(row.get("id") or "")
            if memory_id and memory_id in seen_ids:
                continue
            if memory_id:
                seen_ids.add(memory_id)
            merged.append(row)
            if len(merged) >= limit:
                break
        return merged

    # Keeps weak or semantically unrelated vector hits out of agent evidence.
    def _filter_recalled_rows(self, rows: list[dict[str, Any]], query_text: str) -> list[dict[str, Any]]:
        """Internal helper for filter recalled rows."""
        if not query_text:
            return rows
        return [row for row in rows if self._passes_similarity(row) and self._passes_text_overlap(row, query_text)]

    def _passes_similarity(self, row: dict[str, Any]) -> bool:
        """Internal helper for passes similarity."""
        if row.get("similarity") is None:
            return True
        try:
            similarity = float(row.get("similarity") or 0)
        except (TypeError, ValueError):
            return False
        threshold = float(getattr(self.settings, "long_term_memory_recall_min_similarity", 0.75) or 0.75)
        return similarity >= threshold

    def _passes_text_overlap(self, row: dict[str, Any], query_text: str) -> bool:
        """Internal helper for passes text overlap."""
        query_tokens = self._recall_tokens(query_text)
        if not query_tokens:
            return True
        memory_tokens = self._recall_tokens(self._recall_match_text(row))
        overlap = query_tokens.intersection(memory_tokens)
        required = max(1, int(getattr(self.settings, "long_term_memory_recall_min_overlap_terms", 2) or 2))
        return len(overlap) >= required

    def _recall_match_text(self, row: dict[str, Any]) -> str:
        """Internal helper for recall match text."""
        details = row.get("details") if isinstance(row.get("details"), dict) else {}
        detail_text = " ".join(str(value or "") for value in details.values())
        return " ".join(
            str(part or "")
            for part in [
                row.get("title"),
                row.get("summary"),
                detail_text,
                row.get("chunk_text"),
                row.get("embedding_text"),
            ]
        )

    def _recall_tokens(self, text: str) -> set[str]:
        """Internal helper for recall tokens."""
        return {
            token
            for token in re.findall(r"[a-z0-9]+", str(text or "").lower())
            if len(token) >= 3 and token not in RECALL_STOPWORDS
        }

    def _map_memory(self, row: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for map memory."""
        return {
            "type": "long_term_memory",
            "memoryId": str(row.get("id")),
            "scopeId": row.get("scope_id") or DEFAULT_MEMORY_SCOPE_ID,
            "userId": row.get("user_id"),
            "memoryType": row.get("memory_type"),
            "title": row.get("title"),
            "summary": row.get("summary"),
            "status": row.get("status"),
            "systemIds": list(row.get("system_ids") or []),
            "confidence": float(row.get("confidence") or 0),
            "evidenceReferences": row.get("evidence_references") or [],
            "similarity": float(row["similarity"]) if row.get("similarity") is not None else None,
            "matchReason": row.get("match_reason"),
            "retrievalEvaluation": row.get("retrieval_evaluation"),
            "chunkId": str(row.get("chunk_id")) if row.get("chunk_id") else None,
            "chunkIndex": row.get("chunk_index"),
            "chunkText": row.get("chunk_text"),
            "createdAt": row["created_at"].isoformat() if row.get("created_at") else None,
            "updatedAt": row["updated_at"].isoformat() if row.get("updated_at") else None,
        }

    def _proposal_from_row(self, row: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for proposal from row."""
        return {
            "memoryType": row.get("memory_type"),
            "title": row.get("title"),
            "summary": row.get("summary"),
            "details": row.get("details") if isinstance(row.get("details"), dict) else {},
            "systemIds": list(row.get("system_ids") or []),
            "evidenceReferences": row.get("evidence_references") or [],
            "confidence": row.get("confidence"),
            "embeddingText": row.get("embedding_text") or "",
            "expiresAt": row.get("expires_at"),
        }

    def _required_user_id(self, user_id: str) -> str:
        """Internal helper for required user id."""
        normalized = str(user_id or "").strip()
        if not normalized:
            raise ValueError("userId is required for long-term memory.")
        return normalized

    def _normalize_scope_id(self, scope_id: str) -> str:
        """Internal helper for normalize scope id."""
        normalized = str(scope_id or "").strip()
        return normalized or DEFAULT_MEMORY_SCOPE_ID

    def _optional_uuid(self, value: str | None) -> UUID | None:
        """Internal helper for optional uuid."""
        if not value:
            return None
        try:
            return UUID(str(value))
        except ValueError:
            return None

    def _optional_datetime(self, value: Any) -> datetime | None:
        """Internal helper for optional datetime."""
        if not value:
            return None
        if isinstance(value, datetime):
            return value
        try:
            return datetime.fromisoformat(str(value))
        except ValueError:
            return None
