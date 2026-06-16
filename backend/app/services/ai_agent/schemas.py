from typing import Any, Literal, TypedDict

from pydantic import BaseModel, Field


# Defines the final answer shape that LangGraph returns to the API layer.
class AgentFinalAnswer(BaseModel):
    status: str = Field(default="ok", description="One of ok, needs_clarification, or unsupported.")
    message: str = "Answered via read-only investigation agent."
    answer: str = ""
    followUpSuggestions: list[str] = Field(default_factory=list)


# Defines arguments for resolving approximate system names before graph lookups.
class ResolveSystemReferenceArgs(BaseModel):
    rawSystemId: str


# Defines arguments for tools that require one exact systemId.
class SystemIdArgs(BaseModel):
    systemId: str


# Defines arguments for protocol-filtered graph edge tools.
class ProtocolArgs(BaseModel):
    protocol: str


# Defines arguments for system-type inventory tools.
class SystemTypeArgs(BaseModel):
    systemType: str


# Defines arguments for tools that operate on a previous or explicit system set.
class SystemIdsArgs(BaseModel):
    systemIds: list[str] = Field(default_factory=list)


# Defines arguments for saving one confirmed user preference.
class SaveUserPreferenceArgs(BaseModel):
    key: str
    value: str
    confidence: float = 1.0


# Defines advisory session-memory proposals. The tool records candidates only;
# graph-chat memory services decide whether anything is persisted.
class ProposeSessionMemoryUpdateArgs(BaseModel):
    conversationType: Literal[
        "small_talk",
        "graph_task",
        "graph_followup",
        "session_preference",
        "clarification_reply",
        "unsupported",
    ] = "unsupported"
    memoryType: Literal[
        "session_goal",
        "temporary_filter",
        "session_preference",
        "clarification",
        "none",
    ]
    text: str = ""
    confidence: float = 0.0
    entities: dict[str, Any] = Field(default_factory=dict)
    reason: str = ""


# Tracks the mutable state passed between LangGraph nodes.
class AgentState(TypedDict, total=False):
    question: str
    history: list[dict[str, Any]]
    userId: str
    sessionId: str
    sessionState: dict[str, Any]
    sessionEvents: list[dict[str, Any]]
    profilePreferences: list[dict[str, Any]]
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
    stepCount: int
    maxSteps: int
    nextAction: dict[str, Any]
    finalAnswer: dict[str, Any]
    status: str
    reason: str
