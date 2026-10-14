"""Structured queries must remain scoped, composable and faithful to coverage."""

from contextlib import contextmanager
from datetime import datetime, timezone
import re
import sqlite3
from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.app.repositories.operational_data_repository import SQL_DATASETS, OperationalDataRepository, compile_query
from backend.app.services.operational_data.catalog import DATASETS, describe_datasets, validate_query
from backend.app.services.operational_data.schemas import OperationalDataQueryArgs
from backend.app.services.operational_data.service import OperationalDataService
from backend.app.services.ai_agent.run_context import AgentRunContext, record_tool_result
from backend.app.services.ai_agent.tools.operational_data import OperationalDataToolProvider
from backend.app.services.ai_agent.tools.evidence_search import EvidenceSearchToolProvider
from backend.app.services.ai_agent.tool_execution_guard import ToolExecutionGuard
from backend.app.services.evidence.context import EvidenceContextService
from backend.app.repositories.evidence_repository import EvidenceRepository
from backend.app.services.graph import GraphToolResultSummarizer


def query(**kwargs):
    return OperationalDataQueryArgs.model_validate(kwargs)


def test_catalog_fields_match_executable_datasets():
    catalog = describe_datasets()
    for name, definition in DATASETS.items():
        assert set(SQL_DATASETS[name][1]) == set(definition["fields"])
        for field, descriptor in catalog[name]["fields"].items():
            assert descriptor["selectable"] == (field in SQL_DATASETS[name][1])
    assert "is_null" not in catalog["evidence_sources"]["fields"]["systemId"]["operators"]


@pytest.mark.parametrize("arguments", [
    {"dataset": "secrets"},
    {"dataset": "events", "sql": "SELECT * FROM secrets"},
    {"dataset": "events", "scopeId": "other-team"},
    {"dataset": "events", "select": ["password"]},
    {"dataset": "events", "orderBy": [{"field": "id; DROP TABLE evidence_sources"}]},
    {"dataset": "events", "filters": [{"field": "status", "value": "failed"}]},
    {"dataset": "events", "filters": [{"field": "occurredAt", "operator": "gte", "value": "yesterday"}]},
    {"dataset": "events", "filters": [{"field": "systemId", "operator": "in", "value": "ABC"}]},
    {"dataset": "events", "filters": [{"field": "systemId", "operator": "in", "value": []}]},
    {"dataset": "events", "filters": [{"field": "systemId", "operator": "in", "value": ["ABC"] * 101}]},
    {"dataset": "events", "filters": [{"field": "systemId", "operator": "is_null", "value": "true"}]},
    {"dataset": "metrics", "filters": [{"field": "metricValue", "operator": "gte", "value": True}]},
    {"dataset": "metrics", "filters": [{"field": "metricValue", "operator": "gte", "value": float("nan")}]},
    {"dataset": "events", "aggregation": {"operation": "sum", "field": "message"}},
    {"dataset": "events", "aggregation": {"operation": "count", "groupBy": ["sql"]}},
    {"dataset": "events", "aggregation": {"operation": "count"}, "select": ["id"]},
    {"dataset": "events", "aggregation": {"operation": "count"}, "orderBy": [{"field": "id"}]},
    {"dataset": "events", "aggregation": {"operation": "count", "field": "id"}},
    {"dataset": "events", "offset": 10001},
    {"dataset": "events", "limit": 101},
])
def test_invalid_queries_are_rejected_before_database_access(arguments):
    decision = ToolExecutionGuard().validate("queryOperationalData", object(), arguments)
    assert not decision.allowed
    assert decision.error_type == "invalid_tool_args"


def test_filters_are_parameters_and_scope_cannot_be_overridden():
    attack = "ABC' OR TRUE; --"
    sql, params, columns = compile_query(query(
        dataset="events", filters=[{"field": "systemId", "operator": "in", "value": [attack, "DEF"]},
                                   {"field": "occurredAt", "operator": "gte", "value": "2026-09-01"}],
        select=["id", "sourceId", "message"], orderBy=[{"field": "occurredAt", "direction": "asc"}],
    ), "team-a")
    assert attack not in sql
    assert params["filter_0"] == [attack, "DEF"]
    assert "source.scope_id = %(scope_id)s" in sql
    assert "source.status = 'active'" in sql
    assert "event.system_id = ANY(%(filter_0)s)" in sql
    assert "event.id::text ASC" in sql
    assert columns == ["id", "sourceId", "message"]
    assert params["scope_id"] == "team-a"


def test_count_groups_cover_all_matching_rows_before_limit():
    # Execute the generated relational query; only placeholder syntax changes.
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.executescript("""
        CREATE TABLE evidence_sources (id TEXT, scope_id TEXT, status TEXT);
        CREATE TABLE evidence_ingestion_jobs (id TEXT, source_id TEXT, status TEXT, stage TEXT);
        INSERT INTO evidence_sources VALUES ('a', 'team-a', 'active'), ('b', 'team-b', 'active'), ('c', 'team-a', 'deleted');
    """)
    connection.executemany("INSERT INTO evidence_ingestion_jobs VALUES (?, ?, ?, ?)",
                          [(str(i), "a", "failed", "extraction") for i in range(160)] +
                          [("other", "b", "failed", "extraction"), ("deleted", "c", "failed", "extraction"),
                           ("ok", "a", "completed", "extraction"), ("parse", "a", "failed", "parsing")])
    sql, params, _ = compile_query(query(dataset="ingestion_jobs", filters=[{"field": "status", "value": "failed"}],
                                       aggregation={"operation": "count", "groupBy": ["stage"]}, limit=1,
                                       orderBy=[{"field": "value", "direction": "desc"}]), "team-a")
    rows = connection.execute(re.sub(r"%\((\w+)\)s", r":\1", sql), params).fetchall()
    assert [dict(row) for row in rows] == [{"stage": "extraction", "value": 160}, {"stage": "parsing", "value": 1}]
    connection.close()


def test_metric_aggregation_requires_consistent_measures_and_units():
    with pytest.raises(ValueError, match="metricName"):
        validate_query(query(dataset="metrics", aggregation={"operation": "avg", "field": "metricValue"}))
    sql, _, _ = compile_query(query(dataset="metrics", aggregation={"operation": "avg", "field": "metricValue",
                                                                    "groupBy": ["metricName", "unit"]}), "team-a")
    assert "AVG(metric.metric_value)" in sql
    assert "GROUP BY metric.metric_name, metric.unit" in sql


def test_pagination_and_json_serialization_preserve_coverage():
    repository = SimpleNamespace(query=lambda *_: ([{"id": uuid4(), "updatedAt": datetime.now(timezone.utc)}] * 3, ["id", "updatedAt"]))
    result = OperationalDataService(repository).query(scope_id="team-a", dataset="evidence_sources", limit=2)
    assert result["count"] == 2 and result["hasMore"] and result["nextOffset"] == 2
    assert isinstance(result["rows"][0]["id"], str)
    assert isinstance(result["rows"][0]["updatedAt"], str)
    assert GraphToolResultSummarizer().summarize(result) == result


def test_repository_sets_read_only_and_timeout_before_select():
    calls = []
    class Connection:
        def execute(self, sql, params=None):
            calls.append((sql, params))
            return SimpleNamespace(fetchall=lambda: [])
    @contextmanager
    def connect():
        yield Connection()
    OperationalDataRepository(connect).query(query(dataset="events"), "team-a")
    assert calls[0][0] == "SET TRANSACTION READ ONLY"
    assert "statement_timeout" in calls[1][0]
    assert calls[-1][0].startswith("SELECT")


def test_tool_invocation_accepts_nested_schema_and_backend_owned_scope(monkeypatch):
    captured = {}
    def run_query(_self, **arguments):
        captured.update(arguments)
        parsed = OperationalDataQueryArgs.model_validate({k: v for k, v in arguments.items() if k != "scope_id"})
        validate_query(parsed)
        return {"rows": [{"stage": "parsing", "value": 3}], "count": 1}
    monkeypatch.setattr(OperationalDataService, "query", run_query)
    context = AgentRunContext(None, None, "Count failed jobs", session_state={"scopeId": "team-a"})
    tools = {tool.name: tool for tool in OperationalDataToolProvider().build_tools(context)}
    result = tools["queryOperationalData"].invoke({"dataset": "ingestion_jobs", "filters": [{"field": "status", "value": "failed"}],
                                                 "aggregation": {"operation": "count", "groupBy": ["stage"]}})
    assert captured["scope_id"] == "team-a" and result["rows"][0]["value"] == 3
    catalog = tools["describeDataCapabilities"].invoke({})
    assert not catalog["sources"]["memory"]["available"]
    record_tool_result(context, GraphToolResultSummarizer(), "describeDataCapabilities", {}, catalog, "Discover fields")
    assert context.last_tool_data is None and context.evidence == []
    assert context.tool_trace[0]["tool"] == "describeDataCapabilities"


def test_context_query_is_active_scoped_and_stays_in_same_source():
    class Repository(EvidenceRepository):
        def __init__(self):
            pass
        def _rows(self, sql, params):
            self.sql, self.params = sql, params
            return []
    repository = Repository()
    result = EvidenceContextService(repository).get_context(chunk_id=str(uuid4()), scope_id="team-a", window=2)
    assert result["results"] == []
    assert "source.scope_id = %(scope_id)s" in repository.sql
    assert "source.status = 'active'" in repository.sql
    assert "chunk.source_id = anchor.source_id" in repository.sql
    assert "left(chunk.chunk_text, 8000)" in repository.sql
    assert repository.params["scope_id"] == "team-a"


def test_context_tool_requires_retrieved_id_and_preserves_citations(monkeypatch):
    chunk_id, neighbor_id, source_id = str(uuid4()), str(uuid4()), str(uuid4())
    context = AgentRunContext(None, None, "Explain this passage", session_state={"scopeId": "team-a"})
    tool = next(t for t in EvidenceSearchToolProvider().build_tools(context) if t.name == "getEvidenceContext")
    with pytest.raises(ValueError, match="returned by evidence retrieval"):
        tool.invoke({"chunkId": chunk_id})
    context.references.append({"chunkId": chunk_id})
    def get_context(_self, **args):
        assert args["scope_id"] == "team-a"
        return {"results": [{"chunkId": neighbor_id, "sourceId": source_id, "citation": "[Manual p2]", "text": "A procedure."}], "count": 1}
    monkeypatch.setattr(EvidenceContextService, "get_context", get_context)
    result = tool.invoke({"chunkId": chunk_id})
    assert result["results"][0]["citation"] == "[Manual p2]"
    assert context.references[-1]["sourceId"] == source_id
