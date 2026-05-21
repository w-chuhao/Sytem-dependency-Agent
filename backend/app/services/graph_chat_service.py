import re
from typing import Any

from .ai_model_service import GeminiTextClient, GraphExplanationService
from .graph_agent_support import (
    DestructiveGraphRequestPolicy,
    GraphAnswerVerifier,
    GraphChatPromptBuilder,
    extract_json,
)
from .langgraph_graph_agent import LangGraphGraphAgentRunner
from .graph_service import GraphService
from .system_reference_resolver import SystemReferenceResolver


DEFAULT_FOLLOW_UPS = [
    "List systems.",
    "What systems are affected by AUTH-SVC?",
    "What are the root causes of PAYMENTS-SVC?",
]
EXPLAINABLE_GRAPH_TOOLS = {"getDownstreamGraph", "listAffectedSystems", "listRootCauses"}


# Decides whether a prompt should use graph tools before model-only fallback.
class GraphToolRoutingPolicy:
    GRAPH_TERMS = (
        "system",
        "systems",
        "service",
        "services",
        "node",
        "nodes",
        "graph",
        "dependency",
        "dependencies",
        "dependent",
        "depends",
        "downstream",
        "upstream",
        "affected",
        "impact",
        "root cause",
        "root-cause",
        "root causes",
        "protocol",
        "protocols",
        "edge",
        "edges",
        "relationship",
        "relationships",
        "inventory",
    )

    GENERIC_PATTERNS = (
        r"^(hi|hello|hey|thanks|thank you)\b",
        r"\b(what can you do|help|how do i use|capabilities)\b",
    )

    GRAPH_INTENT_PATTERNS = (
        r"\b(how many|count|total number|number of)\b.*\b(system|systems|service|services|node|nodes|dependencies|edges|protocols)\b",
        r"\b(system|systems|service|services|node|nodes|dependencies|edges|protocols)\b.*\b(how many|count|total|number of)\b",
        r"\b(list|show|find|search|get|which|what are|what is)\b.*\b(system|systems|service|services|node|nodes|graph|protocol|protocols|edge|edges|dependency|dependencies)\b",
        r"\b(system|systems|service|services|node|nodes|graph|protocol|protocols|edge|edges|dependency|dependencies)\b.*\b(list|show|find|search|get|which|what are|what is)\b",
        r"\b(dependency|dependencies|dependent|depends|downstream|upstream|affected|impact)\b",
        r"\b(root cause|root-cause|root causes|caused by|cause of)\b",
        r"\b(protocol|protocols|edge|edges|relationship|relationships)\b",
        r"\b(what happens|what will happen|happen|happens|impact)\b.*\b(down|fails|failed|failure|breaks|outage|disruption)\b",
        r"\b(down|fails|failed|failure|breaks|outage|disruption)\b.*\b(what happens|what will happen|happen|happens|impact|affected)\b",
    )

    # Returns True for high-confidence graph questions and False when routing is inconclusive.
    def has_graph_intent(self, question: str) -> bool:
        normalized = str(question or "").lower().strip()
        if not normalized:
            return False
        if any(re.search(pattern, normalized) for pattern in self.GRAPH_INTENT_PATTERNS):
            return True
        return any(term in normalized for term in self.GRAPH_TERMS)

    # Returns True for high-confidence generic chat that should not spend model calls on routing.
    def has_generic_intent(self, question: str) -> bool:
        normalized = str(question or "").lower().strip()
        if not normalized:
            return False
        return any(re.search(pattern, normalized) for pattern in self.GENERIC_PATTERNS)

    # Returns a deterministic direct tool operation for simple graph inventory prompts.
    def select_direct_tool(self, question: str) -> str | None:
        normalized = str(question or "").lower().strip()
        if re.search(r"\b(list|show|which|what|what are|get)\b", normalized) and re.search(
            r"\b(system types|service types|types)\b",
            normalized,
        ):
            return "listSystemTypes"
        if re.search(r"\b(how many|count|total number|number of)\b", normalized) and re.search(
            r"\b(system|systems|service|services|node|nodes)\b",
            normalized,
        ):
            return "countSystems"
        if re.search(r"\b(list|show|which|what are|get)\b", normalized) and re.search(
            r"\b(system|systems|service|services|node|nodes)\b",
            normalized,
        ):
            return "listSystems"
        if re.search(r"\b(list|show|which|what are|get)\b", normalized) and re.search(
            r"\b(protocol|protocols|interfaces|channels)\b",
            normalized,
        ):
            return "listProtocols"
        return None


# Uses the configured text model to classify prompts that deterministic rules cannot route.
class GraphIntentClassifier:
    ROUTES = {"graph_query", "generic_chat", "needs_clarification", "unsupported"}

    # Initializes the classifier with the same model client used by chat fallback.
    def __init__(self, model_client: GeminiTextClient | None = None):
        self.model_client = model_client or GeminiTextClient()

    # Returns a structured routing decision, falling back to generic chat when classification fails.
    def classify(self, question: str, history: list[dict[str, Any]]) -> dict[str, Any]:
        try:
            parsed = extract_json(
                self.model_client.generate_text(
                    self._build_prompt(question, history),
                    "graph intent classification",
                )
            )
        except Exception as error:
            return {
                "route": "generic_chat",
                "confidence": 0,
                "reason": str(error) or "Intent classifier failed.",
                "possibleGraphIntent": "unknown",
            }

        if not isinstance(parsed, dict):
            return {
                "route": "generic_chat",
                "confidence": 0,
                "reason": "Intent classifier returned a non-object response.",
                "possibleGraphIntent": "unknown",
            }

        route = str(parsed.get("route") or "").strip()
        if route not in self.ROUTES:
            route = "generic_chat"

        try:
            confidence = float(parsed.get("confidence", 0))
        except (TypeError, ValueError):
            confidence = 0

        return {
            "route": route,
            "confidence": max(0, min(1, confidence)),
            "reason": str(parsed.get("reason") or "").strip(),
            "possibleGraphIntent": str(parsed.get("possibleGraphIntent") or "unknown").strip() or "unknown",
        }

    # Builds a bounded JSON-only classifier prompt.
    def _build_prompt(self, question: str, history: list[dict[str, Any]]) -> str:
        return "\n".join(
            [
                "Classify whether the user's message should use the dependency graph tools.",
                "The product is a system dependency graph viewer with read-only graph tools for systems, services, nodes, dependencies, affected/downstream impact, upstream root causes, protocols, edges, system types, and graph summaries.",
                "Classify natural phrasing as graph_query when it asks what breaks, who is hit, what is impacted, what depends on something, why something failed, or asks about graph inventory.",
                "Classify greetings, thanks, general product help, or unrelated questions as generic_chat.",
                "Classify unclear graph references without enough detail as needs_clarification.",
                "Never approve writes, deletes, updates, or database mutation. Those are handled by a separate safety layer.",
                'Return JSON only in this shape: { "route": "graph_query|generic_chat|needs_clarification|unsupported", "confidence": 0.0, "reason": "...", "possibleGraphIntent": "impact_analysis|root_cause|inventory|protocol_filter|system_lookup|graph_summary|unknown" }',
                "",
                f"Recent conversation: {self._serialize_history(history)}",
                f"Current user message: {question}",
            ]
        )

    # Serializes recent history compactly for route classification.
    def _serialize_history(self, history: list[dict[str, Any]]) -> str:
        return GraphChatPromptBuilder().serialize_history(history)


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
        agent_runner: LangGraphGraphAgentRunner | None = None,
        routing_policy: GraphToolRoutingPolicy | None = None,
        intent_classifier: GraphIntentClassifier | None = None,
    ):
        self.graph_service = graph_service or GraphService()
        self.model_client = model_client or GeminiTextClient()
        self.verifier = verifier or GraphAnswerVerifier()
        self.prompt_builder = prompt_builder or GraphChatPromptBuilder()
        self.explanation_service = explanation_service or GraphExplanationService()
        self.resolver = SystemReferenceResolver(self.graph_service)
        self.destructive_policy = DestructiveGraphRequestPolicy()
        self.agent_runner = agent_runner or LangGraphGraphAgentRunner()
        self.routing_policy = routing_policy or GraphToolRoutingPolicy()
        self.intent_classifier = intent_classifier or GraphIntentClassifier(self.model_client)

    # Answers one graph-chat question with structured data and explanation metadata.
    def answer_graph_query(self, question: str, history: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        normalized_question = str(question or "").strip()
        normalized_history = self._normalize_history(history)
        if not normalized_question:
            raise ValueError("question is required.")

        disabled_write_request = self.destructive_policy.detect(normalized_question)
        if disabled_write_request:
            return self._build_disabled_write_response(normalized_question, normalized_history, disabled_write_request)

        route_decision = self._classify_route(normalized_question, normalized_history)
        if route_decision["route"] != "graph_query":
            return self._build_non_graph_response(normalized_question, normalized_history, route_decision)

        agent_result = self._run_graph_tool_agent(normalized_question, normalized_history)
        if agent_result:
            return self._verify_graph_agent_result(normalized_question, agent_result)

        direct_tool_response = self._run_direct_graph_tool(normalized_question, force=True)
        if direct_tool_response:
            return self._verify_graph_agent_result(normalized_question, direct_tool_response)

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

    # Runs the LangGraph tool loop for one graph-chat question.
    def _run_graph_tool_agent(self, question: str, history: list[dict[str, Any]]) -> dict[str, Any] | None:
        try:
            agent_result = self.agent_runner.run(
                question,
                history,
                self.graph_service,
                self.resolver,
            )
            agent_result["aiExplanation"] = self._synthesize_graph_tool_explanation(
                question,
                history,
                agent_result.get("toolTrace") or [],
                agent_result.get("data"),
            )
            if not agent_result.get("followUpSuggestions"):
                agent_result["followUpSuggestions"] = DEFAULT_FOLLOW_UPS
            return agent_result
        except Exception as error:
            print("[LangGraph] graph tool agent failed:", str(error))
            return None

    # Executes simple read-only graph tools without waiting for an LLM tool-selection loop.
    def _run_direct_graph_tool(self, question: str, force: bool = False) -> dict[str, Any] | None:
        tool_name = self.routing_policy.select_direct_tool(question)
        if not tool_name:
            return None

        try:
            print("[GraphTool] direct graph tool selected:", {"tool": tool_name, "question": question})
            actual_tool_name = tool_name
            if tool_name == "countSystems":
                systems = self.graph_service.list_systems()
                data = {"count": len(systems), "label": "systems"}
                answer = f"You have {len(systems)} systems currently registered in the inventory."
            elif tool_name == "listSystems":
                systems = self.graph_service.list_systems()
                data = systems
                answer = self._format_list_answer("systems", systems)
            elif tool_name == "listProtocols":
                protocols = self.graph_service.list_protocols()
                data = protocols
                answer = self._format_list_answer("protocols", protocols)
            elif tool_name == "listSystemTypes":
                system_types = self.graph_service.list_system_types()
                data = system_types
                answer = self._format_list_answer("system types", system_types)
            else:
                return None
        except Exception as error:
            if force:
                print("[GraphTool] direct graph tool failed:", str(error))
            return None

        response = {
            "status": "ok",
            "intent": "graphToolAgent",
            "message": "Answered via read-only graph tool.",
            "answer": answer,
            "data": data,
            "toolTrace": [
                {
                    "step": 1,
                    "tool": actual_tool_name,
                    "args": {},
                    "reason": "Selected by deterministic graph routing before model fallback.",
                    "result": self._summarize_direct_tool_result(data),
                }
            ],
            "aiExplanation": "",
            "followUpSuggestions": DEFAULT_FOLLOW_UPS,
        }
        print(
            "[GraphTool] direct graph tool response:",
            {
                "tool": actual_tool_name,
                "answer": response["answer"],
                "result": response["toolTrace"][0]["result"],
            },
        )
        return response

    # Formats a direct list-tool answer without inventing missing data.
    def _format_list_answer(self, label: str, values: list[Any]) -> str:
        if not values:
            return f"No {label} are currently registered in the graph."
        bullets = "\n".join(f"- {value}" for value in values)
        return f"The registered {label} are:\n{bullets}"

    # Builds compact direct-tool trace metadata for frontend and verifier use.
    def _summarize_direct_tool_result(self, data: Any) -> Any:
        if isinstance(data, list):
            return {"kind": "array", "count": len(data), "sample": data[:5]}
        return data

    # Classifies whether the request should enter the graph-agent tool loop.
    def _classify_route(self, question: str, history: list[dict[str, Any]]) -> dict[str, Any]:
        if self.routing_policy.has_generic_intent(question):
            return {
                "route": "generic_chat",
                "confidence": 1,
                "reason": "Matched deterministic generic chat pattern.",
                "possibleGraphIntent": "unknown",
            }
        if self.routing_policy.has_graph_intent(question):
            return {
                "route": "graph_query",
                "confidence": 1,
                "reason": "Matched deterministic graph intent pattern.",
                "possibleGraphIntent": "unknown",
            }
        return self.intent_classifier.classify(question, history)

    # Sends non-graph questions to GenAI without exposing graph tools.
    def _build_non_graph_response(
        self,
        question: str,
        history: list[dict[str, Any]],
        route_decision: dict[str, Any],
    ) -> dict[str, Any]:
        if route_decision["route"] == "needs_clarification":
            answer = self._synthesize_product_fallback_answer(
                question,
                history,
                {
                    "reason": route_decision.get("reason") or "The intent classifier needs more graph-specific detail.",
                    "policy": "Ask for the missing graph detail without claiming database results were found.",
                    "alternatives": [
                        "Ask about a specific system ID.",
                        "Ask for affected systems, root causes, protocols, or system types.",
                        "Ask to list systems first.",
                    ],
                },
            )
            return {
                "status": "needs_clarification",
                "intent": "routeNeedsClarification",
                "message": "The chatbot needs a more specific graph question.",
                "answer": answer,
                "data": None,
                "toolTrace": [],
                "aiExplanation": "",
                "routeDecision": route_decision,
                "followUpSuggestions": DEFAULT_FOLLOW_UPS,
            }

        if route_decision["route"] == "unsupported":
            answer = self._synthesize_product_fallback_answer(
                question,
                history,
                {
                    "reason": route_decision.get("reason") or "The intent classifier marked the request unsupported.",
                    "policy": "Explain that this request is outside the graph chatbot's supported read-only scope.",
                    "alternatives": [
                        "Ask about dependency graph inventory.",
                        "Ask which systems are affected by a specific system.",
                        "Ask for upstream root-cause candidates.",
                    ],
                },
            )
            return {
                "status": "unsupported",
                "intent": "routeUnsupported",
                "message": "The chatbot cannot support this request.",
                "answer": answer,
                "data": None,
                "toolTrace": [],
                "aiExplanation": "",
                "routeDecision": route_decision,
                "followUpSuggestions": DEFAULT_FOLLOW_UPS,
            }

        answer = self._synthesize_product_fallback_answer(
            question,
            history,
            {
                "reason": route_decision.get("reason") or "The user asked a generic question that does not require graph tools.",
                "policy": "Answer conversationally as the system dependency viewer assistant. Do not claim graph query results were found.",
                "alternatives": [
                    "List systems.",
                    "Ask what systems are affected by a specific system.",
                    "Ask for root-cause candidates for a specific system.",
                ],
            },
        )
        return {
            "status": "ok",
            "intent": "genericChat",
            "message": "Answered without graph tool execution.",
            "answer": answer,
            "data": None,
            "toolTrace": [],
            "aiExplanation": "",
            "routeDecision": route_decision,
            "followUpSuggestions": DEFAULT_FOLLOW_UPS,
        }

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

        context = self._build_graph_explanation_context_from_tool_result(tool_trace, graph_data)
        context.update(
            {
                "question": question,
                "history": history,
                "toolTrace": tool_trace,
                "graphData": graph_data,
            }
        )
        try:
            print("[Gemini] graph explanation using configured explanation model")
            return self.explanation_service.explain_tool_result(context)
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
