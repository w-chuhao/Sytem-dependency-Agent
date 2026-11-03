"""HTTP endpoints for categorized evidence uploads and memory promotion."""

from functools import lru_cache
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from ..services.evidence import EvidenceService


class EvidenceConfirmRequest(BaseModel):
    scopeId: str = "default-team"
    systemIds: list[str] = Field(default_factory=list)
    sections: list[dict[str, Any]] = Field(default_factory=list)


class EvidencePromotionRequest(BaseModel):
    userId: str = ""
    scopeId: str = "default-team"
    memoryType: str = ""
    title: str = ""
    summary: str = ""
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    systemIds: list[str] = Field(default_factory=list)
    sourceIds: list[str] = Field(default_factory=list)
    selectedReferences: list[dict[str, Any]] = Field(default_factory=list)


class EvidenceDraftRequest(BaseModel):
    scopeId: str = "default-team"
    sourceIds: list[str] = Field(default_factory=list)


class EvidenceSearchRequest(BaseModel):
    query: str
    scopeId: str = "default-team"
    systemIds: list[str] = Field(default_factory=list)
    sourceId: str | None = None
    filters: dict[str, str] = Field(default_factory=dict)
    limit: int = Field(default=5, ge=1, le=20)


@lru_cache
def get_evidence_service() -> EvidenceService:
    return EvidenceService()


router = APIRouter(prefix="/api/evidence")


@router.get("/categories")
def list_categories(service: EvidenceService = Depends(get_evidence_service)) -> list[dict[str, Any]]:
    return service.categories()


@router.get("/formats")
def evidence_formats(service: EvidenceService = Depends(get_evidence_service)) -> dict[str, Any]:
    return service.formats()


@router.get("/sources/{source_id}/preview")
def source_preview(source_id: str, scopeId: str = "default-team", service: EvidenceService = Depends(get_evidence_service)) -> dict[str, Any]:
    try:
        return service.source_preview(source_id, scopeId)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/jobs/{job_id}")
def get_evidence_job(job_id: str, scopeId: str = "default-team", service: EvidenceService = Depends(get_evidence_service)) -> dict[str, Any]:
    try:
        job = service.job_status(job_id, scopeId)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    if not job:
        raise HTTPException(status_code=404, detail="Evidence job was not found.")
    return job


@router.post("/uploads/preview")
async def preview_upload(
    userId: str = Form(...), scopeId: str = Form("default-team"), category: str = Form(""), file: UploadFile = File(...),
    service: EvidenceService = Depends(get_evidence_service),
) -> dict[str, Any]:
    try:
        return service.preview_upload(user_id=userId, scope_id=scopeId, category_slug=category, filename=file.filename or "upload", content_type=file.content_type or "", content=await file.read())
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/sources/{source_id}/confirm")
def confirm_source(source_id: str, request: EvidenceConfirmRequest, service: EvidenceService = Depends(get_evidence_service)) -> dict[str, Any]:
    try:
        return service.confirm(source_id, scope_id=request.scopeId, system_ids=request.systemIds, section_selections=request.sections)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/sources/{source_id}/memory-draft")
def generate_memory_draft(source_id: str, request: EvidenceDraftRequest, service: EvidenceService = Depends(get_evidence_service)) -> dict[str, Any]:
    try:
        return service.draft_memory(request.sourceIds or [source_id], scope_id=request.scopeId)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except RuntimeError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@router.post("/search")
def search_evidence(request: EvidenceSearchRequest, service: EvidenceService = Depends(get_evidence_service)) -> dict[str, Any]:
    try:
        return {"results": service.search(query=request.query, scope_id=request.scopeId, system_ids=request.systemIds, source_id=request.sourceId, filters=request.filters, limit=request.limit)}
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except RuntimeError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@router.post("/sources/{source_id}/promote")
def promote_source(source_id: str, request: EvidencePromotionRequest, service: EvidenceService = Depends(get_evidence_service)) -> dict[str, Any]:
    try:
        return service.promote(source_id, user_id=request.userId, scope_id=request.scopeId, memory_type=request.memoryType, title=request.title, summary=request.summary, confidence=request.confidence, system_ids=request.systemIds, source_ids=request.sourceIds, selected_references=request.selectedReferences)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
