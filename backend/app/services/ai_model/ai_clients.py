"""Provider-neutral service boundaries for text and embedding models."""

import time
import json
from typing import Any

from ...core.config import get_settings
from ..shared.constants import (
    GRAPH_CONTEXT_FIELDS,
    GRAPH_EXPLANATION_INSTRUCTIONS,
    GRAPH_EXPLANATION_TASK_INSTRUCTIONS,
    TOOL_RESULT_EXPLANATION_INSTRUCTIONS,
)

RETRYABLE_STATUS_CODES = {429, 500, 503}


# Calls the separately configured tool-orchestration model through an OpenAI-compatible API.
class AIAgentClient:
    """Encapsulate provider-neutral AI agent calls and configuration."""

    def __init__(self, max_retries: int = 2, retry_delay_seconds: float = 0.5):
        self.settings = get_settings()
        self.model = self.settings.ai_agent
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds
        self._client = None

    def generate_text(self, prompt: str, purpose: str = "AI agent orchestration") -> str:
        """Return one structured AI agent action or evidence-grounded draft."""
        if not self.settings.ai_agent_api_key:
            raise RuntimeError("AI_AGENT_API_KEY is not configured.")
        if not self.settings.ai_agent_base_url:
            raise RuntimeError("AI_AGENT_BASE_URL is not configured.")
        if not self.model:
            raise RuntimeError("AI_AGENT is not configured.")

        for attempt in range(self.max_retries + 1):
            try:
                print(f"[AI_AGENT] {purpose} using {self.model}")
                client = self._get_client()
                response = client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    response_format={"type": "json_object"},
                )
                choices = getattr(response, "choices", None) or []
                message = getattr(choices[0], "message", None) if choices else None
                content = str(getattr(message, "content", "") or "").strip()
                if not content:
                    raise RuntimeError("The AI agent returned no response content.")
                finish_reason = getattr(choices[0], "finish_reason", None) if choices else None
                print(
                    f"[AI_AGENT] response metadata: purpose={purpose} "
                    f"finish_reason={finish_reason} content_chars={len(content)} json_mode=True"
                )
                return content
            except Exception as error:
                status = AITextClient()._get_error_status(error)
                print(
                    f"[AI_AGENT] request failed: purpose={purpose} attempt={attempt + 1} "
                    f"error_type={type(error).__name__} http_status={status} json_mode=True"
                )
                if status not in RETRYABLE_STATUS_CODES or attempt >= self.max_retries:
                    raise AITextClient()._normalize_error(error) from error
                time.sleep(self.retry_delay_seconds * (2 ** attempt))

        raise RuntimeError("AI agent request failed after retries.")

    def _get_client(self):
        """Create and reuse the OpenAI-compatible client."""
        if self._client is not None:
            return self._client
        try:
            from openai import OpenAI
        except ImportError as error:
            raise RuntimeError("openai is not installed.") from error
        self._client = OpenAI(
            api_key=self.settings.ai_agent_api_key,
            base_url=self.settings.ai_agent_base_url,
        )
        return self._client


# Wraps calls to the configured text generation API.
class AITextClient:
    """Encapsulates configured text-model client behavior."""
    def __init__(
        self,
        model: str | None = None,
        max_retries: int = 2,
        retry_delay_seconds: float = 0.5,
        *,
        log_requests: bool = True,
    ):
        """Internal helper for initialize the instance."""
        self.settings = get_settings()
        self.model = model or self.settings.ai_model_name
        self.log_requests = log_requests
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds
        self._client = None

    # Sends a prompt to the configured model and returns the generated text.
    def generate_text(
        self,
        prompt: str,
        purpose: str = "generation",
        max_output_tokens: int | None = None,
    ) -> str:
        """Generate text, requesting JSON only for workflows with a JSON response contract."""
        if not self.settings.ai_model_api_key:
            raise RuntimeError("AI_MODEL_API_KEY is not configured.")

        client = self._get_client()

        for attempt in range(self.max_retries + 1):
            try:
                structured_call = purpose in {
                    "evidence document section classification",
                    "evidence memory draft notes",
                    "evidence memory draft synthesis",
                    "graph answer verification",
                    "evidence retrieval relevance evaluation",
                } or purpose.startswith("graph answer reasoning pass ")
                request = {"model": self.model, "contents": prompt}
                config = self._text_generation_config(max_output_tokens, structured_call)
                if config is not None:
                    if purpose == "evidence retrieval relevance evaluation":
                        config.temperature = 0
                    request["config"] = config
                if self.log_requests:
                    print(f"[AI] {purpose} using {self.model} with max_output_tokens={max_output_tokens} json_mode={structured_call}")
                response = client.models.generate_content(**request)
                content = str(getattr(response, "text", "") or "").strip()
                if not content:
                    raise RuntimeError("The AI model returned no final response content.")
                return content
            except Exception as error:
                status = self._get_error_status(error)
                if status not in RETRYABLE_STATUS_CODES or attempt >= self.max_retries:
                    raise self._normalize_error(error) from error
                time.sleep(self.retry_delay_seconds * (2 ** attempt))

        raise RuntimeError("AI model request failed after retries.")

    def _text_generation_config(self, max_output_tokens: int | None, structured_call: bool) -> Any | None:
        """Create optional SDK configuration without affecting ordinary text-generation calls."""
        if max_output_tokens is None and not structured_call:
            return None
        try:
            from google.genai import types
        except ImportError:
            return None
        options: dict[str, Any] = {}
        if max_output_tokens is not None:
            options["max_output_tokens"] = max_output_tokens
        if structured_call:
            options["response_mime_type"] = "application/json"
        return types.GenerateContentConfig(**options)

    # Lazily creates the SDK client once so repeated model calls can reuse connections.
    def _get_client(self):
        """Internal helper for get client."""
        if self._client is not None:
            return self._client

        try:
            from google import genai
        except ImportError:
            raise RuntimeError("google-genai is not installed.")

        self._client = genai.Client(api_key=self.settings.ai_model_api_key)
        return self._client

    # Extracts an HTTP-like status from provider SDK exceptions.
    def _get_error_status(self, error: Exception) -> int | None:
        """Internal helper for get error status."""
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

    # Converts provider SDK exceptions into concise runtime errors.
    def _normalize_error(self, error: Exception) -> RuntimeError:
        """Internal helper for normalize error."""
        status = self._get_error_status(error)
        if status in {401, 403}:
            return RuntimeError("AI model provider rejected the API key or project configuration.")
        if status == 429:
            return RuntimeError("AI model rate limit reached. Retry in a moment.")
        if status in {500, 503}:
            return RuntimeError("AI model provider is temporarily unavailable. Retry in a moment.")
        return RuntimeError(str(error) or "AI model request failed.")


# Wraps embedding calls behind the same provider boundary as text generation.
class AIEmbeddingClient:
    """Encapsulates configured embedding-model client behavior."""
    def __init__(
        self,
        model: str | None = None,
        dimensions: int | None = None,
        max_retries: int = 2,
        retry_delay_seconds: float = 0.5,
    ):
        """Internal helper for initialize the instance."""
        self.settings = get_settings()
        self.model = model or self.settings.ai_embedding_model
        self.dimensions = dimensions or self.settings.ai_embedding_dimensions
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds
        self._client = None

    # Sends text to the configured embedding model and returns one vector.
    def embed_text(self, text: str, purpose: str = "embedding") -> list[float]:
        """Perform embed text."""
        normalized = " ".join(str(text or "").split())
        if not normalized:
            return []
        if not self.settings.ai_model_api_key:
            raise RuntimeError("AI_MODEL_API_KEY is not configured.")

        client = self._get_client()
        for attempt in range(self.max_retries + 1):
            try:
                print(f"[AI] {purpose} using {self.model}")
                kwargs = {
                    "model": self.model,
                    "contents": normalized,
                }
                embedding_config = self._build_embedding_config()
                if embedding_config is not None:
                    kwargs["config"] = embedding_config
                response = client.models.embed_content(**kwargs)
                embedding = self._extract_embedding(response)
                self._validate_embedding_dimensions(embedding)
                return embedding
            except Exception as error:
                status = self._get_error_status(error)
                if status not in RETRYABLE_STATUS_CODES or attempt >= self.max_retries:
                    raise self._normalize_error(error) from error
                time.sleep(self.retry_delay_seconds * (2 ** attempt))

        raise RuntimeError("AI embedding request failed after retries.")

    def _get_client(self):
        """Internal helper for get client."""
        if self._client is not None:
            return self._client

        try:
            from google import genai
        except ImportError:
            raise RuntimeError("google-genai is not installed.")

        self._client = genai.Client(api_key=self.settings.ai_model_api_key)
        return self._client

    def _build_embedding_config(self) -> Any | None:
        """Internal helper for build embedding config."""
        if not self.dimensions:
            return None
        try:
            from google.genai import types
        except ImportError:
            return None

        return types.EmbedContentConfig(output_dimensionality=self.dimensions)

    def _extract_embedding(self, response: Any) -> list[float]:
        """Internal helper for extract embedding."""
        candidates = [
            getattr(response, "embedding", None),
            getattr(response, "embeddings", None),
        ]
        for candidate in candidates:
            values = self._coerce_embedding(candidate)
            if values:
                return values
        raise RuntimeError("AI embedding response did not include a vector.")

    def _coerce_embedding(self, value: Any) -> list[float]:
        """Internal helper for coerce embedding."""
        if value is None:
            return []
        if isinstance(value, list) and value:
            if all(isinstance(item, (int, float)) for item in value):
                return [float(item) for item in value]
            return self._coerce_embedding(value[0])
        nested = getattr(value, "values", None) or getattr(value, "embedding", None)
        if nested is not None:
            return self._coerce_embedding(nested)
        return []

    def _validate_embedding_dimensions(self, embedding: list[float]) -> None:
        """Internal helper for validate embedding dimensions."""
        if self.dimensions and len(embedding) != self.dimensions:
            raise RuntimeError(
                f"AI embedding returned {len(embedding)} dimensions, "
                f"but AI_EMBEDDING_DIMENSIONS is {self.dimensions}."
            )

    def _get_error_status(self, error: Exception) -> int | None:
        """Internal helper for get error status."""
        return AITextClient()._get_error_status(error)

    def _normalize_error(self, error: Exception) -> RuntimeError:
        """Internal helper for normalize error."""
        return AITextClient()._normalize_error(error)


# Creates deterministic or model-generated explanations for visible graph state.
class GraphExplanationService:
    """Encapsulates graph explanation service behavior."""
    def __init__(self, model_client: AITextClient | None = None):
        """Internal helper for initialize the instance."""
        self.model_client = model_client or AITextClient()

    # Returns an explanation for the current graph context.
    def explain_graph_context(self, context: dict[str, Any]) -> str:
        """Perform explain graph context."""
        prompt = self._build_graph_explanation_prompt(context)
        try:
            explanation = self.model_client.generate_text(prompt, "graph explanation")
        except Exception:
            explanation = ""
        return explanation or self._build_deterministic_explanation(context)

    # Explains an agent tool result using the exact trace and graph data as grounding.
    def explain_tool_result(self, context: dict[str, Any]) -> str:
        """Perform explain tool result."""
        prompt = self._build_tool_result_explanation_prompt(context)
        try:
            explanation = self.model_client.generate_text(prompt, "graph tool explanation")
        except Exception:
            explanation = ""
        return explanation or self._build_deterministic_explanation(context)

    # Builds the model prompt for explaining visible graph data.
    def _build_graph_explanation_prompt(self, context: dict[str, Any]) -> str:
        """Internal helper for build graph explanation prompt."""
        context_lines = [
            f"{label}: {context.get(key) or fallback}"
            for label, key, fallback in GRAPH_CONTEXT_FIELDS
        ]
        return "\n".join(
            [
                *GRAPH_EXPLANATION_INSTRUCTIONS,
                "",
                *context_lines,
                "",
                *GRAPH_EXPLANATION_TASK_INSTRUCTIONS,
            ]
        )

    # Builds a stricter prompt for chatbot explanations grounded in executed tools.
    def _build_tool_result_explanation_prompt(self, context: dict[str, Any]) -> str:
        """Internal helper for build tool result explanation prompt."""
        return "\n".join(
            [
                *TOOL_RESULT_EXPLANATION_INSTRUCTIONS,
                "",
                f"User question: {context.get('question') or ''}",
                f"Query mode: {context.get('queryMode') or 'unknown'}",
                f"Selected system: {context.get('selected') or 'none'}",
                f"Affected systems: {context.get('affected') or []}",
                f"Root causes: {context.get('rootCauses') or []}",
                f"Protocol edges: {context.get('protocolEdges') or []}",
                f"Recalled long-term memory: {json.dumps(context.get('memoryReferences') or [])}",
                f"Tool trace: {json.dumps(context.get('toolTrace') or [])}",
                f"Graph data: {json.dumps(context.get('graphData'))}",
            ]
        )

    # Creates a fallback explanation when model access is unavailable.
    def _build_deterministic_explanation(self, context: dict[str, Any]) -> str:
        """Internal helper for build deterministic explanation."""
        query_mode = context.get("queryMode")
        selected = context.get("selected") or "the selected system"

        if query_mode == "impact-analysis":
            affected = context.get("affected") or []
            if not affected:
                return self._append_memory_context(
                    f"No downstream affected systems are currently shown for {selected}.",
                    context,
                )
            return self._append_memory_context(
                f"{selected} has {len(affected)} downstream affected system(s): {', '.join(affected)}.",
                context,
            )

        if query_mode == "root-cause-analysis":
            root_causes = context.get("rootCauses") or []
            if not root_causes:
                return self._append_memory_context(
                    f"No upstream root-cause candidates are currently shown for {selected}.",
                    context,
                )
            names = ", ".join(item.get("systemId", "") for item in root_causes if item.get("systemId"))
            return self._append_memory_context(
                f"{selected} has {len(root_causes)} possible root-cause candidate(s): {names}.",
                context,
            )

        if query_mode == "edges-by-protocol":
            edges = context.get("protocolEdges") or []
            protocol = context.get("protocolQuery") or "the selected protocol"
            return f"{len(edges)} edge(s) match {protocol}."

        if query_mode == "systems-by-type":
            systems = context.get("typedSystems") or []
            system_type = context.get("systemTypeQuery") or "the selected type"
            return f"{len(systems)} system(s) match {system_type}."

        return "The graph result is available, but there is not enough context to explain a specific query mode."

    def _append_memory_context(self, text: str, context: dict[str, Any]) -> str:
        """Internal helper for append memory context."""
        memories = context.get("memoryReferences") or []
        titles = [
            str(item.get("title") or "").strip()
            for item in memories
            if isinstance(item, dict) and str(item.get("title") or "").strip()
        ]
        if not titles:
            return text
        return f"{text} Recalled long-term memory adds advisory context: {', '.join(titles[:3])}."
