"""Online relevance verification for recalled long-term memories."""

import json
import re
from typing import Any

from .....core.config import get_settings
from ....ai_model import AITextClient


RECALL_VERIFIER_INSTRUCTIONS = [
    "You are a verifier for online long-term memory recall.",
    "Judge whether each recalled memory is relevant enough to use as advisory context in the current answer.",
    "Use only the current user query, requested system IDs, requested memory type, and recalled memory summaries.",
    "Current graph/tool results remain authoritative; memory is advisory.",
    "Do not judge whether recalled data is factually true or invalid. You only judge relevance from the supplied recall metadata.",
    "When the supplied information is incomplete, use unknown; it marks the memory as unverified advisory context and is not a rejection.",
    "Use expected for direct, high-confidence relevance to the current system, symptom, cause, resolution, or dependency path.",
    "Use acceptable for useful adjacent context, such as the same system plus a similar symptom or the same incident class.",
    "Use irrelevant for noisy results about a different system, unrelated symptom, unrelated cause, unrelated resolution, stale context, or cosmetic/non-operational detail.",
    "Use unknown when there is not enough information to classify the memory confidently.",
    "Do not invent missing facts.",
    "Return JSON only in this exact shape:",
    (
        '{ "status": "passed|warning|failed|unverified", '
        '"issues": ["..."], '
        '"judgments": ['
        '{"memoryId": "...", "title": "...", "relevance": "expected|acceptable|irrelevant|unknown", '
        '"reason": "...", "criteria": {"system_match": true, "noise_risk": "low|medium|high"}}'
        "] }"
    ),
]


class LongTermMemoryRecallVerifier:
    """Uses the verifier model to gate live long-term memory recall results."""

    def __init__(self, model_client: AITextClient | None = None, model: str | None = None):
        """Initialize verifier dependencies."""
        settings = get_settings()
        self.settings = settings
        self.model = model or settings.ai_verifier_model
        self.model_client = model_client or AITextClient(model=self.model)

    def is_configured(self) -> bool:
        """Return whether model verification can run."""
        return bool(getattr(self.settings, "ai_model_api_key", ""))

    def verify(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Return a stable relevance judgment for recalled memories."""
        memories = input_data.get("memories") if isinstance(input_data.get("memories"), list) else []
        if not memories:
            return {
                "status": "skipped",
                "model": self.model,
                "issues": ["No plausible recall candidates to verify."],
                "judgments": [],
            }
        if not self.is_configured():
            return {
                "status": "skipped",
                "model": self.model,
                "issues": ["AI_MODEL_API_KEY is not configured."],
                "judgments": [],
            }

        try:
            text = self.model_client.generate_text(
                self._build_prompt(input_data),
                "long-term memory recall verification",
            )
            return self._normalize_verification(self._extract_json(text))
        except Exception as error:
            return {
                "status": "unverified",
                "model": self.model,
                "issues": [str(error) or "Long-term memory recall verifier failed."],
                "judgments": [],
            }

    def _build_prompt(self, input_data: dict[str, Any]) -> str:
        """Build the verifier prompt."""
        return "\n".join(
            [
                *RECALL_VERIFIER_INSTRUCTIONS,
                "",
                f"Current user query: {input_data.get('query') or ''}",
                f"Requested memory type: {input_data.get('memoryType') or ''}",
                f"Requested system IDs: {json.dumps(input_data.get('systemIds') or [])}",
                f"Recalled memories: {json.dumps(input_data.get('memories') or [])}",
            ]
        )

    def _extract_json(self, text: str) -> Any:
        """Extract a JSON object from model output."""
        trimmed = str(text or "").strip()
        fenced = re.search(r"```json\s*([\s\S]*?)```", trimmed, re.IGNORECASE)
        candidate = fenced.group(1) if fenced else trimmed
        return json.loads(candidate)

    def _normalize_verification(self, parsed: Any) -> dict[str, Any]:
        """Normalize verifier output into a predictable shape."""
        status = parsed.get("status") if isinstance(parsed, dict) else None
        if status not in {"passed", "warning", "failed", "unverified"}:
            status = "unverified"
        judgments = parsed.get("judgments") if isinstance(parsed, dict) else []
        return {
            "status": status,
            "model": self.model,
            "issues": self._string_list(parsed.get("issues") if isinstance(parsed, dict) else []),
            "judgments": [
                self._normalize_judgment(item)
                for item in judgments[:10]
                if isinstance(item, dict)
            ],
        }

    def _normalize_judgment(self, item: dict[str, Any]) -> dict[str, Any]:
        """Normalize one memory relevance judgment."""
        relevance = str(item.get("relevance") or "unknown").strip()
        if relevance not in {"expected", "acceptable", "irrelevant", "unknown"}:
            relevance = "unknown"
        criteria = item.get("criteria") if isinstance(item.get("criteria"), dict) else {}
        return {
            "memoryId": str(item.get("memoryId") or "").strip(),
            "title": str(item.get("title") or "").strip(),
            "relevance": relevance,
            "reason": str(item.get("reason") or "").strip(),
            "criteria": criteria,
        }

    def _string_list(self, value: Any) -> list[str]:
        """Normalize model issues."""
        if not isinstance(value, list):
            return []
        return [str(item).strip() for item in value if str(item).strip()][:5]
