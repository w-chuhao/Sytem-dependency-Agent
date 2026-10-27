"""OpenAI-compatible AI text, embedding, and graph explanation clients."""

import json
import time
from typing import Any

from openai import OpenAI

from ...core.config import get_settings
from ..shared.constants import GRAPH_CONTEXT_FIELDS, GRAPH_EXPLANATION_INSTRUCTIONS, GRAPH_EXPLANATION_TASK_INSTRUCTIONS, TOOL_RESULT_EXPLANATION_INSTRUCTIONS

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class _AIClientBase:
    """Shared OpenAI-compatible client and provider-error handling."""

    def __init__(
        self,
        model: str,
        max_retries: int,
        retry_delay_seconds: float,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        configuration_prefix: str = "AI_MODEL",
    ):
        self.settings = get_settings()
        self.model = model
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds
        self.api_key = self.settings.ai_model_api_key if api_key is None else api_key
        self.base_url = self.settings.ai_model_base_url if base_url is None else base_url
        self.configuration_prefix = configuration_prefix
        self._client: OpenAI | None = None

    def _get_client(self) -> OpenAI:
        if self._client is None:
            if not self.api_key:
                raise RuntimeError(f"{self.configuration_prefix}_API_KEY is not configured.")
            if not self.base_url:
                raise RuntimeError(f"{self.configuration_prefix}_BASE_URL is not configured.")
            self._client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
                timeout=self.settings.ai_request_timeout_seconds,
            )
        return self._client

    def _get_error_status(self, error: Exception) -> int | None:
        candidates = [getattr(error, "status", None), getattr(error, "status_code", None), getattr(error, "code", None), getattr(getattr(error, "response", None), "status_code", None), getattr(getattr(error, "response", None), "status", None)]
        for candidate in candidates:
            try:
                status = int(candidate)
            except (TypeError, ValueError):
                continue
            if 400 <= status <= 599:
                return status
        return None

    def _normalize_error(self, error: Exception) -> RuntimeError:
        status = self._get_error_status(error)
        if status in {401, 403}:
            return RuntimeError("The AI provider rejected the API key or model configuration.")
        if status == 404:
            return RuntimeError(f"The AI provider could not find model '{self.model}' or the configured endpoint.")
        if status == 429:
            return RuntimeError("The AI provider rate limit was reached. Retry in a moment.")
        if status in {500, 502, 503, 504}:
            return RuntimeError("The AI provider is temporarily unavailable. Retry in a moment.")
        return RuntimeError(str(error) or "AI provider request failed.")


class AIAgentClient(_AIClientBase):
    """OpenAI-compatible client dedicated to tool selection and draft creation."""

    def __init__(self, max_retries: int = 2, retry_delay_seconds: float = 0.5):
        settings = get_settings()
        super().__init__(
            settings.ai_agent,
            max_retries,
            retry_delay_seconds,
            api_key=settings.ai_agent_api_key,
            base_url=settings.ai_agent_base_url,
            configuration_prefix="AI_AGENT",
        )

    def generate_text(self, prompt: str, purpose: str = "AI agent orchestration") -> str:
        """Return one JSON tool action or evidence-grounded answer draft."""
        if not self.model:
            raise RuntimeError("AI_AGENT is not configured.")
        for attempt in range(self.max_retries + 1):
            try:
                print(f"[AI_AGENT] {purpose} using {self.model}")
                client = self._get_client()
                response = client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "Return exactly one complete JSON object matching the response "
                                "contract requested in the prompt. Do not include Markdown fences "
                                "or text outside the JSON object."
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0,
                    response_format={"type": "json_object"},
                )
                if not response.choices:
                    raise RuntimeError("The AI agent returned no response choices.")
                content = str(response.choices[0].message.content or "").strip()
                if not content:
                    raise RuntimeError("The AI agent returned no response content.")
                finish_reason = getattr(response.choices[0], "finish_reason", None)
                print(
                    f"[AI_AGENT] response metadata: purpose={purpose} "
                    f"finish_reason={finish_reason} content_chars={len(content)} json_mode=True"
                )
                return content
            except Exception as error:
                status = self._get_error_status(error)
                print(
                    f"[AI_AGENT] request failed: purpose={purpose} attempt={attempt + 1} "
                    f"error_type={type(error).__name__} http_status={status} json_mode=True"
                )
                if status not in RETRYABLE_STATUS_CODES or attempt >= self.max_retries:
                    raise self._normalize_error(error) from error
                time.sleep(self.retry_delay_seconds * (2 ** attempt))
        raise RuntimeError("AI agent request failed after retries.")


class AITextClient(_AIClientBase):
    """Text-generation client for main-agent and verifier models."""

    def __init__(self, model: str | None = None, max_retries: int = 2, retry_delay_seconds: float = 0.5, max_output_tokens: int | None = None, *, log_requests: bool = True):
        settings = get_settings()
        selected_model = model or settings.ai_model_name
        super().__init__(selected_model, max_retries, retry_delay_seconds)
        self.log_requests = log_requests
        self.max_output_tokens = max_output_tokens if max_output_tokens is not None else (settings.ai_verifier_max_output_tokens if selected_model == settings.ai_verifier_model else settings.ai_model_max_output_tokens)

    def generate_text(
        self,
        prompt: str,
        purpose: str = "generation",
        max_output_tokens: int | None = None,
    ) -> str:
        """Generate text, requesting JSON for structured workflow stages."""
        client = self._get_client()
        structured_call = (
            purpose == "graph intent classification"
            or purpose.startswith("investigation agent step ")
            or purpose.startswith("graph answer reasoning pass ")
            or purpose in {
            "evidence document section classification",
            "evidence memory draft notes",
            "evidence memory draft synthesis",
            "graph answer verification",
            "evidence retrieval relevance evaluation",
            }
        )
        messages: list[dict[str, str]] = [{"role": "user", "content": prompt}]
        request_options: dict[str, Any] = {}
        if structured_call:
            request_options["response_format"] = {"type": "json_object"}
            messages.insert(0, {"role": "system", "content": "Return exactly one complete JSON object matching the response contract requested in the prompt. Do not include Markdown fences or text outside the JSON object. Escape quotes and newlines inside JSON strings."})
        for attempt in range(self.max_retries + 1):
            try:
                output_limit = max_output_tokens if max_output_tokens is not None else self.max_output_tokens
                if self.log_requests:
                    print(f"[AI] {purpose} using {self.model} with max_output_tokens={output_limit} json_mode={structured_call}")
                response = client.chat.completions.create(model=self.model, messages=messages, temperature=0, max_tokens=output_limit, **request_options)
                if not response.choices:
                    raise RuntimeError("The AI provider returned no response choices.")
                choice = response.choices[0]
                content = str(choice.message.content or "").strip()
                finish_reason = choice.finish_reason
                if self.log_requests:
                    print(f"[AI] response metadata: purpose={purpose} finish_reason={finish_reason} content_chars={len(content)} json_mode={structured_call}")
                if finish_reason == "length":
                    raise RuntimeError("The AI response reached the output-token limit and may be incomplete. finish_reason=length.")
                if not content:
                    raise RuntimeError(f"The AI model returned no final response content. finish_reason={finish_reason!r}. Check the provider response and reasoning-mode configuration.")
                return content
            except Exception as error:
                status = self._get_error_status(error)
                if self.log_requests:
                    print(f"[AI] request failed: purpose={purpose} attempt={attempt + 1} error_type={type(error).__name__} http_status={status} json_mode={structured_call}")
                if status not in RETRYABLE_STATUS_CODES or attempt >= self.max_retries:
                    raise self._normalize_error(error) from error
                time.sleep(self.retry_delay_seconds * (2 ** attempt))
        raise RuntimeError("AI text request failed after retries.")


class AIEmbeddingClient(_AIClientBase):
    """Embedding client for the configured company embedding model."""

    def __init__(self, model: str | None = None, dimensions: int | None = None, max_retries: int = 2, retry_delay_seconds: float = 0.5):
        settings = get_settings()
        super().__init__(model or settings.ai_embedding_model, max_retries, retry_delay_seconds)
        self.dimensions = dimensions if dimensions is not None else settings.ai_embedding_dimensions

    def embed_text(self, text: str, purpose: str = "embedding") -> list[float]:
        normalized = " ".join(str(text or "").split())
        if not normalized:
            return []
        client = self._get_client()
        for attempt in range(self.max_retries + 1):
            try:
                print(f"[AI] {purpose} using {self.model}")
                response = client.embeddings.create(model=self.model, input=normalized)
                embedding = [float(value) for value in response.data[0].embedding]
                if self.dimensions and len(embedding) != self.dimensions:
                    raise RuntimeError(f"Embedding model returned {len(embedding)} dimensions, but AI_EMBEDDING_DIMENSIONS is {self.dimensions}.")
                return embedding
            except Exception as error:
                status = self._get_error_status(error)
                if status not in RETRYABLE_STATUS_CODES or attempt >= self.max_retries:
                    raise self._normalize_error(error) from error
                time.sleep(self.retry_delay_seconds * (2 ** attempt))
        raise RuntimeError("AI embedding request failed after retries.")


class GraphExplanationService:
    """Create model-generated or deterministic graph explanations."""

    def __init__(self, model_client: AITextClient | None = None):
        self.model_client = model_client or AITextClient()

    def explain_graph_context(self, context: dict[str, Any]) -> str:
        try:
            explanation = self.model_client.generate_text(self._build_graph_explanation_prompt(context), "graph explanation")
        except Exception:
            explanation = ""
        return explanation or self._build_deterministic_explanation(context)

    def explain_tool_result(self, context: dict[str, Any]) -> str:
        try:
            explanation = self.model_client.generate_text(self._build_tool_result_explanation_prompt(context), "graph tool explanation")
        except Exception:
            explanation = ""
        return explanation or self._build_deterministic_explanation(context)

    def _build_graph_explanation_prompt(self, context: dict[str, Any]) -> str:
        lines = [f"{label}: {context.get(key) or fallback}" for label, key, fallback in GRAPH_CONTEXT_FIELDS]
        return "\n".join([*GRAPH_EXPLANATION_INSTRUCTIONS, "", *lines, "", *GRAPH_EXPLANATION_TASK_INSTRUCTIONS])

    def _build_tool_result_explanation_prompt(self, context: dict[str, Any]) -> str:
        return "\n".join([*TOOL_RESULT_EXPLANATION_INSTRUCTIONS, "", f"User question: {context.get('question') or ''}", f"Query mode: {context.get('queryMode') or 'unknown'}", f"Selected system: {context.get('selected') or 'none'}", f"Affected systems: {context.get('affected') or []}", f"Root causes: {context.get('rootCauses') or []}", f"Protocol edges: {context.get('protocolEdges') or []}", f"Recalled long-term memory: {json.dumps(context.get('memoryReferences') or [])}", f"Tool trace: {json.dumps(context.get('toolTrace') or [])}", f"Graph data: {json.dumps(context.get('graphData'))}"])

    def _build_deterministic_explanation(self, context: dict[str, Any]) -> str:
        query_mode = context.get("queryMode")
        selected = context.get("selected") or "the selected system"
        if query_mode == "impact-analysis":
            affected = context.get("affected") or []
            text = f"No downstream affected systems are currently shown for {selected}." if not affected else f"{selected} has {len(affected)} downstream affected system(s): {', '.join(affected)}."
            return self._append_memory_context(text, context)
        if query_mode == "root-cause-analysis":
            root_causes = context.get("rootCauses") or []
            text = f"No upstream root-cause candidates are currently shown for {selected}." if not root_causes else f"{selected} has {len(root_causes)} possible root-cause candidate(s): {', '.join(item.get('systemId', '') for item in root_causes if item.get('systemId'))}."
            return self._append_memory_context(text, context)
        if query_mode == "edges-by-protocol":
            return f"{len(context.get('protocolEdges') or [])} edge(s) match {context.get('protocolQuery') or 'the selected protocol'}."
        if query_mode == "systems-by-type":
            return f"{len(context.get('typedSystems') or [])} system(s) match {context.get('systemTypeQuery') or 'the selected type'}."
        return "The graph result is available, but there is not enough context to explain a specific query mode."

    def _append_memory_context(self, text: str, context: dict[str, Any]) -> str:
        titles = [str(item.get("title") or "").strip() for item in context.get("memoryReferences") or [] if isinstance(item, dict) and str(item.get("title") or "").strip()]
        return text if not titles else f"{text} Recalled long-term memory adds advisory context: {', '.join(titles[:3])}."
