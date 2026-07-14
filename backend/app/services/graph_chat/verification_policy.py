"""Service-layer logic for verification policy."""

from typing import Any

from .constants import LOW_RISK_GRAPH_TOOLS, VERIFICATION_KEYWORD_PATTERN


# Decides when graph answers need the extra verifier model call.
class GraphAnswerVerificationPolicy:
    # Returns True for graph answers with higher hallucination or ambiguity risk.
    """Encapsulates graph answer verification policy behavior."""
    def should_verify(self, question: str, agent_result: dict[str, Any]) -> bool:
        """Perform should verify."""
        if agent_result.get("status") in {"needs_clarification", "unsupported"}:
            return False

        tool_trace = agent_result.get("toolTrace") or []
        tool_names = [str(item.get("tool") or "").strip() for item in tool_trace if isinstance(item, dict)]
        if not tool_names:
            return False

        # Recalled memory is advisory, so validate its use together with the final
        # answer and authoritative graph evidence in one model call.
        if agent_result.get("memoryReferences"):
            return True
        if len(tool_names) > 1:
            return True
        if any(tool == "listRootCauses" for tool in tool_names):
            return True
        if self.has_ambiguous_resolution_signal(tool_trace, agent_result):
            return True

        answer_text = " ".join(
            [
                str(question or ""),
                str(agent_result.get("answer") or ""),
                str(agent_result.get("aiExplanation") or ""),
            ]
        )
        if VERIFICATION_KEYWORD_PATTERN.search(answer_text):
            return True

        return not all(tool in LOW_RISK_GRAPH_TOOLS for tool in tool_names)

    # Detects candidate ambiguity without verifying clarification-only responses.
    def has_ambiguous_resolution_signal(
        self,
        tool_trace: list[dict[str, Any]],
        agent_result: dict[str, Any],
    ) -> bool:
        """Perform has ambiguous resolution signal."""
        if len(agent_result.get("candidates") or []) > 1:
            return True

        for item in tool_trace:
            result = item.get("result") if isinstance(item, dict) else None
            if isinstance(result, dict) and result.get("status") == "ambiguous":
                return True
            if isinstance(result, dict) and len(result.get("candidates") or []) > 1:
                return True
        return False
