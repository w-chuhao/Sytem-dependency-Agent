"""Return bounded, JSON-safe results with explicit query coverage."""

from fastapi.encoders import jsonable_encoder

from ...repositories.operational_data_repository import OperationalDataRepository
from .catalog import DATASETS, validate_query
from .schemas import OperationalDataQueryArgs


class OperationalDataService:
    def __init__(self, repository=None):
        self.repository = repository or OperationalDataRepository()

    def query(self, *, scope_id: str, **arguments) -> dict:
        query = OperationalDataQueryArgs.model_validate(arguments)
        validate_query(query)
        rows, columns = self.repository.query(query, scope_id)
        has_more = len(rows) > query.limit
        rows = rows[:query.limit]
        return jsonable_encoder({
            "dataset": query.dataset, "rows": rows, "columns": columns, "count": len(rows),
            "rowCount": len(rows), "hasMore": has_more, "truncated": has_more,
            "nextOffset": query.offset + query.limit if has_more and query.offset + query.limit <= 10000 else None,
            "appliedQuery": query.model_dump(), "scopeId": scope_id,
            "source": "uploaded_operational_records", "description": DATASETS[query.dataset]["description"],
            "aggregationScope": "all_matching_records" if query.aggregation else None,
            "limitations": ["Pagination reflects current stored records, not a snapshot across calls.",
                             "Uploaded events and metrics do not establish current live health."],
        })
