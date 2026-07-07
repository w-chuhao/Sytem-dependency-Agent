from typing import Any
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..services.ai_model import GraphExplanationService
from ..services.graph_chat import GraphChatService
from ..services.memory import LongTermMemoryPipelineService, LongTermMemoryService, PostgresSessionService
from ..services.shared.concurrency import (
    GlobalConcurrencyTimeoutError,
    GraphChatConcurrencyController,
    SessionLockTimeoutError,
)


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


# Validates user attribution for a memory review action.
class MemoryReviewRequest(BaseModel):
    userId: str = ""


# Builds the explanation service dependency for AI routes.
@lru_cache
def get_graph_explanation_service() -> GraphExplanationService:
    return GraphExplanationService()


# Builds the graph-chat service dependency for AI routes.
@lru_cache
def get_graph_chat_service() -> GraphChatService:
    return GraphChatService()


# Builds the durable session service dependency for chat session routes.
@lru_cache
def get_session_service() -> PostgresSessionService:
    return PostgresSessionService()


# Builds the long-term memory pipeline dependency for status routes.
@lru_cache
def get_memory_pipeline_service() -> LongTermMemoryPipelineService:
    return LongTermMemoryPipelineService()


# Builds the long-term memory service dependency for review routes.
@lru_cache
def get_long_term_memory_service() -> LongTermMemoryService:
    return LongTermMemoryService()


# Builds the concurrency controller used to isolate graph-chat sessions.
@lru_cache
def get_graph_chat_concurrency_controller() -> GraphChatConcurrencyController:
    return GraphChatConcurrencyController()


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
    concurrency: GraphChatConcurrencyController = Depends(get_graph_chat_concurrency_controller),
) -> dict[str, Any]:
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


# Lists active chat sessions for one anonymous browser user.
@router.get("/chat-sessions")
def list_chat_sessions(
    userId: str,
    limit: int = 30,
    service: PostgresSessionService = Depends(get_session_service),
) -> list[dict[str, Any]]:
    if not str(userId or "").strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        service.delete_expired_sessions()
        return service.list_sessions(userId, limit=limit)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


# Loads the stored visible history for one active chat session.
@router.get("/chat-sessions/{session_id}/history")
def get_chat_session_history(
    session_id: str,
    userId: str,
    service: PostgresSessionService = Depends(get_session_service),
) -> dict[str, Any]:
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


# Returns the current status for one queued long-term memory pipeline job.
@router.get("/memory-jobs/{job_id}")
def get_memory_job(
    job_id: str,
    userId: str,
    service: LongTermMemoryPipelineService = Depends(get_memory_pipeline_service),
) -> dict[str, Any]:
    if not str(userId or "").strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        job = service.get_job_for_user(job_id, userId)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    if not job:
        raise HTTPException(status_code=404, detail="Memory job was not found.")
    return job


# Lists memories that need a user decision before they become reusable context.
@router.get("/memories/pending-review")
def list_pending_review_memories(
    userId: str,
    memoryType: str = "",
    limit: int = 30,
    service: LongTermMemoryService = Depends(get_long_term_memory_service),
) -> list[dict[str, Any]]:
    if not str(userId or "").strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        return service.list_pending_review_memories(userId, memoryType, limit)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


# Returns one memory review item with evidence and warning context when present.
@router.get("/memories/{memory_id}")
def get_memory_for_review(
    memory_id: str,
    userId: str,
    service: LongTermMemoryService = Depends(get_long_term_memory_service),
) -> dict[str, Any]:
    if not str(userId or "").strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        memory = service.get_memory_for_review(userId, memory_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    if not memory:
        raise HTTPException(status_code=404, detail="Memory was not found.")
    return memory


# Approves a pending-review memory after final backend validation.
@router.post("/memories/{memory_id}/approve")
def approve_pending_memory(
    memory_id: str,
    request: MemoryReviewRequest,
    service: LongTermMemoryService = Depends(get_long_term_memory_service),
) -> dict[str, Any]:
    if not request.userId.strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        return service.approve_pending_memory(request.userId, memory_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


# Rejects a pending-review memory so it is not recalled as trusted context.
@router.post("/memories/{memory_id}/reject")
def reject_pending_memory(
    memory_id: str,
    request: MemoryReviewRequest,
    service: LongTermMemoryService = Depends(get_long_term_memory_service),
) -> dict[str, Any]:
    if not request.userId.strip():
        raise HTTPException(status_code=400, detail="userId is required.")

    try:
        return service.reject_pending_memory(request.userId, memory_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
