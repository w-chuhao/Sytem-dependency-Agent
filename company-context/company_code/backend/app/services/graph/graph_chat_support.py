"""Service-layer logic for graph chat support."""

import json
import re
from typing import Any

from ...core.config import get_settings
from ..ai_model import AITextClient
from ..shared.constants import GRAPH_ANSWER_VERIFIER_INSTRUCTIONS, PRODUCT_FALLBACK_INSTRUCTIONS


# Extracts the first complete JSON object from model output text.
def extract_json(text: str) -> Any:
    """Accept JSON wrapped in optional Markdown or surrounding model prose."""
    trimmed = str(text or "").strip()
    decoder = json.JSONDecoder()
    fenced_candidates = [
        match.group(1)
        for match in re.finditer(r"```(?:json)?\s*([\s\S]*?)```", trimmed, re.IGNORECASE)
    ]

    # Prefer an explicitly fenced response, then fall back to the full output.
    # The callers still validate the returned object against their own allowed
    # action schemas before any tool can run.
    for candidate in [*fenced_candidates, trimmed]:
        for start, character in enumerate(candidate):
            if character != "{":
                continue
            try:
                parsed, _ = decoder.raw_decode(candidate[start:])
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                return parsed

    raise json.JSONDecodeError("No JSON object found in model output.", trimmed, 0)


# Detects graph-chat questions that appear to request writes or destructive actions.
class DestructiveGraphRequestPolicy:
    # Returns the first destructive-operation warning found in a question.
    """Encapsulates destructive graph request policy behavior."""
    def detect(self, question: str) -> dict[str, Any] | None:
        """Perform detect."""
        normalized = str(question or "").lower()
        asks_for_delete = re.search(r"\b(delete|remove|drop|detach|erase)\b", normalized)
        graph_target = re.search(
            r"\b(node|nodes|system|systems|edge|edges|relationship|relationships|dependency|dependencies)\b",
            normalized,
        )
        if not asks_for_delete or not graph_target:
            return None
        return {
            "operation": "delete",
            "target": graph_target.group(1),
            "policy": "Delete operations are disabled in the chatbot. The chatbot may inspect the graph and explain supported workflows, but it cannot delete nodes, edges, relationships, dependencies, or systems.",
            "alternatives": [
                "Use the graph query tools to inspect the node first.",
                "Use CSV import only for controlled dependency upserts.",
                "Ask which systems, edges, or dependencies reference the item before making manual database changes.",
            ],
        }


# Creates compact summaries of graph tool results for prompts and responses.
class GraphToolResultSummarizer:
    # Summarizes a tool result according to intent-specific response needs.
    """Encapsulates graph tool result summarizer behavior."""
    def summarize(self, result: Any) -> Any:
        """Perform summarize."""
        if result is None:
            return None
        if isinstance(result, list):
            return {"kind": "array", "count": len(result), "sample": result[:10]}
        if isinstance(result, dict):
            if result.get("status") and isinstance(result.get("candidates"), list):
                return {
                    "status": result.get("status"),
                    "resolvedSystemId": result.get("resolvedSystemId"),
                    "candidates": result["candidates"][:5],
                }
            if isinstance(result.get("nodes"), list) and isinstance(result.get("edges"), list):
                return {
                    "kind": "graph",
                    "nodeCount": len(result["nodes"]),
                    "edgeCount": len(result["edges"]),
                    "nodeSample": result["nodes"][:10],
                    "edgeSample": result["edges"][:10],
                }
            if isinstance(result.get("rows"), list):
                if result.get("dataset"):
                    # Operational queries already have a bounded page. Preserve coverage,
                    # provenance and all returned rows for multi-tool comparisons.
                    return result
                return {
                    "columns": result.get("columns", []),
                    "rowCount": result.get("rowCount", len(result["rows"])),
                    "sampleRows": result["rows"][:10],
                }
            return result
        return result


# Builds bounded prompts for product fallback answers.
class GraphChatPromptBuilder:
    # Converts recent conversation turns into compact prompt context.
    """Encapsulates graph chat prompt builder behavior."""
    def serialize_history(self, history: list[dict[str, Any]]) -> str:
        """Perform serialize history."""
        if not history:
            return "[]"
        return json.dumps(
            [
                {
                    "role": turn.get("role"),
                    "message": turn.get("message"),
                    "answer": turn.get("answer"),
                    "intent": turn.get("intent"),
                    "params": turn.get("params"),
                }
                for turn in history
            ]
        )

    # Builds a non-tool prompt for product or capability questions.
    def build_product_fallback_prompt(
        self,
        question: str,
        history: list[dict[str, Any]],
        context: dict[str, Any],
    ) -> str:
        """Build product fallback prompt."""
        return "\n".join(
            [
                *PRODUCT_FALLBACK_INSTRUCTIONS,
                "",
                f"Recent conversation: {self.serialize_history(history)}",
                f"Current user question: {question}",
                f"Backend decision: {context.get('reason')}",
                f"Product policy: {context.get('policy')}",
                f"Safe alternatives: {json.dumps(context.get('alternatives') or [])}",
                "",
                "Return plain text only.",
            ]
        )


# Verifies model-written graph-chat answers against structured tool results.
class GraphChatAnswerVerifier:
    """Encapsulates graph chat answer verifier behavior."""
    def __init__(self, model_client: AITextClient | None = None, model: str | None = None):
        """Internal helper for initialize the instance."""
        settings = get_settings()
        self.model = model or settings.ai_verifier_model
        self.model_client = model_client or AITextClient(model=self.model)

    # Asks the verifier model to approve, revise, or mark an answer unverified.
    def verify(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Perform verify."""
        try:
            text = self.model_client.generate_text(
                self._build_prompt(input_data),
                "graph answer verification",
            )
            verification = self._normalize_verification(
                extract_json(text),
                input_data.get("answer", ""),
                input_data.get("aiExplanation", ""),
            )
            self._log_outcome(verification)
            return verification
        except Exception as error:
            verification = {
                "status": "unverified",
                "model": self.model,
                "issues": [str(error) or "Verifier failed."],
                "correctedAnswer": "",
                "correctedAiExplanation": "",
                "evidenceRequests": [],
                "confidence": 0,
                "originalAnswerChanged": False,
                "originalExplanationChanged": False,
            }
            self._log_outcome(verification)
            return verification

    # Applies verifier feedback to the graph-chat result payload.
    def apply_to_result(self, agent_result: dict[str, Any], verification: dict[str, Any]) -> dict[str, Any]:
        """Perform apply to result."""
        if verification.get("status") == "revised":
            result = {**agent_result, "verification": verification}
            if verification.get("correctedAnswer"):
                result["answer"] = verification["correctedAnswer"]
            if verification.get("correctedAiExplanation"):
                result["aiExplanation"] = verification["correctedAiExplanation"]
            return result
        return {**agent_result, "verification": verification}

    # Builds the verifier prompt from question, answer, and tool result data.
    def _build_prompt(self, input_data: dict[str, Any]) -> str:
        """Internal helper for build prompt."""
        return "\n".join(
            [
                *GRAPH_ANSWER_VERIFIER_INSTRUCTIONS,
                "",
                f"Question: {input_data.get('question')}",
                f"Draft answer: {input_data.get('answer')}",
                f"AI explanation: {input_data.get('aiExplanation') or ''}",
                f"Tool trace: {json.dumps(input_data.get('toolTrace') or [])}",
                f"Available tools (capabilities, not facts): {json.dumps(input_data.get('availableTools') or [])}",
                f"Successful evidence: {json.dumps(input_data.get('evidence') or [])}",
                f"Evidence sufficiency (coverage constraints, not facts): {json.dumps(input_data.get('evidenceSufficiency') or {})}",
                f"Graph data: {json.dumps(input_data.get('graphData'))}",
                f"Recalled memory (historical evidence only): {json.dumps(input_data.get('memoryReferences') or [])}",
            ]
        )

    # Normalizes verifier model output into a stable verification object.
    def _normalize_verification(
        self,
        parsed: Any,
        fallback_answer: str,
        fallback_explanation: str = "",
    ) -> dict[str, Any]:
        """Internal helper for normalize verification."""
        status = parsed.get("status") if isinstance(parsed, dict) else None
        if status not in {"approved", "revised", "needs_more_evidence", "unverified"}:
            status = "unverified"

        corrected_answer = str(parsed.get("correctedAnswer") or "").strip() if isinstance(parsed, dict) else ""
        corrected_explanation = str(parsed.get("correctedAiExplanation") or "").strip() if isinstance(parsed, dict) else ""
        if status == "revised" and not corrected_answer and not corrected_explanation:
            status = "unverified"

        issues = parsed.get("issues") if isinstance(parsed, dict) else []
        normalized_issues = [str(issue).strip() for issue in issues if str(issue).strip()] if isinstance(issues, list) else []
        evidence_requests = parsed.get("evidenceRequests") if isinstance(parsed, dict) else []
        normalized_requests = (
            [str(item).strip() for item in evidence_requests if str(item).strip()]
            if isinstance(evidence_requests, list)
            else []
        )
        if status == "needs_more_evidence" and not normalized_requests:
            status = "unverified"
        try:
            confidence = float(parsed.get("confidence", 0)) if isinstance(parsed, dict) else 0
        except (TypeError, ValueError):
            confidence = 0

        return {
            "status": status,
            "model": self.model,
            "issues": normalized_issues[:5],
            "correctedAnswer": corrected_answer,
            "correctedAiExplanation": corrected_explanation,
            "evidenceRequests": normalized_requests[:5],
            "confidence": max(0, min(1, confidence)),
            "originalAnswerChanged": bool(status == "revised" and corrected_answer and corrected_answer != fallback_answer),
            "originalExplanationChanged": bool(
                status == "revised"
                and corrected_explanation
                and corrected_explanation != fallback_explanation
            ),
        }

    # Logs verifier status for operational visibility.
    def _log_outcome(self, verification: dict[str, Any]) -> None:
        """Internal helper for log outcome."""
        print(
            "[Verifier] "
            f"status={verification.get('status')} "
            f"model={verification.get('model')} "
            f"issues={len(verification.get('issues') or [])} "
            f"changed={verification.get('originalAnswerChanged')} "
            f"explanation_changed={verification.get('originalExplanationChanged')} "
            f"confidence={verification.get('confidence')}"
        )


GraphAnswerVerifier = GraphChatAnswerVerifier
