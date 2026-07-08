"""Service-layer logic for dependency graph schemas."""

from typing import Any, Literal

from pydantic import BaseModel, Field


# Defines arguments for resolving approximate system names before graph lookups.
class ResolveSystemReferenceArgs(BaseModel):
    """Encapsulates resolve system reference args behavior."""
    rawSystemId: str


# Defines arguments for tools that require one exact systemId.
class SystemIdArgs(BaseModel):
    """Encapsulates system id args behavior."""
    systemId: str


# Defines arguments for protocol-filtered graph edge tools.
class ProtocolArgs(BaseModel):
    """Encapsulates protocol args behavior."""
    protocol: str


# Defines arguments for system-type inventory tools.
class SystemTypeArgs(BaseModel):
    """Encapsulates system type args behavior."""
    systemType: str


# Defines arguments for tools that operate on a previous or explicit system set.
class SystemIdsArgs(BaseModel):
    """Encapsulates system ids args behavior."""
    systemIds: list[str] = Field(default_factory=list)


# Defines one allowlisted graph-query filter. Backend services validate field,
# operator, and scope before the repository builds parameterized Cypher.
class GraphQueryFilterArgs(BaseModel):
    """Encapsulates graph query filter args behavior."""
    field: str
    operator: Literal["equals", "in", "contains", "exists"] = "equals"
    value: Any = None
    scope: Literal["source", "target", "any"] = "any"


# Defines a flexible read-only dependency graph query. The model fills this
# schema; backend code owns validation and Cypher generation.
class QueryDependencyGraphArgs(BaseModel):
    """Encapsulates query dependency graph args behavior."""
    startSystemId: str = ""
    direction: Literal["downstream", "upstream"] = "downstream"
    maxDepth: int = Field(default=1, ge=1, le=4)
    systemFilters: list[GraphQueryFilterArgs] = Field(default_factory=list)
    dependencyFilters: list[GraphQueryFilterArgs] = Field(default_factory=list)
    returnShape: Literal["graph", "systems", "edges", "count", "groups"] = "graph"
    groupBy: Literal[
        "",
        "systemType",
        "tier",
        "componentKind",
        "ownerDomain",
        "protocol",
        "interactionType",
        "impact",
        "propagate",
    ] = ""
    limit: int = Field(default=100, ge=1, le=200)