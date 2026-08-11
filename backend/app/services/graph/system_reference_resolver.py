"""Service-layer logic for system reference resolver."""

import re
from dataclasses import dataclass
from typing import Any

from ..ai_model import GeminiTextClient
from ..shared.constants import CANDIDATE_RERANKING_INSTRUCTIONS
from .graph_chat_support import extract_json
from .dependency_graph_service import GraphService


# Normalizes identifiers for stable comparison and fuzzy matching.
def normalize_identifier(value: str) -> str:
    """Perform normalize identifier."""
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower().strip())


# Splits identifiers into comparable search tokens.
def tokenize_identifier(value: str) -> list[str]:
    """Perform tokenize identifier."""
    return [
        token
        for token in re.split(r"[^a-z0-9]+", str(value or "").lower())
        if token
    ]


# Computes a bounded Levenshtein edit distance for typo-tolerant exact matching.
def edit_distance(left: str, right: str, max_distance: int = 2) -> int:
    """Perform edit distance."""
    if left == right:
        return 0
    if abs(len(left) - len(right)) > max_distance:
        return max_distance + 1

    previous = list(range(len(right) + 1))
    for left_index, left_char in enumerate(left, start=1):
        current = [left_index]
        row_min = current[0]
        for right_index, right_char in enumerate(right, start=1):
            insert_cost = current[right_index - 1] + 1
            delete_cost = previous[right_index] + 1
            replace_cost = previous[right_index - 1] + (left_char != right_char)
            value = min(insert_cost, delete_cost, replace_cost)
            current.append(value)
            row_min = min(row_min, value)
        if row_min > max_distance:
            return max_distance + 1
        previous = current

    return previous[-1]


@dataclass
# Stores one candidate system match and its ranking details.
class CandidateScore:
    """Encapsulates candidate score behavior."""
    system_id: str
    score: int
    reasons: list[str]


# Resolves user-provided system references to canonical graph system IDs.
class SystemReferenceResolver:
    """Encapsulates system reference resolver behavior."""
    AUTO_RESOLVE_EDIT_DISTANCE = 2
    MIN_NOT_FOUND_CANDIDATE_SCORE = 20
    MIN_AMBIGUOUS_CANDIDATE_SCORE = 55

    def __init__(
        self,
        graph_service: GraphService | None = None,
        candidate_limit: int = 40,
        model_client: GeminiTextClient | None = None,
    ):
        """Internal helper for initialize the instance."""
        self.graph_service = graph_service or GraphService()
        self.candidate_limit = candidate_limit
        self.model_client = model_client or GeminiTextClient()

    # Ranks candidate system IDs and returns resolved, ambiguous, or not-found status.
    def resolve(self, question: str, raw_system_id: str) -> dict[str, Any]:
        """Perform resolve."""
        trimmed = str(raw_system_id or "").strip()
        if not trimmed:
            return self._not_found_response(trimmed, [])

        canonical_name_result = self._resolve_canonical_name(trimmed)
        if canonical_name_result is not None:
            return canonical_name_result

        db_candidates = self.graph_service.list_system_candidates(trimmed, self.candidate_limit)
        candidate_pool = db_candidates or self.graph_service.list_systems()
        exact_match = self._find_exact_or_normalized_match(trimmed, candidate_pool)
        if exact_match:
            return self._resolved_response(exact_match, "Exact or normalized match")

        scored = self._score_candidates(trimmed, candidate_pool, db_candidates, question)
        if not scored:
            return self._not_found_response(trimmed, [])

        top_candidate = scored[0]
        typo_distance = edit_distance(
            normalize_identifier(trimmed),
            normalize_identifier(top_candidate["systemId"]),
            self.AUTO_RESOLVE_EDIT_DISTANCE,
        )

        if typo_distance <= self.AUTO_RESOLVE_EDIT_DISTANCE:
            return self._resolved_response(
                top_candidate["systemId"],
                f"Small typo distance {typo_distance}",
                scored,
            )

        ranked = self._apply_gemini_ranking(question, trimmed, scored)
        if top_candidate["score"] < self.MIN_NOT_FOUND_CANDIDATE_SCORE:
            return self._not_found_response(trimmed, ranked[:1])
        if top_candidate["score"] < self.MIN_AMBIGUOUS_CANDIDATE_SCORE:
            return self._not_found_response(trimmed, ranked[:3])

        return {
            "status": "ambiguous",
            "message": self._build_not_found_message(trimmed, ranked),
            "resolvedSystemId": None,
            "closestSystemId": ranked[0]["systemId"] if ranked else None,
            "candidates": ranked,
        }

    def _resolve_canonical_name(self, raw_name: str) -> dict[str, Any] | None:
        """Resolve canonical node names before falling back to legacy ID ranking."""

        if not hasattr(self.graph_service, "list_system_records"):
            return None
        records = self.graph_service.list_system_records()
        normalized = normalize_identifier(raw_name)
        exact = [
            record for record in records
            if normalized in {
                normalize_identifier(record.get("name", "")),
                normalize_identifier(record.get("systemId", "")),
            }
        ]
        if len(exact) == 1:
            return self._resolved_response(exact[0]["systemId"], "Exact or normalized node name match")

        typo_matches = [
            record for record in records
            if edit_distance(normalized, normalize_identifier(record.get("name", "")), self.AUTO_RESOLVE_EDIT_DISTANCE)
            <= self.AUTO_RESOLVE_EDIT_DISTANCE
        ]
        if len(typo_matches) == 1:
            return self._resolved_response(typo_matches[0]["systemId"], "Unique node name typo within two edits")
        if len(typo_matches) > 1:
            candidates = [
                {"systemId": record["systemId"], "name": record.get("name", ""), "score": 0, "reasons": ["Node name within two edits"]}
                for record in typo_matches[:6]
            ]
            return {
                "status": "ambiguous",
                "message": self._build_not_found_message(raw_name, candidates),
                "resolvedSystemId": None,
                "closestSystemId": candidates[0]["systemId"],
                "candidates": candidates,
            }
        return None

    # Finds an exact match after case and separator normalization.
    def _find_exact_or_normalized_match(self, raw_system_id: str, candidate_pool: list[str]) -> str | None:
        """Internal helper for find exact or normalized match."""
        raw_lower = raw_system_id.lower()
        raw_normalized = normalize_identifier(raw_system_id)
        for system_id in candidate_pool:
            if system_id.lower() == raw_lower:
                return system_id
            if normalize_identifier(system_id) == raw_normalized:
                return system_id
        return None

    # Builds a resolved response with optional match diagnostics.
    def _resolved_response(
        self,
        system_id: str,
        reason: str,
        candidates: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Internal helper for resolved response."""
        return {
            "status": "resolved",
            "resolvedSystemId": system_id,
            "candidates": candidates or [],
            "matchReason": reason,
        }

    # Builds a not-found response that can still suggest the closest known node.
    def _not_found_response(
        self,
        raw_system_id: str,
        candidates: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Internal helper for not found response."""
        return {
            "status": "not_found",
            "message": self._build_not_found_message(raw_system_id, candidates),
            "resolvedSystemId": None,
            "closestSystemId": candidates[0]["systemId"] if candidates else None,
            "candidates": candidates,
        }

    # Formats the resolver message used by the graph agent for clarification answers.
    def _build_not_found_message(self, raw_system_id: str, candidates: list[dict[str, Any]]) -> str:
        """Internal helper for build not found message."""
        raw_label = raw_system_id or "the requested system"
        if candidates:
            return f"System '{raw_label}' was not found in the graph. The closest known system is '{candidates[0]['systemId']}'."
        return f"System '{raw_label}' was not found in the graph."

    # Scores candidate IDs against the raw user reference.
    def _score_candidates(
        self,
        raw_system_id: str,
        candidate_pool: list[str],
        db_candidates: list[str],
        question: str,
    ) -> list[dict[str, Any]]:
        """Internal helper for score candidates."""
        scored: list[dict[str, Any]] = []
        for index, system_id in enumerate(candidate_pool):
            candidate_score = self._score_one(raw_system_id, system_id)
            db_rank_boost = max(0, 20 - index * 2) if db_candidates else 0
            score = candidate_score.score + db_rank_boost
            if score <= 0:
                continue

            reasons = candidate_score.reasons
            if db_rank_boost:
                reasons = [*reasons, f"Neo4j shortlist rank boost +{db_rank_boost}"]

            scored.append(
                {
                    "systemId": system_id,
                    "score": score,
                    "reasons": reasons,
                    "suggestedQuestion": self._build_suggested_question(
                        question,
                        raw_system_id,
                        system_id,
                    ),
                }
            )

        return sorted(scored, key=lambda item: (-item["score"], item["systemId"]))[:6]

    # Lets Gemini rerank ambiguous candidates when model access is available.
    def _apply_gemini_ranking(
        self,
        question: str,
        raw_system_id: str,
        scored: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Internal helper for apply gemini ranking."""
        if len(scored) <= 1:
            return scored

        candidates = [candidate["systemId"] for candidate in scored]
        try:
            prompt = "\n".join(
                [
                    *CANDIDATE_RERANKING_INSTRUCTIONS,
                    f"User question: {question}",
                    f"Requested system reference: {raw_system_id}",
                    f"Candidates: {candidates}",
                ]
            )
            parsed = extract_json(self.model_client.generate_text(prompt, "candidate reranking"))
            ranking = parsed.get("ranked") if isinstance(parsed, dict) else []
            gemini_ranking = [candidate for candidate in ranking if candidate in candidates] if isinstance(ranking, list) else []
        except Exception:
            gemini_ranking = []

        reranked = []
        for candidate in scored:
            gemini_index = gemini_ranking.index(candidate["systemId"]) if candidate["systemId"] in gemini_ranking else -1
            gemini_boost = 20 - gemini_index * 4 if gemini_index >= 0 else 0
            reasons = list(candidate["reasons"])
            if gemini_index >= 0:
                reasons.append(f"Gemini ranked #{gemini_index + 1}")
            reranked.append({**candidate, "score": candidate["score"] + gemini_boost, "reasons": reasons})

        return sorted(reranked, key=lambda item: (-item["score"], item["systemId"]))

    # Scores one candidate using exact, substring, and token similarity signals.
    def _score_one(self, raw_system_id: str, candidate: str) -> CandidateScore:
        """Internal helper for score one."""
        raw_lower = str(raw_system_id or "").lower().strip()
        candidate_lower = str(candidate or "").lower().strip()
        raw_normalized = normalize_identifier(raw_system_id)
        candidate_normalized = normalize_identifier(candidate)
        raw_tokens = tokenize_identifier(raw_system_id)
        candidate_tokens = tokenize_identifier(candidate)
        reasons: list[str] = []
        score = 0

        if not raw_lower or not candidate_lower:
            return CandidateScore(candidate, score, reasons)

        if candidate_lower == raw_lower:
            score += 100
            reasons.append("Exact case-insensitive match")

        if candidate_normalized == raw_normalized:
            score += 90
            reasons.append("Normalized name match")

        if raw_lower in candidate_lower or candidate_lower in raw_lower:
            score += 45
            reasons.append("Direct text overlap")

        if raw_normalized and candidate_normalized and (
            raw_normalized in candidate_normalized
            or candidate_normalized in raw_normalized
        ):
            score += 35
            reasons.append("Normalized partial match")

        if raw_tokens:
            overlap = len([token for token in raw_tokens if token in candidate_tokens])
            if overlap:
                score += round((overlap / len(raw_tokens)) * 30)
                reasons.append(f"Token overlap {overlap}/{len(raw_tokens)}")

        return CandidateScore(candidate, score, reasons)

    # Builds a follow-up question that includes the resolved candidate ID.
    def _build_suggested_question(
        self,
        original_question: str,
        raw_system_id: str,
        canonical_system_id: str,
    ) -> str:
        """Internal helper for build suggested question."""
        if raw_system_id:
            replaced = re.sub(
                re.escape(raw_system_id),
                canonical_system_id,
                original_question,
                count=1,
                flags=re.IGNORECASE,
            )
            if replaced and replaced != original_question:
                return replaced

        return f"Show system {canonical_system_id}."
