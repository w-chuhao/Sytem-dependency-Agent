from typing import Any, override

from ..run_context import AgentRunContext
from .tool_provider_base import ToolProvider, make_structured_tool, require_run_context
from .memory_schemas import ProposeSessionMemoryUpdateArgs


# Exposes advisory short-term/session-memory proposal tools. These tools do not persist.
class ShortTermMemoryToolProvider(ToolProvider):
    @override
    def build_tools(self, context: AgentRunContext | None = None) -> list[Any]:
        def get_context() -> AgentRunContext:
            return require_run_context(context)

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
            make_structured_tool(
                propose_session_memory_update,
                name="proposeSessionMemoryUpdate",
                description=(
                    "Propose a compact same-session memory update. This is advisory only: "
                    "it does not persist or mutate session state."
                ),
                args_schema=ProposeSessionMemoryUpdateArgs,
            )
        ]


SessionMemoryToolProvider = ShortTermMemoryToolProvider
