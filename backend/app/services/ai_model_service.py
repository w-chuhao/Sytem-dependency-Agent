import time
import json
from typing import Any

from ..core.config import get_settings

RETRYABLE_STATUS_CODES = {429, 500, 503}


# Wraps calls to the configured Gemini text generation API.
class GeminiTextClient:
    # Initializes the object with its dependencies and local state.
    def __init__(
        self,
        model: str | None = None,
        max_retries: int = 2,
        retry_delay_seconds: float = 0.5,
    ):
        self.settings = get_settings()
        self.model = model or self.settings.gemini_model
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds

    # Sends a prompt to Gemini and returns the generated text.
    def generate_text(self, prompt: str, purpose: str = "generation") -> str:
        if not self.settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured.")

        try:
            from google import genai
        except ImportError:
            raise RuntimeError("google-genai is not installed.")

        client = genai.Client(api_key=self.settings.gemini_api_key)

        for attempt in range(self.max_retries + 1):
            try:
                print(f"[Gemini] {purpose} using {self.model}")
                response = client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                )
                return str(getattr(response, "text", "") or "").strip()
            except Exception as error:
                status = self._get_error_status(error)
                if status not in RETRYABLE_STATUS_CODES or attempt >= self.max_retries:
                    raise self._normalize_error(error) from error
                time.sleep(self.retry_delay_seconds * (2 ** attempt))

        raise RuntimeError("Gemini request failed after retries.")

    # Extracts an HTTP-like status from Gemini SDK exceptions.
    def _get_error_status(self, error: Exception) -> int | None:
        candidates = [
            getattr(error, "status", None),
            getattr(error, "status_code", None),
            getattr(error, "code", None),
            getattr(getattr(error, "response", None), "status_code", None),
            getattr(getattr(error, "response", None), "status", None),
        ]
        for candidate in candidates:
            try:
                parsed = int(candidate)
            except (TypeError, ValueError):
                continue
            if 400 <= parsed <= 599:
                return parsed
        return None

    # Converts Gemini SDK exceptions into concise runtime errors.
    def _normalize_error(self, error: Exception) -> RuntimeError:
        status = self._get_error_status(error)
        if status in {401, 403}:
            return RuntimeError("Gemini rejected the API key or project configuration.")
        if status == 429:
            return RuntimeError("Gemini rate limit reached. Retry in a moment.")
        if status in {500, 503}:
            return RuntimeError("Gemini is temporarily unavailable. Retry in a moment.")
        return RuntimeError(str(error) or "Gemini request failed.")


# Creates deterministic or model-generated explanations for visible graph state.
class GraphExplanationService:
    # Initializes the object with its dependencies and local state.
    def __init__(self, model_client: GeminiTextClient | None = None):
        self.model_client = model_client or GeminiTextClient()

    # Returns an explanation for the current graph context.
    def explain_graph_context(self, context: dict[str, Any]) -> str:
        prompt = self._build_graph_explanation_prompt(context)
        try:
            explanation = self.model_client.generate_text(prompt, "graph explanation")
        except Exception:
            explanation = ""
        return explanation or self._build_deterministic_explanation(context)

    # Explains an agent tool result using the exact trace and graph data as grounding.
    def explain_tool_result(self, context: dict[str, Any]) -> str:
        prompt = self._build_tool_result_explanation_prompt(context)
        try:
            explanation = self.model_client.generate_text(prompt, "graph tool explanation")
        except Exception:
            explanation = ""
        return explanation or self._build_deterministic_explanation(context)

    # Builds the model prompt for explaining visible graph data.
    def _build_graph_explanation_prompt(self, context: dict[str, Any]) -> str:
        return "\n".join(
            [
                "You are helping explain dependency graph results to an operator.",
                "Keep the answer concise, factual, and easy to scan.",
                "Use short paragraphs or a short bullet list.",
                "If the provided data is sparse, explicitly say what is missing instead of inventing details.",
                "",
                f"Query mode: {context.get('queryMode') or 'unknown'}",
                f"Selected system: {context.get('selected') or 'none'}",
                f"Inspected element: {context.get('inspected') or 'none'}",
                f"Affected systems: {context.get('affected') or []}",
                f"Root causes: {context.get('rootCauses') or []}",
                f"Protocol filter: {context.get('protocolQuery') or 'none'}",
                f"Protocol edges: {context.get('protocolEdges') or []}",
                f"System type filter: {context.get('systemTypeQuery') or 'none'}",
                f"Typed systems: {context.get('typedSystems') or []}",
                "",
                "Explain what the current result means, what stands out, and what the operator should inspect next.",
                "In the explanation, group the systems according to their system types.",
            ]
        )

    # Builds a stricter prompt for chatbot explanations grounded in executed tools.
    def _build_tool_result_explanation_prompt(self, context: dict[str, Any]) -> str:
        return "\n".join(
            [
                "You are explaining a read-only graph tool result to an operator.",
                "Use only the provided tool trace and graph data.",
                "Do not say no results, no dependencies, or empty graph if graphData contains systems, nodes, edges, or affected/root-cause rows.",
                "Do not invent systems, protocols, owners, causes, severity, health status, or business impact.",
                "Write a polished operator-facing explanation with short sections.",
                "Use this structure when useful:",
                "- Impact Analysis Summary: <selected system>",
                "- Key Observations",
                "- Recommended Next Steps",
                "Recommended next steps may suggest what to inspect next, but must not claim logs, alerts, metrics, or root causes were found unless they appear in the provided data.",
                "Keep it concise and grounded. Prefer specific system IDs from the graph data.",
                "",
                f"User question: {context.get('question') or ''}",
                f"Query mode: {context.get('queryMode') or 'unknown'}",
                f"Selected system: {context.get('selected') or 'none'}",
                f"Affected systems: {context.get('affected') or []}",
                f"Root causes: {context.get('rootCauses') or []}",
                f"Protocol edges: {context.get('protocolEdges') or []}",
                f"Tool trace: {json.dumps(context.get('toolTrace') or [])}",
                f"Graph data: {json.dumps(context.get('graphData'))}",
            ]
        )

    # Creates a fallback explanation when model access is unavailable.
    def _build_deterministic_explanation(self, context: dict[str, Any]) -> str:
        query_mode = context.get("queryMode")
        selected = context.get("selected") or "the selected system"

        if query_mode == "impact-analysis":
            affected = context.get("affected") or []
            if not affected:
                return f"No downstream affected systems are currently shown for {selected}."
            return f"{selected} has {len(affected)} downstream affected system(s): {', '.join(affected)}."

        if query_mode == "root-cause-analysis":
            root_causes = context.get("rootCauses") or []
            if not root_causes:
                return f"No upstream root-cause candidates are currently shown for {selected}."
            names = ", ".join(item.get("systemId", "") for item in root_causes if item.get("systemId"))
            return f"{selected} has {len(root_causes)} possible root-cause candidate(s): {names}."

        if query_mode == "edges-by-protocol":
            edges = context.get("protocolEdges") or []
            protocol = context.get("protocolQuery") or "the selected protocol"
            return f"{len(edges)} edge(s) match {protocol}."

        if query_mode == "systems-by-type":
            systems = context.get("typedSystems") or []
            system_type = context.get("systemTypeQuery") or "the selected type"
            return f"{len(systems)} system(s) match {system_type}."

        return "The graph result is available, but there is not enough context to explain a specific query mode."
