"""Shared field capabilities used by discovery and query validation."""

from datetime import datetime
import math

from .schemas import OperationalDataQueryArgs


DATASETS = {
    "evidence_sources": {
        "description": "Uploaded document metadata and ingestion lifecycle; content is searched separately.",
        "fields": {"id": "text", "title": "text", "originalFilename": "text", "status": "text",
                   "createdAt": "datetime", "updatedAt": "datetime"},
        "filterOnly": {"systemId": "text"},
    },
    "ingestion_jobs": {
        "description": "Evidence preparation/ingestion jobs, stages, retries and errors.",
        "fields": {"id": "text", "sourceId": "text", "originalFilename": "text", "status": "text",
                   "stage": "text", "attempts": "number", "recordCount": "number", "chunkCount": "number",
                   "errorCount": "number", "errorMessage": "text", "updatedAt": "datetime", "completedAt": "datetime"},
        "filterOnly": {},
    },
    "events": {
        "description": "Events extracted from uploaded evidence; not a live incident feed.",
        "fields": {"id": "text", "sourceId": "text", "occurredAt": "datetime", "eventType": "text",
                   "message": "text", "systemId": "text", "originalFilename": "text"},
        "filterOnly": {},
    },
    "metrics": {
        "description": "Metric samples extracted from uploads; not live monitoring. Compare matching names and units.",
        "fields": {"id": "text", "sourceId": "text", "observedAt": "datetime", "metricName": "text",
                   "metricValue": "number", "systemId": "text", "sourceName": "text", "unit": "text",
                   "originalFilename": "text"},
        "filterOnly": {},
    },
}
OPERATORS = {
    "text": ["equals", "in", "contains", "is_null"],
    "number": ["equals", "in", "gte", "lte", "is_null"],
    "datetime": ["equals", "gte", "lte", "is_null"],
}


def describe_datasets() -> dict:
    """Expose approved fields, not SQL, private tables or credentials."""
    return {
        name: {
            "description": definition["description"],
            "fields": {
                field: {"type": kind,
                        "operators": [op for op in OPERATORS[kind] if op != "is_null" or field not in definition["filterOnly"]],
                        "selectable": field in definition["fields"],
                        "aggregations": ["sum", "avg", "min", "max"] if kind == "number" else []}
                for field, kind in {**definition["fields"], **definition["filterOnly"]}.items()
            },
            "count": "Counts all matching records before pagination; groupBy accepts selectable fields.",
        }
        for name, definition in DATASETS.items()
    }


def validate_query(query: OperationalDataQueryArgs) -> None:
    """Reject unknown fields and type/operator mismatches before database access."""
    definition = DATASETS[query.dataset]
    fields = definition["fields"]
    filter_fields = {**fields, **definition["filterOnly"]}
    for item in query.filters:
        kind = filter_fields.get(item.field)
        if kind is None or item.operator not in OPERATORS[kind]:
            raise ValueError(f"Unsupported filter for {query.dataset}: {item.field}/{item.operator}.")
        if item.field in definition["filterOnly"] and item.operator == "is_null":
            raise ValueError("Association filters support equals, in and contains only.")
        if item.operator == "is_null":
            if not isinstance(item.value, bool):
                raise ValueError("is_null requires a boolean value.")
            continue
        values = item.value if item.operator == "in" else [item.value]
        if not isinstance(values, list) or not 1 <= len(values) <= 100:
            raise ValueError("in requires between 1 and 100 values.")
        for value in values:
            if kind == "number":
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                    raise ValueError(f"{item.field} requires finite numeric values.")
            elif not isinstance(value, str) or not value.strip() or len(value) > 2000:
                raise ValueError(f"{item.field} requires non-empty text of at most 2000 characters.")
            elif kind == "datetime":
                try:
                    datetime.fromisoformat(value.replace("Z", "+00:00"))
                except ValueError as error:
                    raise ValueError(f"{item.field} requires an ISO date or timestamp.") from error
    if any(field not in fields for field in query.select):
        raise ValueError("Unsupported selected field.")
    if len(set(query.select)) != len(query.select):
        raise ValueError("Selected fields must be unique.")
    sortable = set(fields)
    if query.aggregation:
        aggregation = query.aggregation
        if query.select:
            raise ValueError("Use aggregation groupBy instead of select for aggregated queries.")
        if any(field not in fields for field in aggregation.groupBy):
            raise ValueError("Unsupported grouping field.")
        if len(set(aggregation.groupBy)) != len(aggregation.groupBy):
            raise ValueError("Grouping fields must be unique.")
        if aggregation.operation == "count":
            if aggregation.field is not None:
                raise ValueError("count counts records; omit field.")
        elif fields.get(aggregation.field) != "number":
            raise ValueError("Numeric aggregation requires a numeric field.")
        if query.dataset == "metrics" and aggregation.operation != "count":
            for dimension in ("metricName", "unit"):
                constrained = any(f.field == dimension and f.operator == "equals" for f in query.filters)
                if dimension not in aggregation.groupBy and not constrained:
                    raise ValueError(f"Metric aggregation must group or equality-filter by {dimension}.")
        sortable = {*aggregation.groupBy, "value"}
    if any(item.field not in sortable for item in query.orderBy):
        raise ValueError("Unsupported sort field for this result shape.")
