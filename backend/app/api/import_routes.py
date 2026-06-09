from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from ..services.csv_import_service import CsvImportService


class CsvImportPayload(BaseModel):
    csvText: str = ""
    filename: str = ""
    apply: bool = False


def get_csv_import_service() -> CsvImportService:
    return CsvImportService()


router = APIRouter(prefix="/api/import")


# Entry point for structured dependency ingestion.
# This imports graph rows only; it does not chunk text or build embeddings.
@router.post("/csv")
async def import_csv(
    request: Request,
    service: CsvImportService = Depends(get_csv_import_service),
) -> dict[str, Any]:
    payload = await _read_import_payload(request)

    if not payload.csvText:
        raise HTTPException(status_code=400, detail="csvText is required.")

    result = service.import_dependencies(payload.model_dump())
    return {
        **result,
        "mode": "apply" if payload.apply else "preview",
    }


# Normalizes JSON or raw-text CSV import requests into one payload shape so the
# service can run the same preview/apply pipeline for both frontend uploads and
# direct text/csv API calls.
async def _read_import_payload(request: Request) -> CsvImportPayload:
    content_type = request.headers.get("content-type", "")

    if content_type.startswith("text/csv") or content_type.startswith("text/plain"):
        body = (await request.body()).decode("utf-8")
        return CsvImportPayload(
            csvText=body.strip(),
            filename=str(request.query_params.get("filename") or ""),
            apply=str(request.query_params.get("apply") or "").lower() == "true",
        )

    body = await request.json()
    return CsvImportPayload(
        csvText=str((body or {}).get("csvText") or "").strip(),
        filename=str((body or {}).get("filename") or ""),
        apply=bool((body or {}).get("apply")),
    )
