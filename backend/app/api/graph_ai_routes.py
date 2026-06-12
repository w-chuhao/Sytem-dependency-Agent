from typing import Any
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..services.ai_model import GraphExplanationService
from ..services.graph_chat import GraphChatService


# Validates the graph state payload used to request an AI explanation.
class GraphExplanationRequest(BaseModel):
    queryMode: str = ""
    selected: str = ""
    inspected: dict[str, Any] | None = None
    affected: list[Any] = Field(default_factory=list)
    rootCauses: list[Any] = Field(default_factory=list)
    protocolQuery: str = ""
    protocolEdges: list[Any] = Field(default_factory=list)
    systemTypeQuery: str = ""
    typedSystems: list[Any] = Field(default_factory=list)


# Validates a graph-chat question and the compact conversation history.
class GraphChatRequest(BaseModel):
    userId: str = ""
    sessionId: str = ""
    question: str = ""
    history: list[dict[str, Any]] = Field(default_factory=list)


# Builds the explanation service dependency for AI routes.
@lru_cache
def get_graph_explanation_service() -> GraphExplanationService:
    return GraphExplanationService()


# Builds the graph-chat service dependency for AI routes.
@lru_cache
def get_graph_chat_service() -> GraphChatService:
    return GraphChatService()


router = APIRouter(prefix="/api/ai")


# Returns an explanation for the current graph context.
@router.post("/explain")
def explain_graph_context(
    request: GraphExplanationRequest,
    service: GraphExplanationService = Depends(get_graph_explanation_service),
) -> dict[str, str]:
    if not request.queryMode.strip():
        raise HTTPException(status_code=400, detail="queryMode is required.")

    return {"text": service.explain_graph_context(request.model_dump())}


# Validates a graph-chat request and returns the structured tool-grounded answer.
@router.post("/query-graph")
def query_graph(
    request: GraphChatRequest,
    service: GraphChatService = Depends(get_graph_chat_service),
) -> dict[str, Any]:
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="question is required.")

    try:
        return service.answer_graph_query(
            request.question,
            request.history,
            user_id=request.userId,
            session_id=request.sessionId,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
