"""Read-only fallback for operational data not covered by exact agent tools."""

from typing import Any, override

from ...evidence import EvidenceService
from ..run_context import AgentRunContext
from .operational_data_schemas import OperationalDataQueryArgs
from .tool_provider_base import ToolProvider, make_structured_tool, require_run_context


class OperationalDataToolProvider(ToolProvider):
    """Expose one bounded reporting-data read without accepting model-authored SQL."""

    @override
    def build_tools(self, context: AgentRunContext | None = None) -> list[Any]:
        def query_operational_data(
            dataset: str,
            filters: list[dict[str, str]] | None = None,
            limit: int = 25,
        ) -> dict[str, Any]:
            run_context = require_run_context(context)
            rows = EvidenceService().read_operational_data(
                dataset=dataset,
                scope_id=str(run_context.session_state.get("scopeId") or "default-team"),
                filters=filters or [],
                limit=limit,
            )
            return {"dataset": dataset, "rows": rows, "count": len(rows)}

        return [make_structured_tool(
            query_operational_data,
            name="queryOperationalData",
            description=(
                "Run one backend-built, read-only operational data query over the allowlisted "
                "evidence_sources, ingestion_jobs, events, or metrics datasets. Use only after "
                "the exact evidence, memory, and graph tools cannot answer the question. It never "
                "accepts SQL and always enforces the current team scope."
            ),
            args_schema=OperationalDataQueryArgs,
        )]
