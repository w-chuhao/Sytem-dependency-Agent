"""Public query contract: values are data, never database expressions."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat, StrictInt, StrictStr


class QueryModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class OperationalDataFilterArgs(QueryModel):
    field: str = Field(min_length=1, max_length=60)
    operator: Literal["equals", "in", "contains", "gte", "lte", "is_null"] = "equals"
    value: StrictStr | StrictInt | StrictFloat | StrictBool | list[StrictStr | StrictInt | StrictFloat] | None = None


class OrderBy(QueryModel):
    field: str = Field(min_length=1, max_length=60)
    direction: Literal["asc", "desc"] = "desc"


class Aggregation(QueryModel):
    operation: Literal["count", "sum", "avg", "min", "max"]
    field: str | None = None
    groupBy: list[str] = Field(default_factory=list, max_length=3)


class OperationalDataQueryArgs(QueryModel):
    dataset: Literal["evidence_sources", "ingestion_jobs", "events", "metrics"]
    filters: list[OperationalDataFilterArgs] = Field(default_factory=list, max_length=10)
    select: list[str] = Field(default_factory=list, max_length=20)
    orderBy: list[OrderBy] = Field(default_factory=list, max_length=3)
    aggregation: Aggregation | None = None
    limit: int = Field(default=25, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=10000)
