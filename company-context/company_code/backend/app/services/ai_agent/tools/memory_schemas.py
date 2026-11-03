"""Service-layer logic for memory schemas."""

from typing import Any, Literal

from pydantic import BaseModel, Field


# Defines advisory short-term/session-memory proposals. The tool records
# candidates only; graph-chat memory services decide whether anything persists.
class ProposeSessionMemoryUpdateArgs(BaseModel):
    """Encapsulates propose session memory update args behavior."""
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


# Defines advisory long-term memory proposals. The tool records candidates only;
# graph-chat memory services decide whether anything is stored in Postgres.
class ProposeLongTermMemoryArgs(BaseModel):
    """Encapsulates propose long term memory args behavior."""
    memoryType: Literal[
        "durable_preference",
        "investigation_summary",
        "resolution_note",
        "failure_pattern",
    ]
    title: str
    summary: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    systemIds: list[str] = Field(..., min_length=1)
    symptomLabels: list[str] = Field(default_factory=list)
    causeLabels: list[str] = Field(default_factory=list)
    resolutionLabels: list[str] = Field(default_factory=list)
    incidentClass: str = ""
    dependencyPathSystemIds: list[str] = Field(default_factory=list)
    sourceTimestamp: str = ""
    details: dict[str, Any] = Field(default_factory=dict)
    evidenceReferences: list[dict[str, Any]] = Field(default_factory=list)
    sourceText: str = ""
    embeddingText: str = ""
    expiresAt: str = ""
    reason: str = ""


# Defines semantic long-term memory recall arguments.
class RecallLongTermMemoryArgs(BaseModel):
    """Encapsulates recall long term memory args behavior."""
    query: str
    memoryType: Literal[
        "",
        "durable_preference",
        "investigation_summary",
        "resolution_note",
        "failure_pattern",
    ] = ""
    systemIds: list[str] = Field(default_factory=list)
    symptomLabels: list[str] = Field(default_factory=list)
    causeLabels: list[str] = Field(default_factory=list)
    resolutionLabels: list[str] = Field(default_factory=list)
    incidentClass: str = ""
    dependencyPathSystemIds: list[str] = Field(default_factory=list)
    limit: int = Field(default=5, ge=1, le=10)
