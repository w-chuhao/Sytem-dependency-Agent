"""Cost-aware online evaluation gate for recalled long-term memories."""

import re
from collections.abc import Callable
from typing import Any

from .verifier import LongTermMemoryRecallVerifier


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


class LongTermMemoryRecallEvaluationGate:
    """Filters, verifies, and annotates live recall candidates."""

    def __init__(
        self,
        verifier: LongTermMemoryRecallVerifier | None = None,
        settings: Any | None = None,
        verifier_top_k: int = 5,
    ):
        """Initialize gate dependencies."""
        self.verifier = verifier or LongTermMemoryRecallVerifier()
        self.settings = settings
        self.verifier_top_k = max(1, min(10, int(verifier_top_k or 5)))
        self._intent_cache: dict[tuple[Any, ...], dict[str, Any]] = {}

    def filter_candidates(self, rows: list[dict[str, Any]], query_text: str) -> list[dict[str, Any]]:
        """Apply cheap similarity and lexical filters before model verification."""
        if not query_text:
            return rows
        return [
            row
            for row in rows
            if self._passes_similarity(row) and self._passes_text_overlap(row, query_text)
        ]

    def evaluate(
        self,
        rows: list[dict[str, Any]],
        query_text: str,
        memory_type: str,
        system_ids: list[str],
        metadata_filters: dict[str, Any] | None = None,
        decision_sink: Callable[[list[dict[str, Any]]], None] | None = None,
    ) -> list[dict[str, Any]]:
        """Gate live recall results before they can become agent context."""
        if not rows or not query_text or not self._verifier_enabled():
            return rows

        intent = self._retrieval_intent(query_text, memory_type, system_ids, metadata_filters or {})
        plausible_rows = self._plausible_rows(rows, intent)
        if not plausible_rows:
            return []

        rows_to_verify = plausible_rows[: self.verifier_top_k]
        result = self.verifier.verify(
            {
                **intent,
                "memories": [self._summarize_recall_row(row) for row in rows_to_verify],
            }
        )
        status = str(result.get("status") or "")
        if status in {"skipped", "unverified"}:
            evaluated_rows = self._handle_unverified_recall(plausible_rows, result)
            if decision_sink:
                decision_sink(
                    [
                        {
                            "memory_id": str(row.get("id") or ""),
                            "status": status or "unverified",
                            "relevance": "unverified",
                            "accepted": not self._fail_closed(),
                        }
                        for row in plausible_rows
                    ]
                )
            return evaluated_rows

        judgments = self._recall_judgments_by_key(result)
        evaluated_rows = []
        decisions = []
        for row in plausible_rows:
            judgment = self._judgment_for_row(row, judgments)
            verified_relevant = self._allows_recalled_memory(judgment)
            accepted = not self._is_explicitly_irrelevant(judgment)
            relevance = (judgment or {}).get("relevance") or "unverified"
            decisions.append(
                {
                    "memory_id": str(row.get("id") or ""),
                    "status": status or "unverified",
                    "relevance": relevance,
                    "accepted": accepted,
                }
            )
            if verified_relevant:
                evaluated_rows.append(
                    {
                        **row,
                        "retrieval_evaluation": self._memory_retrieval_evaluation(result, judgment),
                    }
                )
            elif accepted:
                evaluated_rows.append(self._advisory_recall_row(row, result, judgment))
        if decision_sink:
            decision_sink(decisions)
        return evaluated_rows

    def _retrieval_intent(
        self,
        query_text: str,
        memory_type: str,
        system_ids: list[str],
        metadata_filters: dict[str, Any],
    ) -> dict[str, Any]:
        """Build and cache deterministic retrieval intent for repeated prompts."""
        normalized_query = " ".join(str(query_text or "").split()).casefold()
        normalized_type = str(memory_type or "").strip()
        normalized_system_ids = tuple(str(item).strip() for item in system_ids if str(item).strip())
        normalized_metadata = (
            tuple(metadata_filters.get("symptomLabels") or []),
            tuple(metadata_filters.get("causeLabels") or []),
            tuple(metadata_filters.get("resolutionLabels") or []),
            str(metadata_filters.get("incidentClass") or ""),
            tuple(metadata_filters.get("dependencyPathSystemIds") or []),
        )
        cache_key = (normalized_query, normalized_type, normalized_system_ids, normalized_metadata)
        if cache_key not in self._intent_cache:
            self._intent_cache[cache_key] = {
                "query": query_text,
                "memoryType": normalized_type,
                "systemIds": list(normalized_system_ids),
                "symptomLabels": list(normalized_metadata[0]),
                "causeLabels": list(normalized_metadata[1]),
                "resolutionLabels": list(normalized_metadata[2]),
                "incidentClass": normalized_metadata[3],
                "dependencyPathSystemIds": list(normalized_metadata[4]),
                "queryTokens": sorted(self._recall_tokens(query_text)),
            }
        return self._intent_cache[cache_key]

    def _plausible_rows(self, rows: list[dict[str, Any]], intent: dict[str, Any]) -> list[dict[str, Any]]:
        """Keep only rows with a cheap system or text signal before verifier calls."""
        query_tokens = set(intent.get("queryTokens") or [])
        system_ids = {str(item).casefold() for item in intent.get("systemIds") or []}
        plausible = []
        for row in rows:
            row_system_ids = {str(item).casefold() for item in row.get("system_ids") or []}
            if system_ids and row_system_ids.intersection(system_ids):
                plausible.append(row)
                continue
            if query_tokens and query_tokens.intersection(self._recall_tokens(self._recall_match_text(row))):
                plausible.append(row)
        return plausible

    def _handle_unverified_recall(
        self,
        rows: list[dict[str, Any]],
        result: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Handle unavailable recall verification according to fail-open settings."""
        if self._fail_closed():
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

    def _allows_recalled_memory(self, judgment: dict[str, Any] | None) -> bool:
        """Return whether a verified memory may be exposed to the agent."""
        return bool(judgment and judgment.get("relevance") in {"expected", "acceptable"})

    def _is_explicitly_irrelevant(self, judgment: dict[str, Any] | None) -> bool:
        """Block only a model judgment that explicitly identifies recall noise."""
        return bool(judgment and judgment.get("relevance") == "irrelevant")

    def _advisory_recall_row(
        self,
        row: dict[str, Any],
        result: dict[str, Any],
        judgment: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Keep plausible recall as advisory when the verifier cannot classify it.

        The verifier receives a compact memory summary rather than the current
        graph and tool evidence, so an unknown or omitted verdict must not erase
        a deterministic system or retrieval match from the agent context.
        """
        return {
            **row,
            "retrieval_evaluation": {
                **self._memory_retrieval_evaluation(result, judgment),
                "relevance": "unverified",
            },
        }

    def _memory_retrieval_evaluation(
        self,
        result: dict[str, Any],
        judgment: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Build compact per-memory recall evaluation metadata."""
        return {
            "status": result.get("status") or "unverified",
            "model": result.get("model") or "",
            "relevance": (judgment or {}).get("relevance") or "unknown",
            "reason": (judgment or {}).get("reason") or "",
            "issues": result.get("issues") or [],
            "criteria": (judgment or {}).get("criteria") or {},
        }

    def _recall_judgments_by_key(self, result: dict[str, Any]) -> dict[str, dict[str, Any]]:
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
        judgments: dict[str, dict[str, Any]],
    ) -> dict[str, Any] | None:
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
        details = row.get("details") if isinstance(row.get("details"), dict) else {}
        return {
            "memoryId": str(row.get("id") or ""),
            "memoryType": row.get("memory_type"),
            "title": row.get("title"),
            "summary": row.get("summary"),
            "systemIds": list(row.get("system_ids") or []),
            "symptomLabels": list(row.get("symptom_labels") or []),
            "causeLabels": list(row.get("cause_labels") or []),
            "resolutionLabels": list(row.get("resolution_labels") or []),
            "incidentClass": row.get("incident_class"),
            "dependencyPathSystemIds": list(row.get("dependency_path_system_ids") or []),
            "sourceTimestamp": row.get("source_timestamp").isoformat()
            if row.get("source_timestamp")
            else None,
            "confidence": row.get("confidence"),
            "similarity": row.get("similarity"),
            "matchReason": row.get("match_reason"),
            "details": {
                key: details.get(key)
                for key in (
                    "likelyCause",
                    "resolution",
                    "dependencyPath",
                    "observedSignals",
                    "incidentClass",
                )
                if details.get(key)
            },
            "chunkText": row.get("chunk_text"),
        }

    def _passes_similarity(self, row: dict[str, Any]) -> bool:
        """Return whether a candidate clears the configured similarity floor."""
        if row.get("similarity") is None:
            return True
        try:
            similarity = float(row.get("similarity") or 0)
        except (TypeError, ValueError):
            return False
        threshold = float(getattr(self.settings, "long_term_memory_recall_min_similarity", 0.75) or 0.75)
        return similarity >= threshold

    def _passes_text_overlap(self, row: dict[str, Any], query_text: str) -> bool:
        """Return whether query terms overlap enough with memory text."""
        query_tokens = self._recall_tokens(query_text)
        if not query_tokens:
            return True
        memory_tokens = self._recall_tokens(self._recall_match_text(row))
        overlap = query_tokens.intersection(memory_tokens)
        required = max(1, int(getattr(self.settings, "long_term_memory_recall_min_overlap_terms", 2) or 2))
        return len(overlap) >= required

    def _recall_match_text(self, row: dict[str, Any]) -> str:
        """Return searchable text for cheap online recall checks."""
        details = row.get("details") if isinstance(row.get("details"), dict) else {}
        detail_text = " ".join(str(value or "") for value in details.values())
        metadata_text = " ".join(
            [
                *(str(value) for value in row.get("symptom_labels") or []),
                *(str(value) for value in row.get("cause_labels") or []),
                *(str(value) for value in row.get("resolution_labels") or []),
                str(row.get("incident_class") or ""),
                *(str(value) for value in row.get("dependency_path_system_ids") or []),
            ]
        )
        return " ".join(
            str(part or "")
            for part in [
                row.get("title"),
                row.get("summary"),
                detail_text,
                metadata_text,
                row.get("chunk_text"),
                row.get("embedding_text"),
            ]
        )

    def _recall_tokens(self, text: str) -> set[str]:
        """Tokenize recall text for lexical overlap checks."""
        return {
            token
            for token in re.findall(r"[a-z0-9]+", str(text or "").lower())
            if len(token) >= 3 and token not in RECALL_STOPWORDS
        }

    def _verifier_enabled(self) -> bool:
        """Return whether online verifier calls are enabled."""
        return bool(getattr(self.settings, "long_term_memory_recall_verifier_enabled", True))

    def _fail_closed(self) -> bool:
        """Return whether unavailable verification should block memories."""
        return bool(getattr(self.settings, "long_term_memory_recall_verifier_fail_closed", False))
