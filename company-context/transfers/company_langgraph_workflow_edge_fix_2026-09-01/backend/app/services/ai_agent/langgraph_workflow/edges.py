"""LangGraph workflow edge handlers."""

from ..constants import AGENT_MAX_STEPS
from ..workflow_state import AgentState


class LangGraphWorkflowEdgeMixin:
    """Transition helpers for the compiled LangGraph workflow."""

    def _should_start_with_evidence(self, state: AgentState) -> str:
        """Start operational-document questions with the knowledge base."""
        return "tools" if state.get("status") == "tool_call" else "agent"

    # Decides the next LangGraph edge after the agent response.
    def _should_continue_after_agent(self, state: AgentState) -> str:
        """Internal helper for should continue after agent."""
        status = state.get("status")
        if status == "tool_call":
            return "tools"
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
        return "agent"
