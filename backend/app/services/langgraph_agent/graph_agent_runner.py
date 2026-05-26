import json
from typing import Any

from ..ai_model_service import GeminiTextClient
from ..graph_agent_support import GraphToolResultSummarizer, extract_json
from ..graph_service import GraphService
from ..system_reference_resolver import SystemReferenceResolver
from .constants import GRAPH_AGENT_MAX_STEPS, LANGGRAPH_GRAPH_AGENT_PROMPT
from .graph_agent_context import (
    GraphAgentRunContext,
    get_current_run_context,
    record_tool_result,
    reset_current_run_context,
    set_current_run_context,
)
from .dependency_graph_tools import DependencyGraphToolProvider, GraphToolProvider
from .graph_agent_schemas import GraphAgentFinalAnswer, GraphAgentState


class LangGraphGraphAgentRunner:
    def __init__(
        self,
        tool_providers: list[GraphToolProvider] | None = None,
        summarizer: GraphToolResultSummarizer | None = None,
        model_client: GeminiTextClient | None = None,
        max_steps: int = GRAPH_AGENT_MAX_STEPS,
    ):
        self.tool_providers = tool_providers or [DependencyGraphToolProvider()]
        self.summarizer = summarizer or GraphToolResultSummarizer()
        self.model_client = model_client or GeminiTextClient()
        self.max_steps = max_steps
        self.tools = self._build_tools()
        self.tool_map = {tool.name: tool for tool in self.tools}
        self.available_tools = self._describe_tools(self.tools)
        self.graph = self._build_graph()

    def run(
        self,
        question: str,
        history: list[dict[str, Any]],
        graph_service: GraphService,
        resolver: SystemReferenceResolver,
    ) -> dict[str, Any]:
        context = GraphAgentRunContext(
            graph_service=graph_service,
            resolver=resolver,
            question=question,
        )
        # Reuse the compiled workflow and tool registry; only request data changes.
        token = set_current_run_context(context)
        try:
            result = self.graph.invoke(
                {
                    "question": question,
                    "history": history,
                    "availableTools": self.available_tools,
                    "toolTrace": [],
                    "lastToolData": None,
                    "stepCount": 0,
                    "maxSteps": self.max_steps,
                    "status": "running",
                }
            )
        finally:
            reset_current_run_context(token)
        final_answer = self._extract_final_answer(result)
        response = {
            "status": self._normalize_status(final_answer.status),
            "intent": "graphToolAgent",
            "message": final_answer.message,
            "answer": final_answer.answer.strip(),
            "data": context.last_tool_data,
            "toolTrace": context.tool_trace,
            "followUpSuggestions": final_answer.followUpSuggestions,
        }
        if isinstance(context.last_tool_data, dict) and isinstance(context.last_tool_data.get("candidates"), list):
            response["candidates"] = context.last_tool_data["candidates"]
        return response

    def _build_graph(self) -> Any:
        try:
            from langgraph.graph import END, StateGraph
        except ImportError as error:
            raise RuntimeError("langgraph is required.") from error

        workflow = StateGraph(GraphAgentState)
        # LangGraph owns the loop; this service owns tool validation and response shape.
        workflow.add_node("model_decision", lambda state: self._model_decision_node(state))
        workflow.add_node("execute_tool", lambda state: self._execute_tool_node(state))
        workflow.add_node("finalize", self._finalize_node)
        workflow.add_node("unsupported", self._unsupported_node)
        workflow.set_entry_point("model_decision")
        workflow.add_conditional_edges(
            "model_decision",
            self._route_after_model_decision,
            {
                "execute_tool": "execute_tool",
                "finalize": "finalize",
                "unsupported": "unsupported",
            },
        )
        workflow.add_conditional_edges(
            "execute_tool",
            self._route_after_tool_execution,
            {
                "model_decision": "model_decision",
                "finalize": "finalize",
                "unsupported": "unsupported",
            },
        )
        workflow.add_edge("finalize", END)
        workflow.add_edge("unsupported", END)
        return workflow.compile()

    def _model_decision_node(self, state: GraphAgentState) -> GraphAgentState:
        step = int(state.get("stepCount") or 0) + 1
        model = getattr(self.model_client, "model", None) or "configured model"
        print(f"[Gemini] graph tool agent step {step} using {model}")
        text = self.model_client.generate_text(
            self._build_step_prompt(state),
            f"graph tool agent step {step}",
        )
        parsed = extract_json(text)
        print("[Gemini] graph tool agent response:", parsed)

        if parsed.get("type") == "tool_call":
            return {**state, "stepCount": step, "nextAction": parsed, "status": "tool_call"}
        if parsed.get("type") == "final_answer":
            return {**state, "stepCount": step, "finalAnswer": parsed, "status": "final_answer"}
        return {
            **state,
            "stepCount": step,
            "status": "unsupported",
            "reason": "The graph agent returned an unsupported output shape.",
        }

    def _execute_tool_node(
        self,
        state: GraphAgentState,
    ) -> GraphAgentState:
        context = get_current_run_context()
        if context is None:
            return {**state, "status": "unsupported", "reason": "Graph agent run context is missing."}

        action = state.get("nextAction") or {}
        tool_name = str(action.get("tool") or "").strip()
        tool = self.tool_map.get(tool_name)
        if not tool:
            return {**state, "status": "unsupported", "reason": f"Unsupported graph agent tool: {tool_name}"}

        args = action.get("args") if isinstance(action.get("args"), dict) else {}
        reason = str(action.get("reason") or "Selected by LangGraph tool loop.").strip()
        try:
            result = tool.invoke(args)
        except Exception as error:
            result = {
                "status": "invalid_tool_args",
                "tool": tool_name,
                "message": f"Invalid arguments for {tool_name}.",
                "issues": [str(error) or "Tool invocation failed."],
            }

        record_tool_result(context, self.summarizer, tool_name, args, result, reason)
        if tool_name == "resolveSystemReference" and isinstance(result, dict) and result.get("status") != "resolved":
            return {
                **state,
                "toolTrace": context.tool_trace,
                "lastToolData": context.last_tool_data,
                "nextAction": {},
                "status": "final_answer",
                "finalAnswer": self._build_reference_resolution_answer(result),
            }
        return {
            **state,
            "toolTrace": context.tool_trace,
            "lastToolData": context.last_tool_data,
            "nextAction": {},
            "status": "tool_executed",
        }

    def _build_reference_resolution_answer(self, result: dict[str, Any]) -> dict[str, Any]:
        status = str(result.get("status") or "not_found")
        message = str(result.get("message") or "The requested system could not be resolved.").strip()
        closest = str(result.get("closestSystemId") or "").strip()
        if status == "ambiguous" and closest:
            answer = f"{message} Please choose the intended system before I continue."
        elif closest:
            answer = f"{message} Please confirm if you meant `{closest}` before I continue."
        else:
            answer = f"{message} Please check the system ID and try again."

        return {
            "type": "final_answer",
            "status": "needs_clarification",
            "message": "The requested system could not be resolved.",
            "answer": answer,
            "followUpSuggestions": [
                candidate.get("suggestedQuestion")
                for candidate in result.get("candidates", [])
                if isinstance(candidate, dict) and candidate.get("suggestedQuestion")
            ][:3],
            "intent": "graphToolAgent",
        }

    def _finalize_node(self, state: GraphAgentState) -> GraphAgentState:
        return state

    def _unsupported_node(self, state: GraphAgentState) -> GraphAgentState:
        if state.get("finalAnswer"):
            return state
        reason = state.get("reason") or "The graph agent could not complete this request safely."
        return {
            **state,
            "status": "unsupported",
            "finalAnswer": {
                "type": "final_answer",
                "status": "unsupported",
                "message": str(reason),
                "answer": str(reason),
                "followUpSuggestions": [],
                "intent": "graphToolAgent",
            },
        }

    def _route_after_model_decision(self, state: GraphAgentState) -> str:
        status = state.get("status")
        if status == "tool_call":
            return "execute_tool"
        if status == "final_answer":
            return "finalize"
        return "unsupported"

    def _route_after_tool_execution(self, state: GraphAgentState) -> str:
        if state.get("status") == "unsupported":
            return "unsupported"
        if state.get("status") == "final_answer":
            return "finalize"
        if int(state.get("stepCount") or 0) >= int(state.get("maxSteps") or GRAPH_AGENT_MAX_STEPS):
            return "unsupported"
        return "model_decision"

    def _build_tools(self) -> list[Any]:
        tools = []
        for provider in self.tool_providers:
            tools.extend(provider.build_tools())
        return tools

    def _describe_tools(self, tools: list[Any]) -> list[dict[str, Any]]:
        descriptions = []
        for tool in tools:
            args_schema = getattr(tool, "args_schema", None)
            schema = args_schema.model_json_schema() if args_schema and hasattr(args_schema, "model_json_schema") else {}
            descriptions.append(
                {
                    "name": tool.name,
                    "description": getattr(tool, "description", "") or "",
                    "args": schema.get("properties", {}),
                    "required": schema.get("required", []),
                }
            )
        return descriptions

    def _build_step_prompt(self, state: GraphAgentState) -> str:
        return "\n".join(
            [
                LANGGRAPH_GRAPH_AGENT_PROMPT.strip(),
                "",
                f"Max remaining tool steps: {max(0, int(state.get('maxSteps') or 0) - int(state.get('stepCount') or 0))}",
                f"Available tools: {json.dumps(state.get('availableTools') or [])}",
                f"Executed tool trace: {json.dumps(state.get('toolTrace') or [])}",
                f"Recent conversation: {self._serialize_history(state.get('history') or [])}",
                f"Current user question: {state.get('question') or ''}",
            ]
        )

    def _serialize_history(self, history: list[dict[str, Any]]) -> str:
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

    def _extract_final_answer(self, result: Any) -> GraphAgentFinalAnswer:
        parsed = result.get("finalAnswer") if isinstance(result, dict) else None
        if not isinstance(parsed, dict):
            return GraphAgentFinalAnswer(
                status="unsupported",
                message="The graph agent returned an unsupported output shape.",
                answer="The graph agent returned an unsupported output shape.",
            )
        return GraphAgentFinalAnswer(
            status=str(parsed.get("status") or "ok"),
            message=str(parsed.get("message") or "Answered via read-only graph agent."),
            answer=str(parsed.get("answer") or "").strip(),
            followUpSuggestions=[
                str(item).strip()
                for item in parsed.get("followUpSuggestions", [])
                if str(item).strip()
            ][:3],
        )

    def _normalize_status(self, status: str) -> str:
        return status if status in {"ok", "needs_clarification", "unsupported"} else "ok"
