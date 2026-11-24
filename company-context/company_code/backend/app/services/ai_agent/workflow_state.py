"""Service-layer logic for workflow state."""

from typing import Any, TypedDict

from pydantic import BaseModel, Field

from .tools.dependency_graph_schemas import (
    GraphQueryFilterArgs,
    ProtocolArgs,
    QueryDependencyGraphArgs,
    ResolveSystemReferenceArgs,
    SystemIdsArgs,
    SystemIdArgs,
    SystemTypeArgs,
)
from .tools.memory_schemas import (
    ProposeLongTermMemoryArgs,
    ProposeSessionMemoryUpdateArgs,
    RecallLongTermMemoryArgs,
)


# Defines the final answer shape that LangGraph returns to the API layer.
class AgentFinalAnswer(BaseModel):
    """Encapsulates agent final answer behavior."""
    status: str = Field(default="ok", description="One of ok, needs_clarification, or unsupported.")
    message: str = "Answered via read-only investigation agent."
    answer: str = ""
    followUpSuggestions: list[str] = Field(default_factory=list)


# Tracks the mutable state passed between LangGraph nodes.
class AgentState(TypedDict, total=False):
    """Encapsulates agent state behavior."""
    question: str
    history: list[dict[str, Any]]
    userId: str
    sessionId: str
    sessionState: dict[str, Any]
    incidentFrame: dict[str, Any]
    sessionEvents: list[dict[str, Any]]
    stateUpdates: dict[str, Any]
    intent: str
    plan: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    references: list[dict[str, Any]]
    availableTools: list[dict[str, Any]]
    toolTrace: list[dict[str, Any]]
    lastToolData: Any
    answerDraft: dict[str, Any]
    verification: dict[str, Any]
    writerManifest: dict[str, Any]
    evidenceRequest: list[str]
    retrievalContext: dict[str, Any]
    evidenceSufficiency: dict[str, Any]
    sufficiencyLookupCount: int
    aiExplanation: str
    orchestrationTrace: list[dict[str, Any]]
    agentDiagnostics: list[dict[str, Any]]
    stepCount: int
    maxSteps: int
    reviewCount: int
    maxReviewCycles: int
    nextAction: dict[str, Any]
    finalAnswer: dict[str, Any]
    fallbackRequired: bool
    status: str
    reason: str
