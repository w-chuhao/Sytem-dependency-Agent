import json
import re
from typing import Any, Callable

from ..core.config import get_settings
from .ai_service import GeminiTextClient


GRAPH_AGENT_TOOL_SPECS = [
    {
        "name": "resolveSystemReference",
        "description": "Resolve an approximate system or node name to a stored systemId.",
        "args": {"rawSystemId": "string"},
    },
    {
        "name": "getSystemById",
        "description": "Get one stored system by exact resolved systemId.",
        "args": {"systemId": "string"},
    },
    {"name": "listSystems", "description": "List all stored systemIds.", "args": {}},
    {"name": "countSystems", "description": "Count how many systems exist in the graph.", "args": {}},
    {"name": "listSystemTypes", "description": "List distinct system types in the graph.", "args": {}},
    {
        "name": "listProtocols",
        "description": "List distinct relationship protocols used by AFFECTS edges in the graph.",
        "args": {},
    },
    {
        "name": "getEdgesByProtocol",
        "description": "List direct dependency edges for one protocol.",
        "args": {"protocol": "string"},
    },
    {
        "name": "getSystemsByType",
        "description": "List systems that match one system type.",
        "args": {"systemType": "string"},
    },
    {
        "name": "getDownstreamGraph",
        "description": "Get the direct downstream graph for one system.",
        "args": {"systemId": "string"},
    },
    {
        "name": "listAffectedSystems",
        "description": "List downstream systems affected if one system is down.",
        "args": {"systemId": "string"},
    },
    {
        "name": "listRootCauses",
        "description": "List upstream root-cause candidates for one system.",
        "args": {"systemId": "string"},
    },
    {"name": "getFullGraph", "description": "Return the full graph topology.", "args": {}},
]


# Extracts the first JSON object from model output text.
def extract_json(text: str) -> Any:
    trimmed = str(text or "").strip()
    fenced = re.search(r"```json\s*([\s\S]*?)```", trimmed, re.IGNORECASE)
    candidate = fenced.group(1) if fenced else trimmed
    return json.loads(candidate)


# Detects graph-chat questions that appear to request writes or destructive actions.
class DestructiveGraphRequestPolicy:
    # Returns the first destructive-operation warning found in a question.
    def detect(self, question: str) -> dict[str, Any] | None:
        normalized = str(question or "").lower()
        asks_for_delete = re.search(r"\b(delete|remove|drop|detach|erase)\b", normalized)
        graph_target = re.search(
            r"\b(node|nodes|system|systems|edge|edges|relationship|relationships|dependency|dependencies)\b",
            normalized,
        )
        if not asks_for_delete or not graph_target:
            return None
        return {
            "operation": "delete",
            "target": graph_target.group(1),
            "policy": "Delete operations are disabled in the chatbot. The chatbot may inspect the graph and explain supported workflows, but it cannot delete nodes, edges, relationships, dependencies, or systems.",
            "alternatives": [
                "Use the graph query tools to inspect the node first.",
                "Use CSV import only for controlled dependency upserts.",
                "Ask which systems, edges, or dependencies reference the item before making manual database changes.",
            ],
        }


# Stores the graph tools that the chat agent is allowed to call.
class GraphToolRegistry:
    # Initializes the object with its dependencies and local state.
    def __init__(self, tool_specs: list[dict[str, Any]] | None = None):
        self.tool_specs = tool_specs or GRAPH_AGENT_TOOL_SPECS
        self.tool_specs_by_name = {tool["name"]: tool for tool in self.tool_specs}

    # Returns every registered graph tool definition.
    def get_all(self) -> list[dict[str, Any]]:
        return self.tool_specs

    # Returns one registered graph tool definition by name.
    def get(self, tool_name: str) -> dict[str, Any] | None:
        return self.tool_specs_by_name.get(tool_name)


# Validates model-selected tool names and arguments before execution.
class GraphToolArgumentValidator:
    # Returns sanitized tool arguments or a structured validation error.
    def validate(self, tool_spec: dict[str, Any] | None, args: Any) -> dict[str, Any]:
        if not tool_spec:
            return self._invalid("Tool spec is missing.")
        if not isinstance(args, dict) or isinstance(args, list):
            return self._invalid(f"{tool_spec['name']} args must be an object.")

        expected_args = tool_spec.get("args") or {}
        issues = []
        normalized_args = {}

        for arg_name in args:
            if arg_name not in expected_args:
                issues.append(f'{tool_spec["name"]} does not accept arg "{arg_name}".')

        for name, arg_type in expected_args.items():
            value = args.get(name)
            if arg_type != "string":
                issues.append(f'{tool_spec["name"]}.{name} has unsupported schema type "{arg_type}".')
                continue
            if not isinstance(value, str):
                issues.append(f"{tool_spec['name']}.{name} must be a string.")
                continue
            trimmed = value.strip()
            if not trimmed:
                issues.append(f"{tool_spec['name']}.{name} must be a non-empty string.")
                continue
            normalized_args[name] = trimmed

        return {"valid": len(issues) == 0, "args": normalized_args, "issues": issues}

    # Builds a consistent validation error payload.
    def _invalid(self, issue: str) -> dict[str, Any]:
        return {"valid": False, "args": {}, "issues": [issue]}


# Executes only registered read-only graph tools with validated arguments.
class GraphToolExecutor:
    # Initializes the object with its dependencies and local state.
    def __init__(
        self,
        registry: GraphToolRegistry,
        handlers: dict[str, Callable[[dict[str, Any], str], Any]],
        validator: GraphToolArgumentValidator | None = None,
    ):
        self.registry = registry
        self.handlers = handlers
        self.validator = validator or GraphToolArgumentValidator()

    # Runs one approved graph tool call and returns a structured result.
    def execute(self, tool_name: str, args: dict[str, Any], question: str) -> Any:
        handler = self.handlers.get(tool_name)
        tool_spec = self.registry.get(tool_name)
        if not handler or not tool_spec:
            raise ValueError(f"Unsupported graph agent tool: {tool_name}")

        validation = self.validator.validate(tool_spec, args)
        if not validation["valid"]:
            return {
                "status": "invalid_tool_args",
                "tool": tool_name,
                "message": f"Invalid arguments for {tool_name}.",
                "issues": validation["issues"],
            }
        return handler(validation["args"], question)


# Creates compact summaries of graph tool results for prompts and responses.
class GraphToolResultSummarizer:
    # Summarizes a tool result according to intent-specific response needs.
    def summarize(self, result: Any) -> Any:
        if result is None:
            return None
        if isinstance(result, list):
            return {"kind": "array", "count": len(result), "sample": result[:5]}
        if isinstance(result, dict):
            if result.get("status") and isinstance(result.get("candidates"), list):
                return {
                    "status": result.get("status"),
                    "resolvedSystemId": result.get("resolvedSystemId"),
                    "candidates": result["candidates"][:5],
                }
            if isinstance(result.get("nodes"), list) and isinstance(result.get("edges"), list):
                return {
                    "kind": "graph",
                    "nodeCount": len(result["nodes"]),
                    "edgeCount": len(result["edges"]),
                    "nodeSample": result["nodes"][:5],
                    "edgeSample": result["edges"][:5],
                }
            if isinstance(result.get("rows"), list):
                return {
                    "columns": result.get("columns", []),
                    "rowCount": result.get("rowCount", len(result["rows"])),
                    "sampleRows": result["rows"][:5],
                }
            return result
        return result


# Formats successful graph tool output into direct user-facing answers.
class GraphToolAnswerFormatter:
    # Initializes the object with its dependencies and local state.
    def __init__(self, default_follow_ups: list[str]):
        self.default_follow_ups = default_follow_ups

    # Builds the final answer text for a graph-chat result.
    def format_final_answer(
        self,
        final_answer: dict[str, Any],
        last_tool_data: Any,
        tool_trace: list[dict[str, Any]],
        ai_explanation: str = "",
    ) -> dict[str, Any]:
        status = final_answer.get("status")
        return {
            "status": status if status in {"ok", "needs_clarification", "unsupported"} else "ok",
            "intent": "graphToolAgent",
            "message": str(final_answer.get("message") or "Answered via read-only graph agent."),
            "answer": str(final_answer.get("answer") or "").strip(),
            "data": last_tool_data,
            "toolTrace": tool_trace,
            "aiExplanation": ai_explanation,
            "followUpSuggestions": self._format_follow_ups(final_answer.get("followUpSuggestions")),
        }

    # Suggests useful next questions for the completed graph-chat intent.
    def _format_follow_ups(self, suggestions: Any) -> list[str]:
        if not isinstance(suggestions, list) or not suggestions:
            return self.default_follow_ups
        normalized = [str(item).strip() for item in suggestions if str(item).strip()]
        return normalized[:3] or self.default_follow_ups


# Builds bounded prompts for the graph tool agent and product fallback path.
class GraphChatPromptBuilder:
    # Converts recent conversation turns into compact prompt context.
    def serialize_history(self, history: list[dict[str, Any]]) -> str:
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

    # Builds a non-tool prompt for product or capability questions.
    def build_product_fallback_prompt(
        self,
        question: str,
        history: list[dict[str, Any]],
        context: dict[str, Any],
    ) -> str:
        return "\n".join(
            [
                "You are the chatbot for a system dependency viewer project.",
                "Answer the user's request conversationally and directly.",
                "Do not claim you changed the database.",
                "Do not generate Cypher.",
                "If the backend could not safely run a query, say that plainly without inventing graph facts.",
                "Keep the answer concise and useful.",
                "",
                f"Recent conversation: {self.serialize_history(history)}",
                f"Current user question: {question}",
                f"Backend decision: {context.get('reason')}",
                f"Product policy: {context.get('policy')}",
                f"Safe alternatives: {json.dumps(context.get('alternatives') or [])}",
                "",
                "Return plain text only.",
            ]
        )

    # Builds the constrained tool-selection prompt for graph questions.
    def build_tool_agent_prompt(
        self,
        question: str,
        history: list[dict[str, Any]],
        context: dict[str, Any],
    ) -> str:
        return "\n".join(
            [
                "You are a read-only graph agent for a Neo4j dependency viewer.",
                "Use the provided tools to answer graph questions safely.",
                "",
                "Graph schema:",
                "- Nodes use the Neo4j label System.",
                "- Each System node is identified by systemId.",
                "- System nodes may have displayName and systemType.",
                "- systemType is usually Internal or External.",
                "- Relationships use the directed AFFECTS type: (source:System)-[:AFFECTS]->(target:System).",
                "- A directed AFFECTS relationship from A to B means B may be affected if A is down, degraded, or changed.",
                "- Relationship properties include protocol and propagate.",
                "- protocol stores the dependency/interface type, such as HTTPS, gRPC, Kafka, AMQP, JDBC, SFTP, SQL, OIDC, SAML, mTLS, SMTP, SMPP, or Webhook.",
                "- propagate controls transitive impact.",
                "- Direct one-hop affected targets are included even when propagate=false.",
                "- Multi-hop impact/root-cause traversal may continue only through relationships where propagate=true.",
                "- If propagate is missing, treat it as true.",
                "- Impact analysis follows outgoing AFFECTS relationships from the failed/down system to downstream affected systems.",
                "- Root-cause analysis follows incoming/upstream AFFECTS paths into the failed system.",
                "- Root-cause results return candidate upstream systems and minHops, where lower minHops means a closer upstream candidate.",
                "- Downstream graph preview returns direct one-hop outgoing AFFECTS edges only.",
                "",
                "Grounding rules:",
                "- Final answers must be based only on Executed tool trace.",
                "- You may explain, summarize, group, and prioritize returned graph results, but only using facts present in Executed tool trace.",
                "- If a fact is not present in Executed tool trace, say it is not available in the current graph data.",
                "- Do not infer missing protocols, owners, causes, severity, operational status, or business impact.",
                "- If a tool result is empty, say no matching result was found.",
                "- Do not suggest possible system IDs unless resolveSystemReference returned a resolvedSystemId or candidates.",
                "",
                "Formatting rules:",
                "- When listing multiple systems, put each system on its own bullet point.",
                "- Use proper paragraphing, indentation, and punctuation to make the answer easy to read in the UI.",
                "",
                "Never invent tool results.",
                "Never claim a write/delete happened, because no write tools exist.",
                "If the request is blocked or unsupported, return a final answer instead of a tool call.",
                "If a tool result has status invalid_tool_args, either call the same tool again with valid arguments or ask the user for clarification.",
                "If a system name is approximate, call resolveSystemReference first.",
                "Use listProtocols when the user asks what protocols, interfaces, channels, or relationship types exist.",
                "If resolveSystemReference returns status ambiguous, return a final answer with status needs_clarification.",
                "Prefer the smallest tool sequence that can answer the question.",
                "Return JSON only in one of these shapes:",
                '{ "type": "tool_call", "tool": "toolName", "args": { ... }, "reason": "..." }',
                '{ "type": "final_answer", "status": "ok|needs_clarification|unsupported", "message": "...", "answer": "...", "followUpSuggestions": ["..."], "intent": "graphToolAgent" }',
                "",
                f"Max remaining tool steps: {context.get('maxSteps')}",
                f"Available tools: {json.dumps(context.get('tools') or [])}",
                f"Executed tool trace: {json.dumps(context.get('toolTrace') or [])}",
                f"Recent conversation: {self.serialize_history(history)}",
                f"Current user question: {question}",
            ]
        )


# Verifies model-written graph answers against the structured tool result.
class GraphAnswerVerifier:
    # Initializes the object with its dependencies and local state.
    def __init__(self, model_client: GeminiTextClient | None = None, model: str | None = None):
        settings = get_settings()
        self.model = model or settings.gemini_verifier_model
        self.model_client = model_client or GeminiTextClient(model=self.model)

    # Asks the verifier model to approve, revise, or mark an answer unverified.
    def verify(self, input_data: dict[str, Any]) -> dict[str, Any]:
        try:
            text = self.model_client.generate_text(
                self._build_prompt(input_data),
                "graph answer verification",
            )
            verification = self._normalize_verification(extract_json(text), input_data.get("answer", ""))
            self._log_outcome(verification)
            return verification
        except Exception as error:
            verification = {
                "status": "unverified",
                "model": self.model,
                "issues": [str(error) or "Verifier failed."],
                "correctedAnswer": "",
                "confidence": 0,
                "originalAnswerChanged": False,
            }
            self._log_outcome(verification)
            return verification

    # Applies verifier feedback to the graph-chat result payload.
    def apply_to_result(self, agent_result: dict[str, Any], verification: dict[str, Any]) -> dict[str, Any]:
        if verification.get("status") == "revised" and verification.get("correctedAnswer"):
            return {**agent_result, "answer": verification["correctedAnswer"], "verification": verification}
        return {**agent_result, "verification": verification}

    # Builds the verifier prompt from question, answer, and tool result data.
    def _build_prompt(self, input_data: dict[str, Any]) -> str:
        return "\n".join(
            [
                "You are a verifier for a read-only Neo4j dependency graph chatbot.",
                "Check whether the draft answer is fully grounded in the provided tool trace and graph data.",
                "The tool trace and graph data are the only source of graph truth.",
                "Flag invented systems, protocols, causes, severity, owners, operational status, or business impact.",
                "Preserve useful wording when it is grounded.",
                "If the draft is grounded, approve it.",
                "If unsupported claims exist, revise the answer so every claim is supported by the provided data.",
                "If you cannot verify because the inputs are malformed or insufficient, return unverified.",
                "Return JSON only in this exact shape:",
                '{ "status": "approved|revised|unverified", "issues": ["..."], "correctedAnswer": "...", "confidence": 0.0 }',
                "",
                f"Question: {input_data.get('question')}",
                f"Draft answer: {input_data.get('answer')}",
                f"AI explanation: {input_data.get('aiExplanation') or ''}",
                f"Tool trace: {json.dumps(input_data.get('toolTrace') or [])}",
                f"Graph data: {json.dumps(input_data.get('graphData'))}",
            ]
        )

    # Normalizes verifier model output into a stable verification object.
    def _normalize_verification(self, parsed: Any, fallback_answer: str) -> dict[str, Any]:
        status = parsed.get("status") if isinstance(parsed, dict) else None
        if status not in {"approved", "revised", "unverified"}:
            status = "unverified"

        corrected_answer = str(parsed.get("correctedAnswer") or "").strip() if isinstance(parsed, dict) else ""
        if status == "revised" and not corrected_answer:
            status = "unverified"

        issues = parsed.get("issues") if isinstance(parsed, dict) else []
        normalized_issues = [str(issue).strip() for issue in issues if str(issue).strip()] if isinstance(issues, list) else []
        try:
            confidence = float(parsed.get("confidence", 0)) if isinstance(parsed, dict) else 0
        except (TypeError, ValueError):
            confidence = 0

        return {
            "status": status,
            "model": self.model,
            "issues": normalized_issues[:5],
            "correctedAnswer": corrected_answer,
            "confidence": max(0, min(1, confidence)),
            "originalAnswerChanged": bool(status == "revised" and corrected_answer and corrected_answer != fallback_answer),
        }

    # Logs verifier status for operational visibility.
    def _log_outcome(self, verification: dict[str, Any]) -> None:
        print(
            "[Verifier] "
            f"status={verification.get('status')} "
            f"model={verification.get('model')} "
            f"issues={len(verification.get('issues') or [])} "
            f"changed={verification.get('originalAnswerChanged')} "
            f"confidence={verification.get('confidence')}"
        )
