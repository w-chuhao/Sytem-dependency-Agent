"""Helpers for deterministic direct graph tool execution."""

from typing import Any


def run_direct_graph_tool(graph_service: Any, routing_policy: Any, question: str, force: bool = False) -> dict[str, Any] | None:
    """Execute a deterministic read-only graph tool when the route is obvious."""
    tool_name = routing_policy.select_direct_tool(question)
    if not tool_name:
        return None

    try:
        print("[GraphTool] direct graph tool selected:", {"tool": tool_name, "question": question})
        actual_tool_name = tool_name
        if tool_name == "countSystems":
            systems = graph_service.list_systems()
            data = {"count": len(systems), "label": "systems"}
            answer = f"You have {len(systems)} systems currently registered in the inventory."
        elif tool_name == "listSystems":
            systems = graph_service.list_systems()
            data = systems
            answer = format_list_answer("systems", systems)
        elif tool_name == "listProtocols":
            protocols = graph_service.list_protocols()
            data = protocols
            answer = format_list_answer("protocols", protocols)
        elif tool_name == "listSystemTypes":
            system_types = graph_service.list_system_types()
            data = system_types
            answer = format_list_answer("system types", system_types)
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
                "result": summarize_direct_tool_result(data),
            }
        ],
        "aiExplanation": "",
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


def format_list_answer(label: str, values: list[Any]) -> str:
    """Format a direct list-tool answer without inventing missing data."""
    if not values:
        return f"No {label} are currently registered in the graph."
    return (
        f"Found {len(values)} registered {label} in the graph. "
        "The complete result set is shown below for inspection."
    )


def summarize_direct_tool_result(data: Any) -> Any:
    """Build compact direct-tool trace metadata for frontend and verifier use."""
    if isinstance(data, list):
        return {"kind": "array", "count": len(data), "sample": data[:5]}
    return data
