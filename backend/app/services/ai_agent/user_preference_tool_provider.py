from typing import Any, override

from .context import AgentRunContext, get_current_run_context
from .schemas import SaveUserPreferenceArgs
from .tool_providers import ToolProvider


# Exposes approved user-profile memory operations as LangChain tools.
class UserPreferenceToolProvider(ToolProvider):
    # Builds recall/save tools while keeping writes tied to the current run context.
    @override
    def build_tools(self, context: AgentRunContext | None = None) -> list[Any]:
        try:
            from langchain_core.tools import StructuredTool
        except ImportError as error:
            raise RuntimeError("langchain is not installed.") from error

        def make_tool(function: Any, name: str, description: str, args_schema: Any = None) -> Any:
            kwargs = {
                "name": name,
                "description": description,
            }
            if args_schema is not None:
                kwargs["args_schema"] = args_schema
            return StructuredTool.from_function(function, **kwargs)

        def get_context() -> AgentRunContext:
            current = context or get_current_run_context()
            if current is None:
                raise RuntimeError("Investigation agent tool context is not available.")
            if not current.preference_service:
                raise RuntimeError("User preference service is not available.")
            if not current.user_id:
                raise RuntimeError("userId is required for profile memory.")
            return current

        # Reads saved preferences for the current anonymous browser user.
        def recall_user_preferences() -> list[dict[str, Any]]:
            context = get_context()
            return context.preference_service.recall_preferences(context.user_id)

        # Saves one user-confirmed preference for future sessions.
        def save_user_preference(key: str, value: str, confidence: float = 1.0) -> dict[str, Any]:
            context = get_context()
            return context.preference_service.save_preference(
                context.user_id,
                key,
                value,
                source_session_id=context.session_id or None,
                confidence=confidence,
            )

        return [
            make_tool(
                recall_user_preferences,
                name="recallUserPreferences",
                description="Recall saved user profile preferences for the current userId. Use at the start of a new session when profile memory is available.",
            ),
            make_tool(
                save_user_preference,
                name="saveUserPreference",
                description="Save a user-confirmed preference for future sessions. Use only after the user confirms they want the fact remembered.",
                args_schema=SaveUserPreferenceArgs,
            ),
        ]
