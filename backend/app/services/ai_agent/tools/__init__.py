"""Package marker for tools imports."""

__all__ = [
    "DEPENDENCY_GRAPH_TOOL_METADATA",
    "GRAPH_TOOL_METADATA",
    "LONG_TERM_MEMORY_TOOL_METADATA",
    "SHORT_TERM_MEMORY_TOOL_METADATA",
    "DependencyGraphToolProvider",
    "GraphQueryFilterArgs",
    "LongTermMemoryToolProvider",
    "ProtocolArgs",
    "ProposeLongTermMemoryArgs",
    "ProposeSessionMemoryUpdateArgs",
    "QueryDependencyGraphArgs",
    "RecallLongTermMemoryArgs",
    "ResolveSystemReferenceArgs",
    "SessionMemoryToolProvider",
    "ShortTermMemoryToolProvider",
    "SystemIdsArgs",
    "SystemIdArgs",
    "SystemTypeArgs",
    "ToolMetadata",
    "ToolProvider",
    "make_structured_tool",
    "require_run_context",
]


def __getattr__(name: str):
    """Internal helper for getattr."""
    if name in {"ToolProvider", "make_structured_tool", "require_run_context"}:
        from . import base

        return getattr(base, name)
    if name == "DependencyGraphToolProvider":
        from .dependency_graph import DependencyGraphToolProvider

        return DependencyGraphToolProvider
    if name in {
        "GraphQueryFilterArgs",
        "ProtocolArgs",
        "QueryDependencyGraphArgs",
        "ResolveSystemReferenceArgs",
        "SystemIdsArgs",
        "SystemIdArgs",
        "SystemTypeArgs",
    }:
        from . import dependency_graph_schemas

        return getattr(dependency_graph_schemas, name)
    if name == "LongTermMemoryToolProvider":
        from .long_term_memory import LongTermMemoryToolProvider

        return LongTermMemoryToolProvider
    if name in {
        "ProposeLongTermMemoryArgs",
        "ProposeSessionMemoryUpdateArgs",
        "RecallLongTermMemoryArgs",
    }:
        from . import memory_schemas

        return getattr(memory_schemas, name)
    if name in {
        "DEPENDENCY_GRAPH_TOOL_METADATA",
        "GRAPH_TOOL_METADATA",
        "LONG_TERM_MEMORY_TOOL_METADATA",
        "SHORT_TERM_MEMORY_TOOL_METADATA",
        "ToolMetadata",
    }:
        from . import metadata

        return getattr(metadata, name)
    if name in {"SessionMemoryToolProvider", "ShortTermMemoryToolProvider"}:
        from . import short_term_memory

        return getattr(short_term_memory, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")