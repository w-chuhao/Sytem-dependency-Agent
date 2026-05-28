from typing import Any, TypedDict

from pydantic import BaseModel, Field


# Structured final answer that LangGraph validates before returning to the API layer.
class AgentFinalAnswer(BaseModel):
    status: str = Field(default="ok", description="One of ok, needs_clarification, or unsupported.")
    message: str = "Answered via read-only investigation agent."
    answer: str = ""
    followUpSuggestions: list[str] = Field(default_factory=list)


class ResolveSystemReferenceArgs(BaseModel):
    rawSystemId: str


class SystemIdArgs(BaseModel):
    systemId: str


class ProtocolArgs(BaseModel):
    protocol: str


class SystemTypeArgs(BaseModel):
    systemType: str


# Explicit state object for the generalized LangGraph workflow.
class AgentState(TypedDict, total=False):
    question: str
    history: list[dict[str, Any]]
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
