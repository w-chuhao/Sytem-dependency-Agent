"""Bounded arguments for the SQL-backed operational data fallback."""

from typing import Literal

from pydantic import BaseModel, Field


class OperationalDataFilterArgs(BaseModel):
    """One equality filter from the reporting-schema allowlist."""

    field: Literal["sourceId", "systemId", "status", "eventType", "metricName"]
    value: str = Field(min_length=1, max_length=200)


class OperationalDataQueryArgs(BaseModel):
    """Request one backend-built, scope-bound operational data read."""

    dataset: Literal["evidence_sources", "ingestion_jobs", "events", "metrics"]
    filters: list[OperationalDataFilterArgs] = Field(default_factory=list, max_length=3)
    limit: int = Field(default=25, ge=1, le=100)
