from dataclasses import dataclass


# Describes the safety metadata required before a tool can run.
@dataclass(frozen=True)
class ToolMetadata:
    domain: str
    mode: str
    risk: str
    requires_resolved_system: bool = False


DEPENDENCY_GRAPH_TOOL_METADATA: dict[str, ToolMetadata] = {
    "resolveSystemReference": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "getSystemById": ToolMetadata(domain="graph", mode="read_only", risk="low", requires_resolved_system=True),
    "listSystems": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "countSystems": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "listSystemTypes": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "listProtocols": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "getEdgesByProtocol": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "getSystemsByType": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "groupSystemsByType": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "groupSystemsByTier": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "groupSystemsByComponentKind": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "groupSystemsByOwnerDomain": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "getDownstreamGraph": ToolMetadata(domain="graph", mode="read_only", risk="medium", requires_resolved_system=True),
    "listAffectedSystems": ToolMetadata(domain="graph", mode="read_only", risk="medium", requires_resolved_system=True),
    "listRootCauses": ToolMetadata(domain="graph", mode="read_only", risk="medium", requires_resolved_system=True),
    "getFullGraph": ToolMetadata(domain="graph", mode="read_only", risk="medium"),
    "queryDependencyGraph": ToolMetadata(domain="graph", mode="read_only", risk="medium", requires_resolved_system=True),
}

SHORT_TERM_MEMORY_TOOL_METADATA: dict[str, ToolMetadata] = {
    "proposeSessionMemoryUpdate": ToolMetadata(domain="memory", mode="memory_proposal", risk="low"),
}

USER_PROFILE_MEMORY_TOOL_METADATA: dict[str, ToolMetadata] = {
    "recallUserPreferences": ToolMetadata(domain="memory", mode="read_only", risk="low"),
    "saveUserPreference": ToolMetadata(domain="memory", mode="write_profile", risk="medium"),
}

LONG_TERM_MEMORY_TOOL_METADATA: dict[str, ToolMetadata] = {
    "recallLongTermMemory": ToolMetadata(domain="memory", mode="read_only", risk="medium"),
    "proposeLongTermMemory": ToolMetadata(domain="memory", mode="memory_proposal", risk="medium"),
}

GRAPH_TOOL_METADATA: dict[str, ToolMetadata] = {
    **DEPENDENCY_GRAPH_TOOL_METADATA,
    **SHORT_TERM_MEMORY_TOOL_METADATA,
    **USER_PROFILE_MEMORY_TOOL_METADATA,
    **LONG_TERM_MEMORY_TOOL_METADATA,
}
