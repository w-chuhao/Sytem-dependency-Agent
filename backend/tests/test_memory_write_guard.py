"""Tests for memory write guard behavior."""

from backend.app.services.graph_chat.memory_write_guard import MemoryWriteGuard


def test_memory_write_guard_accepts_graph_session_goal():
    """Verify memory write guard accepts graph session goal."""
    guard = MemoryWriteGuard()

    decision = guard.validate(
        {
            "conversationType": "graph_task",
            "memoryType": "session_goal",
            "text": "Find downstream impact for AUTH-SVC.",
            "confidence": 0.9,
            "entities": {"direction": "downstream"},
        }
    )

    assert decision.allowed is True
    assert decision.proposal["text"] == "Find downstream impact for AUTH-SVC."


def test_memory_write_guard_rejects_low_information_goal():
    """Verify memory write guard rejects low information goal."""
    guard = MemoryWriteGuard()

    decision = guard.validate(
        {
            "conversationType": "small_talk",
            "memoryType": "session_goal",
            "text": "hello",
            "confidence": 0.95,
        }
    )

    assert decision.allowed is False


def test_memory_write_guard_rejects_secret_like_text():
    """Verify memory write guard rejects secret like text."""
    guard = MemoryWriteGuard()

    decision = guard.validate(
        {
            "conversationType": "graph_task",
            "memoryType": "session_goal",
            "text": "Use password=abc123 for downstream impact.",
            "confidence": 0.95,
        }
    )

    assert decision.allowed is False


def test_memory_write_guard_normalizes_allowed_filter_values():
    """Verify memory write guard normalizes allowed filter values."""
    guard = MemoryWriteGuard()

    decision = guard.validate(
        {
            "conversationType": "graph_followup",
            "memoryType": "temporary_filter",
            "confidence": 0.8,
            "entities": {"direction": "downstream", "maxDepth": 99, "unknown": "ignored"},
        }
    )

    assert decision.allowed is True
    assert decision.proposal["entities"] == {"direction": "downstream", "maxDepth": 10}


def test_memory_write_guard_rejects_invalid_preference_values():
    """Verify memory write guard rejects invalid preference values."""
    guard = MemoryWriteGuard()

    decision = guard.validate(
        {
            "conversationType": "session_preference",
            "memoryType": "session_preference",
            "confidence": 0.8,
            "entities": {"detailLevel": "verbose"},
        }
    )

    assert decision.allowed is False


def test_memory_write_guard_rejects_mismatched_conversation_type():
    """Verify memory write guard rejects mismatched conversation type."""
    guard = MemoryWriteGuard()

    decision = guard.validate(
        {
            "conversationType": "small_talk",
            "memoryType": "temporary_filter",
            "confidence": 0.9,
            "entities": {"systemType": "External"},
        }
    )

    assert decision.allowed is False