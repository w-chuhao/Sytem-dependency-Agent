"""Public, scoped search over uploaded evidence and active memory."""

from typing import Any
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..services.knowledge import KnowledgeSearchService


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    scopeId: str = "default-team"
    systemIds: list[str] = Field(default_factory=list)
    limit: int = Field(default=5, ge=1, le=20)


router = APIRouter(prefix="/api/knowledge")


@lru_cache
def get_knowledge_service() -> KnowledgeSearchService:
    return KnowledgeSearchService()


@router.post("/search")
def search_knowledge(request: KnowledgeSearchRequest,
                     service: KnowledgeSearchService = Depends(get_knowledge_service)) -> dict[str, Any]:
    try:
        return service.search(query=request.query, scope_id=request.scopeId,
                              system_ids=request.systemIds, limit=request.limit)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except RuntimeError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
