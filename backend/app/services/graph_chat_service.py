from typing import Any

from .ai_service import GeminiTextClient, GraphExplanationService
from .graph_agent import (
    DestructiveGraphRequestPolicy,
    GraphAnswerVerifier,
    GraphChatPromptBuilder,
    GraphToolAnswerFormatter,
    GraphToolExecutor,
    GraphToolRegistry,
    GraphToolResultSummarizer,
    extract_json,
)
from .graph_service import GraphService
from .system_reference import SystemReferenceResolver


GRAPH_AGENT_MAX_STEPS = 5
DEFAULT_FOLLOW_UPS = [
    "List systems.",
    "What systems are affected by AUTH-SVC?",
    "What are the root causes of PAYMENTS-SVC?",
]
EXPLAINABLE_GRAPH_TOOLS = {"getDownstreamGraph", "listAffectedSystems", "listRootCauses"}


# Coordinates destructive-request checks, tool execution, model answers, and verification.
class GraphChatService:
    # Initializes the object with its dependencies and local state.
    def __init__(
        self,
        graph_service: GraphService | None = None,
        model_client: GeminiTextClient | None = None,
        verifier: GraphAnswerVerifier | None = None,
        prompt_builder: GraphChatPromptBuilder | None = None,
        explanation_service: GraphExplanationService | None = None,
    ):
        self.graph_service = graph_service or GraphService()
        self.model_client = model_client or GeminiTextClient()
        self.verifier = verifier or GraphAnswerVerifier()
        self.prompt_builder = prompt_builder or GraphChatPromptBuilder()
        self.explanation_service = explanation_service or GraphExplanationService()
        self.resolver = SystemReferenceResolver(self.graph_service)
        self.registry = GraphToolRegistry()
        self.executor = GraphToolExecutor(self.registry, self._build_tool_handlers())
        self.destructive_policy = DestructiveGraphRequestPolicy()
        self.summarizer = GraphToolResultSummarizer()
        self.answer_formatter = GraphToolAnswerFormatter(DEFAULT_FOLLOW_UPS)

    # Answers one graph-chat question with structured data and explanation metadata.
    def answer_graph_query(self, question: str, history: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        normalized_question = str(question or "").strip()
        normalized_history = self._normalize_history(history)
        if not normalized_question:
            raise ValueError("question is required.")

        disabled_write_request = self.destructive_policy.detect(normalized_question)
        if disabled_write_request:
            return self._build_disabled_write_response(normalized_question, normalized_history, disabled_write_request)

        agent_result = self._run_graph_tool_agent(normalized_question, normalized_history)
        if agent_result:
            return self._verify_graph_agent_result(normalized_question, agent_result)

        return {
            "status": "unsupported",
            "intent": "graphToolAgentFallback",
            "message": "The graph agent could not complete this request safely.",
            "reason": "The primary read-only graph agent failed or returned invalid output.",
            "answer": self._synthesize_safe_query_failure_answer(
                normalized_question,
                normalized_history,
                "The primary read-only graph agent could not produce a safe answer for this request.",
            ),
            "followUpSuggestions": DEFAULT_FOLLOW_UPS,
        }

    # Builds the mapping from allowed tool names to graph service methods.
    def _build_tool_handlers(self) -> dict[str, Any]:
        return {
            "resolveSystemReference": lambda args, question: self.resolver.resolve(
                question,
                str(args.get("rawSystemId") or "").strip(),
            ),
            "getSystemById": lambda args, _question: self.graph_service.get_system_by_id(str(args.get("systemId") or "").strip()),
            "listSystems": lambda _args, _question: self.graph_service.list_systems(),
            "countSystems": self._count_systems,
            "listSystemTypes": lambda _args, _question: self.graph_service.list_system_types(),
            "listProtocols": lambda _args, _question: self.graph_service.list_protocols(),
            "getEdgesByProtocol": lambda args, _question: self.graph_service.list_edges_by_protocol(str(args.get("protocol") or "").strip()),
            "getSystemsByType": lambda args, _question: self.graph_service.list_systems_by_type(str(args.get("systemType") or "").strip()),
            "getDownstreamGraph": lambda args, _question: self.graph_service.get_downstream_graph(str(args.get("systemId") or "").strip()),
            "listAffectedSystems": lambda args, _question: self.graph_service.list_affected_systems(str(args.get("systemId") or "").strip()),
            "listRootCauses": lambda args, _question: self.graph_service.list_root_causes(str(args.get("systemId") or "").strip()),
            "getFullGraph": lambda _args, _question: self.graph_service.get_full_graph(),
        }

    # Returns the current number of indexed systems.
    def _count_systems(self, _args: dict[str, Any], _question: str) -> dict[str, Any]:
        systems = self.graph_service.list_systems()
        return {"count": len(systems), "label": "systems"}

    # Runs the constrained tool-calling loop for one graph-chat question.
    def _run_graph_tool_agent(self, question: str, history: list[dict[str, Any]]) -> dict[str, Any] | None:
        try:
            tool_trace: list[dict[str, Any]] = []
            last_tool_data = None

            for step in range(GRAPH_AGENT_MAX_STEPS):
                text = self.model_client.generate_text(
                    self.prompt_builder.build_tool_agent_prompt(
                        question,
                        history,
                        {
                            "tools": self.registry.get_all(),
                            "toolTrace": tool_trace,
                            "maxSteps": GRAPH_AGENT_MAX_STEPS - step,
                        },
                    ),
                    f"graph tool agent step {step + 1}",
                )
                parsed = extract_json(text)
                print("[Gemini] graph tool agent response:", parsed)

                if parsed.get("type") == "final_answer":
                    ai_explanation = self._synthesize_graph_tool_explanation(
                        question,
                        history,
                        tool_trace,
                        last_tool_data,
                    )
                    return self.answer_formatter.format_final_answer(
                        parsed,
                        last_tool_data,
                        tool_trace,
                        ai_explanation,
                    )

                if parsed.get("type") != "tool_call":
                    return None

                tool_name = str(parsed.get("tool") or "").strip()
                if not self.registry.get(tool_name):
                    return None

                tool_args = parsed.get("args") if isinstance(parsed.get("args"), dict) else {}
                tool_result = self.executor.execute(tool_name, tool_args, question)
                last_tool_data = tool_result
                tool_trace.append(
                    {
                        "step": step + 1,
                        "tool": tool_name,
                        "args": tool_args,
                        "reason": str(parsed.get("reason") or "").strip(),
                        "result": self.summarizer.summarize(tool_result),
                    }
                )

            return {
                "status": "unsupported",
                "intent": "graphToolAgent",
                "message": "The graph agent reached its tool-call limit before finishing.",
                "answer": "I could not finish the graph lookup within the allowed tool steps. Rephrase the question more specifically or ask for one smaller graph lookup.",
                "data": last_tool_data,
                "toolTrace": tool_trace,
                "followUpSuggestions": DEFAULT_FOLLOW_UPS,
            }
        except Exception as error:
            print("[Gemini] graph tool agent failed:", str(error))
            return None

    # Asks the explanation service to describe the graph result behind an answer.
    def _synthesize_graph_tool_explanation(
        self,
        question: str,
        history: list[dict[str, Any]],
        tool_trace: list[dict[str, Any]],
        graph_data: Any,
    ) -> str:
        if not any(item.get("tool") in EXPLAINABLE_GRAPH_TOOLS for item in tool_trace):
            return ""

        try:
            return self.explanation_service.explain_graph_context(
                self._build_graph_explanation_context_from_tool_result(tool_trace, graph_data)
            )
        except Exception as error:
            print("[Gemini] chat graph explanation failed:", str(error))
            return ""

    # Builds a graph explanation context object from a successful tool result.
    def _build_graph_explanation_context_from_tool_result(
        self,
        tool_trace: list[dict[str, Any]],
        graph_data: Any,
    ) -> dict[str, Any]:
        tool_call = next(
            (item for item in reversed(tool_trace) if item.get("tool") in EXPLAINABLE_GRAPH_TOOLS),
            None,
        )
        selected = str((tool_call or {}).get("args", {}).get("systemId") or "").strip()

        if tool_call and tool_call.get("tool") == "listRootCauses":
            return {
                "queryMode": "root-cause-analysis",
                "selected": selected,
                "inspected": None,
                "affected": [],
                "rootCauses": graph_data if isinstance(graph_data, list) else [],
                "protocolQuery": "",
                "protocolEdges": [],
                "systemTypeQuery": "",
                "typedSystems": [],
            }

        if tool_call and tool_call.get("tool") == "getDownstreamGraph":
            nodes = graph_data.get("nodes", []) if isinstance(graph_data, dict) else []
            edges = graph_data.get("edges", []) if isinstance(graph_data, dict) else []
            return {
                "queryMode": "impact-analysis",
                "selected": selected,
                "inspected": None,
                "affected": [node.get("id") for node in nodes if node.get("id") and node.get("id") != selected],
                "rootCauses": [],
                "protocolQuery": "",
                "protocolEdges": [
                    {
                        "fromSystem": edge.get("from"),
                        "toSystem": edge.get("to"),
                        "protocol": edge.get("protocol") or "AFFECTS",
                    }
                    for edge in edges
                ],
                "systemTypeQuery": "",
                "typedSystems": [],
            }

        return {
            "queryMode": "impact-analysis",
            "selected": selected,
            "inspected": None,
            "affected": graph_data if isinstance(graph_data, list) else [],
            "rootCauses": [],
            "protocolQuery": "",
            "protocolEdges": [],
            "systemTypeQuery": "",
            "typedSystems": [],
        }

    # Runs answer verification when a verifier is configured.
    def _verify_graph_agent_result(self, question: str, agent_result: dict[str, Any]) -> dict[str, Any]:
        if not agent_result.get("answer") or not isinstance(agent_result.get("toolTrace"), list):
            return agent_result

        verification = self.verifier.verify(
            {
                "question": question,
                "answer": agent_result.get("answer"),
                "graphData": agent_result.get("data"),
                "toolTrace": agent_result.get("toolTrace"),
                "aiExplanation": agent_result.get("aiExplanation"),
            }
        )
        return self.verifier.apply_to_result(agent_result, verification)

    # Answers capability or product questions without graph tool execution.
    def _synthesize_product_fallback_answer(
        self,
        question: str,
        history: list[dict[str, Any]],
        context: dict[str, Any],
    ) -> str:
        try:
            answer = self.model_client.generate_text(
                self.prompt_builder.build_product_fallback_prompt(question, history, context),
                "product fallback",
            )
            if answer:
                return answer
        except Exception:
            pass
        return f"{context.get('policy')} You can still inspect the graph or use the existing controlled import and add-system workflows."

    # Builds a helpful response when graph query execution cannot proceed.
    def _synthesize_safe_query_failure_answer(
        self,
        question: str,
        history: list[dict[str, Any]],
        failure_reason: str,
    ) -> str:
        return self._synthesize_product_fallback_answer(
            question,
            history,
            {
                "reason": failure_reason,
                "policy": "The backend could not safely run a graph query for this wording. Answer naturally without claiming database results were found.",
                "alternatives": [
                    "Ask whether a specific system exists.",
                    "Ask to show a system by its exact systemId.",
                    "Ask to list systems, protocols, system types, or graph dependencies.",
                ],
            },
        )

    # Returns a safe response for write or destructive graph requests.
    def _build_disabled_write_response(
        self,
        question: str,
        history: list[dict[str, Any]],
        disabled_request: dict[str, Any],
    ) -> dict[str, Any]:
        context = {
            "reason": f"The user asked to {disabled_request['operation']} a graph {disabled_request['target']}.",
            "policy": disabled_request["policy"],
            "alternatives": disabled_request["alternatives"],
        }
        answer = self._synthesize_product_fallback_answer(question, history, context)
        return {
            "status": "unsupported",
            "intent": "blockedWriteOperation",
            "params": {
                "operation": disabled_request["operation"],
                "target": disabled_request["target"],
            },
            "message": "This chatbot cannot perform destructive graph operations.",
            "confidence": 0.95,
            "reason": context["reason"],
            "alternatives": ["listSystems", "getSystemById", "explainImportCsv"],
            "answer": answer,
            "followUpSuggestions": [
                "List systems.",
                "How do I import a CSV?",
                "What systems are affected by AUTH-SVC?",
            ],
        }

    # Normalizes chat history into a compact list of recent turns.
    def _normalize_history(self, history: Any) -> list[dict[str, Any]]:
        if not isinstance(history, list):
            return []

        normalized = []
        for turn in history:
            if not isinstance(turn, dict):
                continue
            role = "assistant" if turn.get("role") == "assistant" else "user"
            message = str(turn.get("message") or turn.get("content") or "").strip()
            answer = str(turn.get("answer") or "").strip()
            intent = turn.get("intent") if isinstance(turn.get("intent"), str) else None
            params = turn.get("params") if isinstance(turn.get("params"), dict) else {}
            normalized_params = {
                "systemId": self._normalize_optional_string(params.get("systemId")),
                "protocol": self._normalize_optional_string(params.get("protocol")),
                "systemType": self._normalize_optional_string(params.get("systemType")),
            }

            if message or answer or intent or any(normalized_params.values()):
                normalized.append(
                    {
                        "role": role,
                        "message": message,
                        "answer": answer,
                        "intent": intent,
                        "params": normalized_params,
                    }
                )

        return normalized[-6:]

    # Normalizes optional string fields from request history.
    def _normalize_optional_string(self, value: Any) -> str | None:
        if not value:
            return None
        normalized = str(value).strip()
        return normalized or None
