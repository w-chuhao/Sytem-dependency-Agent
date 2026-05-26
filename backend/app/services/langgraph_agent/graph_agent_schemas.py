from typing import Any, TypedDict

from pydantic import BaseModel, Field


# Structured final answer that LangGraph validates before returning to the API layer.
class GraphAgentFinalAnswer(BaseModel):
    status: str = Field(default="ok", description="One of ok, needs_clarification, or unsupported.")
    message: str = "Answered via read-only graph agent."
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


# Explicit state object for the LangGraph loop.
class GraphAgentState(TypedDict, total=False):
    question: str
    history: list[dict[str, Any]]
    availableTools: list[dict[str, Any]]
    toolTrace: list[dict[str, Any]]
    lastToolData: Any
    stepCount: int
    maxSteps: int
    nextAction: dict[str, Any]
    finalAnswer: dict[str, Any]
    status: str
    reason: str
