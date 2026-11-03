"""Composable read-only operational queries and capability discovery."""

from typing import Any, override

from ...operational_data.service import OperationalDataService
from ...operational_data.catalog import describe_datasets
from ..run_context import AgentRunContext
from .operational_data_schemas import OperationalDataQueryArgs
from .tool_provider_base import ToolProvider, make_structured_tool, require_run_context


class OperationalDataToolProvider(ToolProvider):
    """Expose one bounded reporting-data read without accepting model-authored SQL."""

    @override
    def build_tools(self, context: AgentRunContext | None = None) -> list[Any]:
        def query_operational_data(
            dataset: str,
            filters: list[dict[str, Any]] | None = None,
            limit: int = 25,
            select: list[str] | None = None,
            orderBy: list[dict[str, str]] | None = None,
            aggregation: dict[str, Any] | None = None,
            offset: int = 0,
        ) -> dict[str, Any]:
            run_context = require_run_context(context)
            return OperationalDataService().query(
                dataset=dataset,
                scope_id=str(run_context.session_state.get("scopeId") or "default-team"),
                filters=filters or [],
                limit=limit,
                select=select or [], orderBy=orderBy or [], aggregation=aggregation, offset=offset,
            )

        def describe_data_capabilities() -> dict[str, Any]:
            """Describe supported data, fields and operations without reading records."""
            current = require_run_context(context)
            return {
                "datasets": describe_datasets(),
                "sources": {
                    "graph": "System IDs, names, types and AFFECTS topology. No ownership, procedures or live health fields.",
                    "documents": "searchUploadedEvidence retrieves documented facts; getEvidenceContext expands returned passages with citations.",
                    "memory": {"available": bool(current.user_id and current.long_term_memory_service),
                               "description": "Historical advisory context via recallLongTermMemory; not current topology or live state."},
                },
                "queryRules": ["Filters are ANDed; in matches any supplied value.",
                               "Use select for records or aggregation for count/sum/avg/min/max with optional groupBy.",
                               "Metric numeric aggregates must group or equality-filter by metricName and unit.",
                               "orderBy accepts result fields, or value for an aggregate. limit <= 100; offset <= 10000.",
                               "Use returned systemId/sourceId values to combine sources; arbitrary joins are unavailable.",
                               "Team scope is backend-owned. Discovery does not establish whether matching records exist."],
            }

        return [make_structured_tool(
            query_operational_data,
            name="queryOperationalData",
            description=(
                "Filter, select, sort, paginate or aggregate uploaded evidence_sources, ingestion_jobs, "
                "events or metrics. Call describeDataCapabilities when field support is unclear. "
                "Use directly for structured record questions. Aggregates cover all matches before pagination. "
                "Events and metrics are uploaded records, not live telemetry. SQL and scope overrides are forbidden."
            ),
            args_schema=OperationalDataQueryArgs,
        ), make_structured_tool(
            describe_data_capabilities,
            name="describeDataCapabilities",
            description="Discover approved datasets, fields, operators and source limitations when planning a query. Returns capability metadata, not factual evidence or raw database schema.",
        )]
