"""Tests for short term memory builder behavior."""

from backend.app.services.graph_chat.memory import ShortTermMemoryBuilder
from backend.app.services.graph_chat.memory import DEFAULT_SESSION_STATE


def test_short_term_memory_builder_stores_tool_facts_without_inferred_semantic_memory():
    """Verify short term memory builder stores tool facts without inferred semantic memory."""
    builder = ShortTermMemoryBuilder()
    response = {
        "status": "ok",
        "data": ["PAYMENT", "DB", "NOTIFICATION"],
        "references": [{"type": "system", "id": "ORDER"}],
        "evidence": [{"tool": "listAffectedSystems"}],
        "toolTrace": [
            {
                "tool": "listAffectedSystems",
                "status": "ok",
                "args": {"systemId": "ORDER"},
                "result": {"kind": "array", "count": 3, "sample": ["PAYMENT", "DB", "NOTIFICATION"]},
            }
        ],
    }

    update = builder.build({}, "What systems are affected by ORDER with propagate=true?", response)

    assert update.state["currentGoal"] is None
    assert update.state["selectedSystems"] == ["ORDER"]
    assert update.state["visitedSystemIds"] == ["ORDER"]
    assert update.state["temporaryFilters"] == DEFAULT_SESSION_STATE["temporaryFilters"]
    assert update.state["lastToolResults"][0]["tool"] == "listAffectedSystems"
    assert update.state["lastResultSet"] == {
        "sourceTool": "listAffectedSystems",
        "resultType": "systems",
        "systemIds": ["PAYMENT", "DB", "NOTIFICATION"],
        "count": 3,
        "createdFromQuestion": None,
    }
    assert update.state["references"] == [{"type": "system", "id": "ORDER"}]
    assert update.state["evidence"] == [{"tool": "listAffectedSystems"}]


def test_short_term_memory_builder_does_not_infer_filters_or_preferences_from_raw_text():
    """Verify short term memory builder does not infer filters or preferences from raw text."""
    builder = ShortTermMemoryBuilder()

    update = builder.build(
        {},
        "Show upstream root cause for only Internal systems up to 3 levels, simple terms and include Cypher",
        {"status": "ok", "toolTrace": []},
    )

    assert update.state["temporaryFilters"] == DEFAULT_SESSION_STATE["temporaryFilters"]
    assert update.state["sessionPreferences"] == DEFAULT_SESSION_STATE["sessionPreferences"]


def test_short_term_memory_builder_stores_full_previous_result_set_from_graph_nodes():
    """Verify short term memory builder stores full previous result set from graph nodes."""
    builder = ShortTermMemoryBuilder()

    update = builder.build(
        {},
        "Show downstream graph for ORDER",
        {
            "status": "ok",
            "data": {
                "nodes": [
                    {"id": "ORDER"},
                    {"id": "PAYMENT"},
                    {"id": "NOTIFICATION"},
                ],
                "edges": [],
            },
            "toolTrace": [{"tool": "getDownstreamGraph", "status": "ok", "args": {"systemId": "ORDER"}, "result": {}}],
        },
    )

    assert update.state["lastResultSet"]["sourceTool"] == "getDownstreamGraph"
    assert update.state["lastResultSet"]["systemIds"] == ["ORDER", "PAYMENT", "NOTIFICATION"]
    assert "Previous result set: 3 systems from getDownstreamGraph." in update.state["recentContext"]


def test_short_term_memory_builder_extracts_previous_result_set_from_grouped_tool_data():
    """Verify short term memory builder extracts previous result set from grouped tool data."""
    builder = ShortTermMemoryBuilder()

    update = builder.build(
        {},
        "Split them by internal and external",
        {
            "status": "ok",
            "data": {
                "groups": [
                    {"systemType": "External", "systems": ["PAYMENT"], "count": 1},
                    {"systemType": "Internal", "systems": ["ORDER", "DB"], "count": 2},
                ],
                "count": 3,
            },
            "toolTrace": [{"tool": "groupSystemsByType", "status": "ok", "args": {}, "result": {}}],
        },
    )

    assert update.state["lastResultSet"]["sourceTool"] == "groupSystemsByType"
    assert update.state["lastResultSet"]["systemIds"] == ["PAYMENT", "ORDER", "DB"]


def test_short_term_memory_builder_stores_pending_clarification():
    """Verify short term memory builder stores pending clarification."""
    builder = ShortTermMemoryBuilder()

    update = builder.build(
        {},
        "Show auth svc",
        {
            "status": "needs_clarification",
            "answer": "Please confirm whether you meant AUTH-SVC.",
            "toolTrace": [],
        },
    )

    assert update.state["pendingClarification"] == "Please confirm whether you meant AUTH-SVC."


def test_short_term_memory_builder_caps_recent_context_and_tool_results():
    """Verify short term memory builder caps recent context and tool results."""
    builder = ShortTermMemoryBuilder()
    current_state = {
        **DEFAULT_SESSION_STATE,
        "recentContext": [f"context {index}" for index in range(8)],
        "lastToolResults": [{"tool": f"oldTool{index}"} for index in range(8)],
    }
    response = {
        "status": "ok",
        "toolTrace": [
            {"tool": f"tool{index}", "status": "ok", "args": {"systemId": f"SVC-{index}"}, "result": {"count": index}}
            for index in range(8)
        ],
    }

    update = builder.build(current_state, "impact for downstream systems", response)

    assert len(update.state["recentContext"]) == 6
    assert len(update.state["lastToolResults"]) == 5
    assert update.state["lastToolResults"][0]["tool"] == "tool3"
    assert update.state["selectedSystems"][-1] == "SVC-7"


def test_short_term_memory_builder_redacts_sensitive_values():
    """Verify short term memory builder redacts sensitive values."""
    builder = ShortTermMemoryBuilder()

    update = builder.build(
        {},
        "Neo4j password=abc123 and POSTGRES_DSN=postgresql://user:pass@localhost/db",
        {"status": "ok", "toolTrace": []},
    )

    assert update.state["currentGoal"] is None
    assert "abc123" not in str(update.state)
    assert "user:pass" not in str(update.state)


def test_short_term_memory_builder_ignores_small_talk():
    """Verify short term memory builder ignores small talk."""
    builder = ShortTermMemoryBuilder()

    update = builder.build({}, "hello", {"status": "ok", "toolTrace": []})

    assert update.state["currentGoal"] is None
    assert update.state["recentContext"] == []


def test_short_term_memory_builder_ignores_non_domain_chatter():
    """Verify short term memory builder ignores non domain chatter."""
    builder = ShortTermMemoryBuilder()

    update = builder.build({}, "small talk check", {"status": "ok", "toolTrace": []})

    assert update.state["currentGoal"] is None
    assert update.state["recentContext"] == []


def test_short_term_memory_builder_applies_validated_session_goal_proposal():
    """Verify short term memory builder applies validated session goal proposal."""
    builder = ShortTermMemoryBuilder()

    update = builder.build(
        {},
        "hello",
        {
            "status": "ok",
            "toolTrace": [
                {
                    "tool": "proposeSessionMemoryUpdate",
                    "status": "ok",
                    "args": {"memoryType": "session_goal"},
                    "result": {"status": "proposed"},
                }
            ],
        },
        [{"memoryType": "session_goal", "text": "Find downstream impact for AUTH-SVC.", "confidence": 0.9}],
    )

    assert update.state["currentGoal"] == "Find downstream impact for AUTH-SVC."
    assert "Current goal: Find downstream impact for AUTH-SVC." in update.state["recentContext"]


def test_short_term_memory_builder_applies_validated_filter_and_preference_proposals():
    """Verify short term memory builder applies validated filter and preference proposals."""
    builder = ShortTermMemoryBuilder()

    update = builder.build(
        {},
        "same thing",
        {"status": "ok", "toolTrace": []},
        [
            {"memoryType": "temporary_filter", "entities": {"direction": "downstream", "maxDepth": 2}},
            {"memoryType": "session_preference", "entities": {"detailLevel": "short"}},
        ],
    )

    assert update.state["temporaryFilters"]["direction"] == "downstream"
    assert update.state["temporaryFilters"]["maxDepth"] == 2
    assert update.state["sessionPreferences"]["detailLevel"] == "short"
