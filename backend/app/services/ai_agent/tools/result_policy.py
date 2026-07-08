"""Service-layer logic for result policy."""

from typing import Any


PRIMARY_GRAPH_RESULT_TOOLS = {
    "listAffectedSystems",
    "listRootCauses",
    "getDownstreamGraph",
    "getFullGraph",
    "listSystems",
    "countSystems",
    "listProtocols",
    "listSystemTypes",
    "getEdgesByProtocol",
    "getSystemsByType",
    "groupSystemsByType",
    "groupSystemsByTier",
    "groupSystemsByComponentKind",
    "groupSystemsByOwnerDomain",
}


def is_primary_graph_result(tool: str, result: Any, current_primary: Any = None) -> bool:
    """Perform is primary graph result."""
    if tool in PRIMARY_GRAPH_RESULT_TOOLS:
        return True
    if tool == "getSystemById":
        return current_primary is None and result is not None
    return False