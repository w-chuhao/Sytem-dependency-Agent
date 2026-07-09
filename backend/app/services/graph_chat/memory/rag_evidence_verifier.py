"""Service-layer logic for rag evidence verifier."""

import json
import re
from typing import Any

from ....core.config import get_settings
from ...ai_model import GeminiTextClient


RAG_EVIDENCE_VERIFIER_INSTRUCTIONS = [
    "You are a verifier for a RAG long-term memory ingestion pipeline.",
    "Check whether the proposed memory is grounded in the provided source text and indexed chunks.",
    "The source text, chunks, and retrieval results are the only evidence sources.",
    "Flag unsupported causes, systems, symptoms, impact, resolutions, or operational claims.",
    "Do not invent missing evidence.",
    "Return JSON only in this exact shape:",
    (
        '{ "status": "passed|warning|failed|unverified", '
        '"groundedness": 0.0, "coverage": 0.0, "citationUsefulness": 0.0, '
        '"issues": ["..."], "unsupportedClaims": ["..."] }'
    ),
]


# Uses the configured verifier model to judge whether indexed RAG evidence supports a memory.
class RagEvidenceVerifier:
    """Encapsulates rag evidence verifier behavior."""
    def __init__(self, model_client: GeminiTextClient | None = None, model: str | None = None):
        """Internal helper for initialize the instance."""
        settings = get_settings()
        self.model = model or settings.ai_verifier_model
        self.model_client = model_client or GeminiTextClient(model=self.model)
        self.settings = settings

    def is_configured(self) -> bool:
        """Perform is configured."""
        return bool(getattr(self.settings, "ai_model_api_key", ""))

    # Returns a stable verifier result without raising into the ingestion pipeline.
    def verify(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Perform verify."""
        if not self.is_configured():
            return {
                "status": "skipped",
                "model": self.model,
                "issues": ["AI_MODEL_API_KEY is not configured."],
                "unsupportedClaims": [],
                "groundedness": None,
                "coverage": None,
                "citationUsefulness": None,
            }

        try:
            text = self.model_client.generate_text(
                self._build_prompt(input_data),
                "rag evidence verification",
            )
            return self._normalize_verification(self._extract_json(text))
        except Exception as error:
            return {
                "status": "unverified",
                "model": self.model,
                "issues": [str(error) or "RAG verifier failed."],
                "unsupportedClaims": [],
                "groundedness": 0,
                "coverage": 0,
                "citationUsefulness": 0,
            }

    def _build_prompt(self, input_data: dict[str, Any]) -> str:
        """Internal helper for build prompt."""
        proposal = input_data.get("proposal") if isinstance(input_data.get("proposal"), dict) else {}
        return "\n".join(
            [
                *RAG_EVIDENCE_VERIFIER_INSTRUCTIONS,
                "",
                f"Memory type: {proposal.get('memoryType') or ''}",
                f"Title: {proposal.get('title') or ''}",
                f"Summary: {proposal.get('summary') or ''}",
                f"Details: {json.dumps(proposal.get('details') or {})}",
                f"System IDs: {json.dumps(proposal.get('systemIds') or [])}",
                f"Evidence references: {json.dumps(proposal.get('evidenceReferences') or [])}",
                f"Source text: {input_data.get('sourceText') or ''}",
                f"Indexed chunks: {json.dumps(input_data.get('chunks') or [])}",
                f"Retrieval results: {json.dumps(input_data.get('retrievalResults') or [])}",
            ]
        )

    def _extract_json(self, text: str) -> Any:
        """Internal helper for extract json."""
        trimmed = str(text or "").strip()
        fenced = re.search(r"```json\s*([\s\S]*?)```", trimmed, re.IGNORECASE)
        candidate = fenced.group(1) if fenced else trimmed
        return json.loads(candidate)

    def _normalize_verification(self, parsed: Any) -> dict[str, Any]:
        """Internal helper for normalize verification."""
        status = parsed.get("status") if isinstance(parsed, dict) else None
        if status not in {"passed", "warning", "failed", "unverified"}:
            status = "unverified"

        return {
            "status": status,
            "model": self.model,
            "issues": self._string_list(parsed.get("issues") if isinstance(parsed, dict) else []),
            "unsupportedClaims": self._string_list(
                parsed.get("unsupportedClaims") if isinstance(parsed, dict) else []
            ),
            "groundedness": self._score(parsed.get("groundedness") if isinstance(parsed, dict) else 0),
            "coverage": self._score(parsed.get("coverage") if isinstance(parsed, dict) else 0),
            "citationUsefulness": self._score(
                parsed.get("citationUsefulness") if isinstance(parsed, dict) else 0
            ),
        }

    def _string_list(self, value: Any) -> list[str]:
        """Internal helper for string list."""
        if not isinstance(value, list):
            return []
        return [str(item).strip() for item in value if str(item).strip()][:5]

    def _score(self, value: Any) -> float:
        """Internal helper for score."""
        try:
            return max(0.0, min(1.0, float(value)))
        except (TypeError, ValueError):
            return 0.0
