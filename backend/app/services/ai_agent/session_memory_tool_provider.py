from typing import Any, override

from .context import AgentRunContext, get_current_run_context
from .schemas import ProposeSessionMemoryUpdateArgs
from .tool_providers import ToolProvider


# Exposes advisory session-memory proposal tools. These tools do not persist.
class SessionMemoryToolProvider(ToolProvider):
    @override
    def build_tools(self, context: AgentRunContext | None = None) -> list[Any]:
        try:
            from langchain_core.tools import StructuredTool
        except ImportError as error:
            raise RuntimeError("langchain is not installed.") from error

        def get_context() -> AgentRunContext:
            current = context or get_current_run_context()
            if current is None:
                raise RuntimeError("Investigation agent tool context is not available.")
            return current

        def propose_session_memory_update(
            memoryType: str,
            conversationType: str = "unsupported",
            text: str = "",
            confidence: float = 0.0,
            entities: dict[str, Any] | None = None,
            reason: str = "",
        ) -> dict[str, Any]:
            current = get_context()
            proposal = {
                "conversationType": str(conversationType or "unsupported").strip(),
                "memoryType": str(memoryType or "none").strip(),
                "text": str(text or "").strip(),
                "confidence": float(confidence or 0.0),
                "entities": entities or {},
                "reason": str(reason or "").strip(),
            }
            current.memory_proposals.append(proposal)
            return {"status": "proposed", "proposal": proposal}

        return [
            StructuredTool.from_function(
                propose_session_memory_update,
                name="proposeSessionMemoryUpdate",
                description=(
                    "Propose a compact same-session memory update. This is advisory only: "
                    "it does not persist or mutate session state."
                ),
                args_schema=ProposeSessionMemoryUpdateArgs,
            )
        ]
