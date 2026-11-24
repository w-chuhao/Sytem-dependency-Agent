"""Service-layer logic for tool metadata."""

from dataclasses import dataclass


# Describes the safety metadata required before a tool can run.
@dataclass(frozen=True)
class ToolMetadata:
    """Encapsulates tool metadata behavior."""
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
    "getSystemsByType": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "groupSystemsByType": ToolMetadata(domain="graph", mode="read_only", risk="low"),
    "getDownstreamGraph": ToolMetadata(domain="graph", mode="read_only", risk="medium", requires_resolved_system=True),
    "listAffectedSystems": ToolMetadata(domain="graph", mode="read_only", risk="medium", requires_resolved_system=True),
    "listRootCauses": ToolMetadata(domain="graph", mode="read_only", risk="medium", requires_resolved_system=True),
    "getFullGraph": ToolMetadata(domain="graph", mode="read_only", risk="medium"),
    "queryDependencyGraph": ToolMetadata(domain="graph", mode="read_only", risk="medium", requires_resolved_system=True),
}

SHORT_TERM_MEMORY_TOOL_METADATA: dict[str, ToolMetadata] = {
    "proposeSessionMemoryUpdate": ToolMetadata(domain="memory", mode="memory_proposal", risk="low"),
}

LONG_TERM_MEMORY_TOOL_METADATA: dict[str, ToolMetadata] = {
    "recallLongTermMemory": ToolMetadata(domain="memory", mode="read_only", risk="medium"),
    "proposeLongTermMemory": ToolMetadata(domain="memory", mode="memory_proposal", risk="medium"),
}

EVIDENCE_SEARCH_TOOL_METADATA: dict[str, ToolMetadata] = {
    "searchKnowledge": ToolMetadata(domain="evidence", mode="read_only", risk="medium"),
    "searchUploadedEvidence": ToolMetadata(domain="evidence", mode="read_only", risk="medium"),
    "queryOperationalData": ToolMetadata(domain="evidence", mode="read_only", risk="medium"),
    "getMemorySourceEvidence": ToolMetadata(domain="evidence", mode="read_only", risk="medium"),
    "getEvidenceContext": ToolMetadata(domain="evidence", mode="read_only", risk="medium"),
    "describeDataCapabilities": ToolMetadata(domain="capability", mode="read_only", risk="low"),
}

GRAPH_TOOL_METADATA: dict[str, ToolMetadata] = {
    **DEPENDENCY_GRAPH_TOOL_METADATA,
    **SHORT_TERM_MEMORY_TOOL_METADATA,
    **LONG_TERM_MEMORY_TOOL_METADATA,
    **EVIDENCE_SEARCH_TOOL_METADATA,
}
