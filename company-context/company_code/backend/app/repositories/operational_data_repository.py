"""Compile approved reporting operations into parameterized Postgres SELECTs."""

from typing import Any, Callable

from ..core.postgres import postgres_connection
from ..services.operational_data.catalog import validate_query
from ..services.operational_data.schemas import OperationalDataQueryArgs


# SQL expressions are backend-owned; model input can only select a validated key.
SOURCE_FIELDS = {
    "id": "source.id::text", "title": "source.title", "originalFilename": "source.original_filename",
    "status": "source.status", "createdAt": "source.created_at", "updatedAt": "source.updated_at",
}
JOB_FIELDS = {
    "id": "job.id::text", "sourceId": "job.source_id::text", "originalFilename": "source.original_filename",
    "status": "job.status", "stage": "job.stage", "attempts": "job.attempts", "recordCount": "job.record_count",
    "chunkCount": "job.chunk_count", "errorCount": "job.error_count", "errorMessage": "job.error_message",
    "updatedAt": "job.updated_at", "completedAt": "job.completed_at",
}
EVENT_FIELDS = {
    "id": "event.id::text", "sourceId": "event.source_id::text", "occurredAt": "event.occurred_at",
    "eventType": "event.event_type", "message": "event.message", "systemId": "event.system_id",
    "originalFilename": "source.original_filename",
}
METRIC_FIELDS = {
    "id": "metric.id::text", "sourceId": "metric.source_id::text", "observedAt": "metric.observed_at",
    "metricName": "metric.metric_name", "metricValue": "metric.metric_value", "systemId": "metric.system_id",
    "sourceName": "metric.source_name", "unit": "metric.unit", "originalFilename": "source.original_filename",
}
SQL_DATASETS = {
    "evidence_sources": ("evidence_sources source", SOURCE_FIELDS, "updatedAt"),
    "ingestion_jobs": ("evidence_ingestion_jobs job JOIN evidence_sources source ON source.id = job.source_id", JOB_FIELDS, "updatedAt"),
    "events": ("evidence_events event JOIN evidence_sources source ON source.id = event.source_id", EVENT_FIELDS, "occurredAt"),
    "metrics": ("evidence_metric_samples metric JOIN evidence_sources source ON source.id = metric.source_id", METRIC_FIELDS, "observedAt"),
}


def compile_query(query: OperationalDataQueryArgs, scope_id: str) -> tuple[str, dict, list[str]]:
    validate_query(query)
    if not scope_id.strip():
        raise ValueError("A team scope is required.")
    source, fields, default_sort = SQL_DATASETS[query.dataset]
    params: dict[str, Any] = {"scope_id": scope_id, "limit": query.limit + 1, "offset": query.offset}
    conditions = ["source.scope_id = %(scope_id)s", "source.status <> 'deleted'"]
    if query.dataset in {"events", "metrics"}:
        conditions.append("source.status = 'active'")
    for index, item in enumerate(query.filters):
        association = query.dataset == "evidence_sources" and item.field == "systemId"
        column = "systems.system_id" if association else fields[item.field]
        key = f"filter_{index}"
        if item.operator == "is_null":
            predicate = f"{column} IS {'NULL' if item.value else 'NOT NULL'}"
        else:
            params[key] = item.value
            placeholder = f"%({key})s"
            if item.operator == "in":
                predicate = f"{column} = ANY({placeholder})"
            elif item.operator == "contains":
                predicate = f"strpos(lower({column}), lower({placeholder})) > 0"
            else:
                operator = {"equals": "=", "gte": ">=", "lte": "<="}[item.operator]
                predicate = f"{column} {operator} {placeholder}"
        if association:
            predicate = f"EXISTS (SELECT 1 FROM evidence_source_systems systems WHERE systems.source_id = source.id AND {predicate})"
        conditions.append(predicate)
    group_clause = ""
    if query.aggregation:
        aggregation = query.aggregation
        columns = [*aggregation.groupBy, "value"]
        projections = [f'{fields[field]} AS "{field}"' for field in aggregation.groupBy]
        expression = "COUNT(*)" if aggregation.operation == "count" else f"{aggregation.operation.upper()}({fields[aggregation.field]})"
        projections.append(f'{expression} AS "value"')
        if aggregation.groupBy:
            group_clause = " GROUP BY " + ", ".join(fields[field] for field in aggregation.groupBy)
        default_order = [(field, "asc") for field in aggregation.groupBy]
        tie_fields = aggregation.groupBy
    else:
        columns = list(query.select or fields)
        projections = [f'{fields[field]} AS "{field}"' for field in columns]
        default_order = [(default_sort, "desc")]
        tie_fields = ["id"]
    order = [(item.field, item.direction) for item in query.orderBy] or default_order
    order += [(field, "asc") for field in tie_fields if field not in {name for name, _ in order}]
    order_parts = []
    for field, direction in order:
        expression = f'"{field}"' if query.aggregation else fields[field]
        order_parts.append(f"{expression} {direction.upper()} NULLS LAST")
    order_clause = " ORDER BY " + ", ".join(order_parts) if order_parts else ""
    sql = (f"SELECT {', '.join(projections)} FROM {source} WHERE {' AND '.join(conditions)}"
           f"{group_clause}{order_clause} LIMIT %(limit)s OFFSET %(offset)s")
    return sql, params, columns


class OperationalDataRepository:
    def __init__(self, connection_factory: Callable = postgres_connection):
        self.connection_factory = connection_factory

    def query(self, query: OperationalDataQueryArgs, scope_id: str) -> tuple[list[dict], list[str]]:
        sql, params, columns = compile_query(query, scope_id)
        with self.connection_factory() as connection:
            connection.execute("SET TRANSACTION READ ONLY")
            connection.execute("SET LOCAL statement_timeout = '5s'")
            connection.execute("SET LOCAL TIME ZONE 'UTC'")
            rows = connection.execute(sql, params).fetchall()
        return [dict(row) for row in rows], columns
