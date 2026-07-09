"""External verifier for long-term memory retrieval benchmark results."""

import json
import re
from typing import Any

from .....core.config import get_settings
from ....ai_model import GeminiTextClient


RETRIEVAL_VERIFIER_INSTRUCTIONS = [
    "You are a verifier for long-term memory retrieval quality.",
    "Judge whether retrieved memories are relevant to the benchmark query.",
    "Use only the benchmark labels and retrieved memory summaries.",
    "Do not invent missing memories or operational facts.",
    "Expected memories are required targets; acceptable memories are useful but not required.",
    "Flag irrelevant memories that are likely to add noise to an agent answer.",
    "Return JSON only in this exact shape:",
    (
        '{ "status": "passed|warning|failed|unverified", '
        '"issues": ["..."], '
        '"judgments": [{"title": "...", "relevance": "expected|acceptable|irrelevant|unknown", "reason": "..."}] }'
    ),
]


class RetrievalQualityVerifier:
    """Uses the configured verifier model to judge retrieval quality."""

    def __init__(self, model_client: GeminiTextClient | None = None, model: str | None = None):
        """Initialize verifier with the same model setting used by other verification paths."""
        settings = get_settings()
        self.settings = settings
        self.model = model or settings.ai_verifier_model
        self.model_client = model_client or GeminiTextClient(model=self.model)

    def is_configured(self) -> bool:
        """Return whether model verification can run."""
        return bool(getattr(self.settings, "ai_model_api_key", ""))

    def verify(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Return a stable verifier result without raising into worker loops."""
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
                "retrieval quality verification",
            )
            return self._normalize_verification(self._extract_json(text))
        except Exception as error:
            return {
                "status": "unverified",
                "model": self.model,
                "issues": [str(error) or "Retrieval verifier failed."],
                "judgments": [],
            }

    def _build_prompt(self, input_data: dict[str, Any]) -> str:
        """Build the verifier prompt."""
        return "\n".join(
            [
                *RETRIEVAL_VERIFIER_INSTRUCTIONS,
                "",
                f"Benchmark query: {input_data.get('query') or ''}",
                f"Expected titles: {json.dumps(input_data.get('expectedTitles') or [])}",
                f"Acceptable titles: {json.dumps(input_data.get('acceptableTitles') or [])}",
                f"Irrelevant titles: {json.dumps(input_data.get('irrelevantTitles') or [])}",
                f"Retrieved memories: {json.dumps(input_data.get('retrievedMemories') or [])}",
                f"Metric result: {json.dumps(input_data.get('metrics') or {})}",
            ]
        )

    def _extract_json(self, text: str) -> Any:
        """Extract the first JSON object from model output."""
        trimmed = str(text or "").strip()
        fenced = re.search(r"```json\s*([\s\S]*?)```", trimmed, re.IGNORECASE)
        candidate = fenced.group(1) if fenced else trimmed
        return json.loads(candidate)

    def _normalize_verification(self, parsed: Any) -> dict[str, Any]:
        """Normalize verifier output into a predictable response shape."""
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

    def _normalize_judgment(self, item: dict[str, Any]) -> dict[str, str]:
        """Normalize one retrieved-memory relevance judgment."""
        relevance = str(item.get("relevance") or "unknown").strip()
        if relevance not in {"expected", "acceptable", "irrelevant", "unknown"}:
            relevance = "unknown"
        return {
            "title": str(item.get("title") or "").strip(),
            "relevance": relevance,
            "reason": str(item.get("reason") or "").strip(),
        }

    def _string_list(self, value: Any) -> list[str]:
        """Normalize model issues."""
        if not isinstance(value, list):
            return []
        return [str(item).strip() for item in value if str(item).strip()][:5]
