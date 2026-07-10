"""Validation and safety rules for long-term-memory proposals."""

import re
from dataclasses import dataclass, field
from typing import Any

from .constants import (
    LONG_TERM_MEMORY_TYPES,
    MAX_EMBEDDING_TEXT_LENGTH,
    MAX_SUMMARY_LENGTH,
    MAX_TITLE_LENGTH,
    MIN_LONG_TERM_MEMORY_CONFIDENCE,
)
from .metadata import metadata_embedding_lines, normalize_optional_metadata, normalize_string_list


@dataclass(frozen=True)
class LongTermMemoryDecision:
    """Result of validating one proposed long-term memory."""

    allowed: bool
    proposal: dict[str, Any] | None = None
    reason: str = ""


@dataclass
class LongTermMemoryWriteGuard:
    """Validate long-term-memory proposals before ingestion or approval."""

    _secret_patterns: list[re.Pattern[str]] = field(
        default_factory=lambda: [
            re.compile(r"(?i)\b(api[_ -]?key|token|password|secret|credential)\s*[:=]\s*\S+"),
            re.compile(r"(?i)\b(postgresql|postgres|neo4j|mysql|mongodb)://\S+"),
            re.compile(r"(?i)\bsk-[A-Za-z0-9_-]+"),
        ]
    )

    def validate_many(self, proposals: list[Any], response: dict[str, Any]) -> list[dict[str, Any]]:
        """Return normalized proposals that pass validation."""
        return [
            decision.proposal
            for proposal in proposals
            if (decision := self.validate(proposal, response)).allowed and decision.proposal
        ]

    def validate_many_with_results(
        self, proposals: list[Any], response: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Return one accepted/rejected result for every proposal."""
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
        """Validate and normalize one proposal."""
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
        system_ids = normalize_string_list(proposal.get("systemIds"), reject=self._contains_secret)
        if not system_ids:
            return self._reject("Long-term memory requires at least one subject system ID.")
        metadata = normalize_optional_metadata(proposal, reject=self._contains_secret)

        if memory_type in {"investigation_summary", "resolution_note", "failure_pattern"}:
            if not evidence_references and not self._has_current_evidence(response):
                return self._reject("Investigation memories require evidence references.")

        supplied_embedding_text = str(proposal.get("embeddingText") or "").strip()
        embedding_source = (
            self._embedding_with_metadata(supplied_embedding_text, metadata)
            if supplied_embedding_text
            else self._build_embedding_text(memory_type, title, summary, details, metadata)
        )
        embedding_text = self._compact(embedding_source, MAX_EMBEDDING_TEXT_LENGTH)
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
                **metadata,
                "evidenceReferences": evidence_references or self._evidence_from_response(response),
                "confidence": confidence,
                "embeddingText": embedding_text,
                "sourceText": source_text,
                "expiresAt": proposal.get("expiresAt"),
            }
        )

    def _build_embedding_text(
        self,
        memory_type: str,
        title: str,
        summary: str,
        details: dict[str, Any],
        metadata: dict[str, Any],
    ) -> str:
        detail_parts = []
        for key in ("likelyCause", "impact", "resolution", "dependencyPath", "observedSignals"):
            if details.get(key):
                detail_parts.append(f"{key}: {details[key]}")
        return "\n".join(
            [f"type: {memory_type}", f"title: {title}", f"summary: {summary}", *detail_parts, *metadata_embedding_lines(metadata)]
        )

    def _embedding_with_metadata(self, embedding_text: str, metadata: dict[str, Any]) -> str:
        """Append canonical metadata lines that are absent from supplied embedding text."""
        existing = embedding_text.casefold()
        missing_lines = [line for line in metadata_embedding_lines(metadata) if line.casefold() not in existing]
        return "\n".join([embedding_text, *missing_lines])

    def _normalize_evidence_references(self, value: Any) -> list[dict[str, Any]]:
        if not isinstance(value, list):
            return []
        return [item for item in value[:20] if isinstance(item, dict)]

    def _has_current_evidence(self, response: dict[str, Any] | None) -> bool:
        return bool(response and (response.get("evidence") or response.get("toolTrace") or response.get("references")))

    def _evidence_from_response(self, response: dict[str, Any] | None) -> list[dict[str, Any]]:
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
        return " ".join(str(value or "").split())[:max_length].rstrip()

    def _contains_secret(self, text: str) -> bool:
        return any(pattern.search(str(text or "")) for pattern in self._secret_patterns)

    def _bounded_confidence(self, value: Any) -> float:
        try:
            return max(0.0, min(1.0, float(value)))
        except (TypeError, ValueError):
            return 0.0

    def _allow(self, proposal: dict[str, Any]) -> LongTermMemoryDecision:
        return LongTermMemoryDecision(allowed=True, proposal=proposal)

    def _reject(self, reason: str) -> LongTermMemoryDecision:
        return LongTermMemoryDecision(allowed=False, reason=reason)
