"""FastAPI route definitions for graph ai routes."""

from typing import Any
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..services.ai_model import GraphExplanationService
from ..services.graph_chat import GraphChatService
from ..services.memory import IngestionPipelineService, LongTermMemoryService, PostgresSessionService
from ..services.shared.concurrency import (
    GlobalConcurrencyTimeoutError,
    GraphChatConcurrencyController,
    SessionLockTimeoutError,
)


class GraphExplanationRequest(BaseModel):
    """Graph state payload used to request an AI explanation."""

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
    """Graph-chat question with compact conversation history."""

    userId: str = ""
    sessionId: str = ""
    question: str = ""
    history: list[dict[str, Any]] = Field(default_factory=list)


class MemoryReviewRequest(BaseModel):
    """User attribution for a memory review action."""

    userId: str = ""
    confirmations: dict[str, bool] = Field(default_factory=dict)
    documentedSourceId: str = ""


@lru_cache
def get_graph_explanation_service() -> GraphExplanationService:
    """Build the explanation service dependency for AI routes."""

    return GraphExplanationService()


@lru_cache
def get_graph_chat_service() -> GraphChatService:
    """Build the graph-chat service dependency for AI routes."""

    return GraphChatService()


@lru_cache
def get_session_service() -> PostgresSessionService:
    """Build the durable session service dependency for chat session routes."""

    return PostgresSessionService()


@lru_cache
def get_ingestion_pipeline_service() -> IngestionPipelineService:
    """Build the long-term memory pipeline dependency for status routes."""

    return IngestionPipelineService()


@lru_cache
def get_long_term_memory_service() -> LongTermMemoryService:
    """Build the long-term memory service dependency for review routes."""

    return LongTermMemoryService()


@lru_cache
def get_graph_chat_concurrency_controller() -> GraphChatConcurrencyController:
    """Build the concurrency controller used to isolate graph-chat sessions."""

    return GraphChatConcurrencyController()


router = APIRouter(prefix="/api/ai")


@router.post("/explain")
def explain_graph_context(
    request: GraphExplanationRequest,
    service: GraphExplanationService = Depends(get_graph_explanation_service),
) -> dict[str, str]:
    """Return an explanation for the current graph context."""

    if not request.queryMode.strip():
        raise HTTPException(status_code=400, detail="queryMode is required.")

    return {"text": service.explain_graph_context(request.model_dump())}


@router.post("/query-graph")
def query_graph(
    request: GraphChatRequest,
    service: GraphChatService = Depends(get_graph_chat_service),
    concurrency: GraphChatConcurrencyController = Depends(get_graph_chat_concurrency_controller),
) -> dict[str, Any]:
    """Validate a graph-chat request and return the structured tool-grounded answer."""

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="question is required.")

    try:
        return concurrency.run(
            request.userId,
            request.sessionId,
            lambda: service.answer_graph_query(
                request.question,
                request.history,
                user_id=request.userId,
                session_id=request.sessionId,
            ),
        )
    except SessionLockTimeoutError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except GlobalConcurrencyTimeoutError as error:
        raise HTTPException(status_code=429, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/chat-sessions")
def list_chat_sessions(
    userId: str,
    limit: int = 30,
    service: PostgresSessionService = Depends(get_session_service),
) -> list[dict[str, Any]]:
    """List active chat sessions for one anonymous browser user."""

    if not str(userId or "").strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        service.delete_expired_sessions()
        return service.list_sessions(userId, limit=limit)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/chat-sessions/{session_id}/history")
def get_chat_session_history(
    session_id: str,
    userId: str,
    service: PostgresSessionService = Depends(get_session_service),
) -> dict[str, Any]:
    """Load the stored visible history for one active chat session."""

    if not str(userId or "").strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        service.delete_expired_sessions()
        return {
            "sessionId": session_id,
            "history": service.load_frontend_history_for_user(userId, session_id),
        }
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/memory-jobs/{job_id}")
def get_memory_job(
    job_id: str,
    userId: str,
    service: IngestionPipelineService = Depends(get_ingestion_pipeline_service),
) -> dict[str, Any]:
    """Return the current status for one queued long-term memory pipeline job."""

    if not str(userId or "").strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        job = service.get_job_for_user(job_id, userId)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    if not job:
        raise HTTPException(status_code=404, detail="Memory job was not found.")
    return job


@router.get("/memories/pending-review")
def list_pending_review_memories(
    userId: str,
    memoryType: str = "",
    limit: int = 30,
    service: LongTermMemoryService = Depends(get_long_term_memory_service),
) -> list[dict[str, Any]]:
    """List memories that need a user decision before they become reusable context."""

    if not str(userId or "").strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        return service.list_pending_review_memories(userId, memoryType, limit)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/memories/{memory_id}")
def get_memory_for_review(
    memory_id: str,
    userId: str,
    service: LongTermMemoryService = Depends(get_long_term_memory_service),
) -> dict[str, Any]:
    """Return one memory review item with evidence and warning context when present."""

    if not str(userId or "").strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        memory = service.get_memory_for_review(userId, memory_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    if not memory:
        raise HTTPException(status_code=404, detail="Memory was not found.")
    return memory


@router.post("/memories/{memory_id}/approve")
def approve_pending_memory(
    memory_id: str,
    request: MemoryReviewRequest,
    service: LongTermMemoryService = Depends(get_long_term_memory_service),
) -> dict[str, Any]:
    """Approve a pending-review memory after final backend validation."""

    if not request.userId.strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        return service.approve_pending_memory(request.userId, memory_id, confirmations=request.confirmations)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/memories/{memory_id}/reject")
def reject_pending_memory(
    memory_id: str,
    request: MemoryReviewRequest,
    service: LongTermMemoryService = Depends(get_long_term_memory_service),
) -> dict[str, Any]:
    """Reject a pending-review memory so it is not recalled as trusted context."""

    if not request.userId.strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        return service.reject_pending_memory(request.userId, memory_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/memories/{memory_id}/supersede")
def supersede_documented_memory(memory_id: str, request: MemoryReviewRequest,
                               service: LongTermMemoryService = Depends(get_long_term_memory_service)):
    """Reviewer replaces an attributed outcome with its later knowledge-base source."""
    try:
        return service.supersede_documented_memory(request.userId, memory_id, request.documentedSourceId)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
