"""Service-layer logic for tool explanations."""

from typing import Any

from ..ai_model import GraphExplanationService
from .constants import EXPLAINABLE_GRAPH_TOOLS


# Builds explanation contexts and delegates graph-result narration to the model service.
class GraphToolExplanationBuilder:
    """Encapsulates graph tool explanation builder behavior."""
    def __init__(self, explanation_service: GraphExplanationService | None = None):
        """Internal helper for initialize the instance."""
        self.explanation_service = explanation_service or GraphExplanationService()

    # Asks the explanation service to describe the graph result behind an answer.
    def synthesize(
        self,
        question: str,
        history: list[dict[str, Any]],
        tool_trace: list[dict[str, Any]],
        graph_data: Any,
        memory_references: list[dict[str, Any]] | None = None,
    ) -> str:
        """Perform synthesize."""
        if not any(item.get("tool") in EXPLAINABLE_GRAPH_TOOLS for item in tool_trace):
            return ""

        context = self.build_context(tool_trace, graph_data)
        context.update(
            {
                "question": question,
                "history": history,
                "toolTrace": tool_trace,
                "graphData": graph_data,
                "memoryReferences": self._compact_memory_references(memory_references or []),
            }
        )
        try:
            print("[Gemini] graph explanation using configured explanation model")
            return self.explanation_service.explain_tool_result(context)
        except Exception as error:
            print("[Gemini] chat graph explanation failed:", str(error))
            return ""

    # Builds a graph explanation context object from a successful tool result.
    def build_context(
        self,
        tool_trace: list[dict[str, Any]],
        graph_data: Any,
    ) -> dict[str, Any]:
        """Build context."""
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

    def _compact_memory_references(self, memory_references: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Internal helper for compact memory references."""
        compact = []
        for item in memory_references[:5]:
            if not isinstance(item, dict):
                continue
            compact.append(
                {
                    "memoryType": item.get("memoryType"),
                    "title": item.get("title"),
                    "summary": item.get("summary"),
                    "systemIds": item.get("systemIds") or [],
                    "confidence": item.get("confidence"),
                    "similarity": item.get("similarity"),
                    "matchReason": item.get("matchReason"),
                }
            )
        return compact