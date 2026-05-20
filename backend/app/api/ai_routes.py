from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..services.ai_service import GraphExplanationService
from ..services.graph_chat_service import GraphChatService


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


class GraphChatRequest(BaseModel):
    question: str = ""
    history: list[dict[str, Any]] = Field(default_factory=list)


def get_graph_explanation_service() -> GraphExplanationService:
    return GraphExplanationService()


def get_graph_chat_service() -> GraphChatService:
    return GraphChatService()


router = APIRouter(prefix="/api/ai")


@router.post("/explain")
def explain_graph_context(
    request: GraphExplanationRequest,
    service: GraphExplanationService = Depends(get_graph_explanation_service),
) -> dict[str, str]:
    if not request.queryMode.strip():
        raise HTTPException(status_code=400, detail="queryMode is required.")

    return {"text": service.explain_graph_context(request.model_dump())}


@router.post("/query-graph")
def query_graph(
    request: GraphChatRequest,
    service: GraphChatService = Depends(get_graph_chat_service),
) -> dict[str, Any]:
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="question is required.")

    try:
        return service.answer_graph_query(request.question, request.history)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
