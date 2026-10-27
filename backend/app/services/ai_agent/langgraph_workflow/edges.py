"""LangGraph workflow edge handlers."""

from ..constants import AGENT_MAX_STEPS
from ..workflow_state import AgentState


class LangGraphWorkflowEdgeMixin:
    """Transition helpers for the compiled LangGraph workflow."""

    def _should_start_with_evidence(self, state: AgentState) -> str:
        """Execute backend-required knowledge search before the agent's first choice."""
        return "tools" if state.get("status") == "tool_call" else "ai_agent"

    # Decides the next LangGraph edge after the agent response.
    def _should_continue_after_ai_agent(self, state: AgentState) -> str:
        """Route an AI agent action to tools, reasoning, or a safe terminal state."""
        status = state.get("status")
        if status == "tool_call":
            return "tools"
        if status == "answer_draft":
            return "reasoning"
        if status == "final_answer":
            return "finalize"
        return "unsupported"

    # Decides whether to loop back to the agent after one tool call.
    def _should_continue_after_tools(self, state: AgentState) -> str:
        """Internal helper for should continue after tools."""
        if state.get("status") == "unsupported":
            return "unsupported"
        if state.get("status") == "final_answer":
            return "finalize"
        if int(state.get("stepCount") or 0) >= int(state.get("maxSteps") or AGENT_MAX_STEPS):
            return "unsupported"
        return "ai_agent"

    def _should_continue_after_reasoning(self, state: AgentState) -> str:
        """Verify normal answers while allowing backend terminal statuses to finish."""
        if state.get("status") != "final_answer":
            return "unsupported"
        final_answer = state.get("finalAnswer") or {}
        return "verifier" if final_answer.get("status") == "ok" else "finalize"

    def _should_continue_after_verifier(self, state: AgentState) -> str:
        """Regather requested evidence within bounds or finish the verified response."""
        status = (state.get("verification") or {}).get("status")
        if status in {"approved", "revised"}:
            return "finalize"
        if status == "needs_more_evidence":
            if int(state.get("stepCount") or 0) >= int(state.get("maxSteps") or AGENT_MAX_STEPS):
                return "unsupported"
            if int(state.get("reviewCount") or 0) >= int(state.get("maxReviewCycles") or 0):
                return "unsupported"
            return "ai_agent"
        return "unsupported"
