import json
from dataclasses import dataclass, field
from typing import Any, Protocol, TypedDict

from pydantic import BaseModel, Field

from ..core.config import get_settings
from .ai_model_service import GeminiTextClient
from .graph_agent_support import GraphToolResultSummarizer, extract_json
from .graph_service import GraphService
from .system_reference_resolver import SystemReferenceResolver


GRAPH_AGENT_MAX_STEPS = 5


# System prompt used by LangGraph's explicit graph-chat loop.
LANGGRAPH_GRAPH_AGENT_PROMPT = """
You are a read-only graph agent for a Neo4j dependency viewer.
Use the registered graph tools to answer graph questions safely.

Graph schema:
- Nodes use the Neo4j label System.
- Each System node is identified by systemId.
- System nodes may include properties such as systemType and displayName.
- Relationships use the directed AFFECTS type.
- A directed AFFECTS relationship from A to B means B may be affected if A is down, degraded, or changed.
- Relationship properties include protocol and propagate.
- Direct one-hop affected targets are included even when propagate=false.
- Multi-hop impact/root-cause traversal may continue only through relationships where propagate=true.
- If propagate is missing, treat it as true.
- Impact analysis follows outgoing AFFECTS relationships from the failed/down system.
- Root-cause analysis follows incoming/upstream AFFECTS paths into the failed system.

Grounding and safety:
- Base graph answers only on tool results.
- You must call at least one graph tool before answering any graph question.
- Never answer graph questions from real-world knowledge or generic assumptions.
- Never ask whether to look up graph data when a registered tool can look it up.
- Do not generate Cypher.
- Do not claim a write/delete happened. No write tools exist.
- Do not infer missing protocols, owners, causes, severity, operational status, or business impact.
- If a fact is not available in tool results, say it is not available in the current graph data.
- If a system name is approximate, call resolveSystemReference first.
- After resolveSystemReference succeeds, continue with the graph tool needed to answer the original question.
- If resolveSystemReference returns ambiguous or not_found, stop and return status needs_clarification.
- When a system is not found, tell the user the requested system was not found and mention the closest known candidate if provided. Do not continue with that closest candidate unless the user explicitly chooses it.
- Prefer the smallest tool sequence that can answer the question.

Closest-tool workflow:
- If no exact tool matches the user's graph question, choose the closest read-only tool that can provide enough grounded data.
- You may derive counts, distinct values, groups, or summaries from tool results, but only from fields returned by tools.
- Prefer exact aggregate/list tools when available, such as countSystems, listSystemTypes, listProtocols, or listSystems.
- Use getFullGraph when the question needs graph-wide node or edge metadata that no narrower tool exposes.
- Use listSystems plus getSystemById when the question needs per-system metadata and getFullGraph is unavailable or insufficient.
- If the available tools do not return the fields needed to answer, say that the current graph data does not expose that fact.

Formatting:
- When listing multiple systems, put each system on its own bullet.
- Keep answers concise, grounded, and useful for an operator.
- Return JSON only in one of these shapes:
  { "type": "tool_call", "tool": "toolName", "args": { ... }, "reason": "..." }
  { "type": "final_answer", "status": "ok|needs_clarification|unsupported", "message": "...", "answer": "...", "followUpSuggestions": ["..."], "intent": "graphToolAgent" }
"""


# Structured final answer that LangGraph validates before returning to the API layer.
class GraphAgentFinalAnswer(BaseModel):
    status: str = Field(default="ok", description="One of ok, needs_clarification, or unsupported.")
    message: str = "Answered via read-only graph agent."
    answer: str = ""
    followUpSuggestions: list[str] = Field(default_factory=list)


class ResolveSystemReferenceArgs(BaseModel):
    rawSystemId: str


class SystemIdArgs(BaseModel):
    systemId: str


class ProtocolArgs(BaseModel):
    protocol: str


class SystemTypeArgs(BaseModel):
    systemType: str


# Explicit state object for the LangGraph loop.
class GraphAgentState(TypedDict, total=False):
    question: str
    history: list[dict[str, Any]]
    availableTools: list[dict[str, Any]]
    toolTrace: list[dict[str, Any]]
    lastToolData: Any
    stepCount: int
    maxSteps: int
    nextAction: dict[str, Any]
    finalAnswer: dict[str, Any]
    status: str
    reason: str


# Per-run state shared by tool functions without storing request data globally.
@dataclass
class GraphAgentRunContext:
    graph_service: GraphService
    resolver: SystemReferenceResolver
    question: str
    tool_trace: list[dict[str, Any]] = field(default_factory=list)
    last_tool_data: Any = None


class GraphToolProvider(Protocol):
    def build_tools(self, context: GraphAgentRunContext) -> list[Any]:
        """Build LangChain-compatible tools for one agent run."""


def _record_tool_result(
    context: GraphAgentRunContext,
    summarizer: GraphToolResultSummarizer,
    tool: str,
    args: dict[str, Any],
    result: Any,
    reason: str,
) -> Any:
    # Preserve the existing frontend contract while LangGraph controls selection.
    step = len(context.tool_trace) + 1
    summarized = summarizer.summarize(result)
    context.last_tool_data = result
    context.tool_trace.append(
        {
            "step": step,
            "tool": tool,
            "args": args,
            "reason": reason,
            "result": summarized,
        }
    )
    print(
        "[Gemini] graph tool response:",
        {"step": step, "tool": tool, "args": args, "result": summarized},
    )
    return result


class DependencyGraphToolProvider:
    def build_tools(self, context: GraphAgentRunContext) -> list[Any]:
        try:
            from langchain_core.tools import StructuredTool
        except ImportError as error:
            raise RuntimeError("langchain is not installed.") from error

        def resolve_system_reference(rawSystemId: str) -> dict[str, Any]:
            return context.resolver.resolve(context.question, rawSystemId.strip())

        def get_system_by_id(systemId: str) -> dict[str, Any] | None:
            return context.graph_service.get_system_by_id(systemId.strip())

        def list_systems() -> list[str]:
            return context.graph_service.list_systems()

        def count_systems() -> dict[str, Any]:
            systems = context.graph_service.list_systems()
            return {"count": len(systems), "label": "systems"}

        def list_system_types() -> list[str]:
            return context.graph_service.list_system_types()

        def list_protocols() -> list[str]:
            return context.graph_service.list_protocols()

        def get_edges_by_protocol(protocol: str) -> list[dict[str, Any]]:
            return context.graph_service.list_edges_by_protocol(protocol.strip())

        def get_systems_by_type(systemType: str) -> list[str]:
            return context.graph_service.list_systems_by_type(systemType.strip())

        def get_downstream_graph(systemId: str) -> dict[str, Any]:
            return context.graph_service.get_downstream_graph(systemId.strip())

        def list_affected_systems(systemId: str) -> list[str]:
            return context.graph_service.list_affected_systems(systemId.strip())

        def list_root_causes(systemId: str) -> list[dict[str, Any]]:
            return context.graph_service.list_root_causes(systemId.strip())

        def get_full_graph() -> dict[str, list[dict[str, Any]]]:
            return context.graph_service.get_full_graph()

        return [
            StructuredTool.from_function(
                resolve_system_reference,
                name="resolveSystemReference",
                description="Resolve an approximate system or node name to a stored systemId.",
                args_schema=ResolveSystemReferenceArgs,
            ),
            StructuredTool.from_function(
                get_system_by_id,
                name="getSystemById",
                description="Get one stored system by exact resolved systemId, including available node properties such as systemType.",
                args_schema=SystemIdArgs,
            ),
            StructuredTool.from_function(
                list_systems,
                name="listSystems",
                description="List all stored systemIds. Use this as a broad inventory tool or as input to getSystemById when no narrower metadata tool exists.",
            ),
            StructuredTool.from_function(
                count_systems,
                name="countSystems",
                description="Count how many systems exist in the graph.",
            ),
            StructuredTool.from_function(
                list_system_types,
                name="listSystemTypes",
                description="List distinct system types in the graph.",
            ),
            StructuredTool.from_function(
                list_protocols,
                name="listProtocols",
                description="List distinct relationship protocols used by AFFECTS edges.",
            ),
            StructuredTool.from_function(
                get_edges_by_protocol,
                name="getEdgesByProtocol",
                description="List direct dependency edges for one protocol.",
                args_schema=ProtocolArgs,
            ),
            StructuredTool.from_function(
                get_systems_by_type,
                name="getSystemsByType",
                description="List systems that match one system type.",
                args_schema=SystemTypeArgs,
            ),
            StructuredTool.from_function(
                get_downstream_graph,
                name="getDownstreamGraph",
                description="Get the direct downstream graph for one system.",
                args_schema=SystemIdArgs,
            ),
            StructuredTool.from_function(
                list_affected_systems,
                name="listAffectedSystems",
                description="List downstream systems affected if one system is down.",
                args_schema=SystemIdArgs,
            ),
            StructuredTool.from_function(
                list_root_causes,
                name="listRootCauses",
                description="List upstream root-cause candidates for one system.",
                args_schema=SystemIdArgs,
            ),
            StructuredTool.from_function(
                get_full_graph,
                name="getFullGraph",
                description="Return the full graph topology with node and edge properties. Use this as the closest broad read-only tool for graph-wide derived summaries when no exact tool exists.",
            ),
        ]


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
        tools = self._build_tools(context)
        tool_map = {tool.name: tool for tool in tools}
        graph = self._build_graph(tool_map, context)
        result = graph.invoke(
            {
                "question": question,
                "history": history,
                "availableTools": self._describe_tools(tools),
                "toolTrace": [],
                "lastToolData": None,
                "stepCount": 0,
                "maxSteps": self.max_steps,
                "status": "running",
            }
        )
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

    def _build_graph(self, tool_map: dict[str, Any], context: GraphAgentRunContext) -> Any:
        try:
            from langgraph.graph import END, StateGraph
        except ImportError as error:
            raise RuntimeError("langgraph is required.") from error

        workflow = StateGraph(GraphAgentState)
        # LangGraph owns the loop; this service owns tool validation and response shape.
        workflow.add_node("model_decision", lambda state: self._model_decision_node(state))
        workflow.add_node("execute_tool", lambda state: self._execute_tool_node(state, tool_map, context))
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
        settings = get_settings()
        print(f"[Gemini] graph tool agent step {step} using {settings.gemini_model}")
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
        tool_map: dict[str, Any],
        context: GraphAgentRunContext,
    ) -> GraphAgentState:
        action = state.get("nextAction") or {}
        tool_name = str(action.get("tool") or "").strip()
        tool = tool_map.get(tool_name)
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

        _record_tool_result(context, self.summarizer, tool_name, args, result, reason)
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

    def _build_tools(self, context: GraphAgentRunContext) -> list[Any]:
        tools = []
        for provider in self.tool_providers:
            tools.extend(provider.build_tools(context))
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
