from typing import Any, Literal

from pydantic import BaseModel, Field


# Defines arguments for saving one confirmed user preference.
class SaveUserPreferenceArgs(BaseModel):
    key: str
    value: str
    confidence: float = 1.0


# Defines advisory short-term/session-memory proposals. The tool records
# candidates only; graph-chat memory services decide whether anything persists.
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


# Defines advisory long-term memory proposals. The tool records candidates only;
# graph-chat memory services decide whether anything is stored in Postgres.
class ProposeLongTermMemoryArgs(BaseModel):
    memoryType: Literal[
        "durable_preference",
        "investigation_summary",
        "resolution_note",
        "failure_pattern",
    ]
    title: str
    summary: str
    confidence: float = 0.0
    systemIds: list[str] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)
    evidenceReferences: list[dict[str, Any]] = Field(default_factory=list)
    sourceText: str = ""
    embeddingText: str = ""
    expiresAt: str = ""
    reason: str = ""


# Defines semantic long-term memory recall arguments.
class RecallLongTermMemoryArgs(BaseModel):
    query: str
    memoryType: Literal[
        "",
        "durable_preference",
        "investigation_summary",
        "resolution_note",
        "failure_pattern",
    ] = ""
    systemIds: list[str] = Field(default_factory=list)
    limit: int = Field(default=5, ge=1, le=10)
