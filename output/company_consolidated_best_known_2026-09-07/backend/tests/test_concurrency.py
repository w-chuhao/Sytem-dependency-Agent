"""Tests for concurrency behavior."""

import threading

import pytest

from backend.app.services.shared.concurrency import (
    ConcurrencyLimiter,
    GlobalConcurrencyTimeoutError,
    GraphChatConcurrencyController,
    SessionLockManager,
    SessionLockTimeoutError,
)


def test_session_lock_manager_blocks_same_session_while_allowing_different_session():
    """Verify session lock manager blocks same session while allowing different session."""
    manager = SessionLockManager()

    with manager.acquire("user-1", "session-1", timeout_seconds=0.1):
        with pytest.raises(SessionLockTimeoutError):
            with manager.acquire("user-1", "session-1", timeout_seconds=0):
                pass
        with manager.acquire("user-1", "session-2", timeout_seconds=0):
            pass


def test_concurrency_limiter_times_out_when_capacity_is_full():
    """Verify concurrency limiter times out when capacity is full."""
    limiter = ConcurrencyLimiter(1)

    with limiter.acquire(timeout_seconds=0.1):
        with pytest.raises(GlobalConcurrencyTimeoutError):
            with limiter.acquire(timeout_seconds=0):
                pass


def test_graph_chat_concurrency_controller_serializes_same_session():
    """Verify graph chat concurrency controller serializes same session."""
    controller = GraphChatConcurrencyController(
        session_locks=SessionLockManager(),
        graph_chat_limiter=ConcurrencyLimiter(2),
    )
    controller.session_lock_timeout_seconds = 0
    controller.graph_chat_timeout_seconds = 0.1
    entered = threading.Event()
    release = threading.Event()
    errors = []

    def hold_session():
        """Perform hold session."""
        controller.run(
            "user-1",
            "session-1",
            lambda: (entered.set(), release.wait(timeout=1))[0],
        )

    thread = threading.Thread(target=hold_session)
    thread.start()
    assert entered.wait(timeout=1)
    try:
        with pytest.raises(SessionLockTimeoutError):
            controller.run("user-1", "session-1", lambda: None)
    except Exception as error:
        errors.append(error)
        raise
    finally:
        release.set()
        thread.join(timeout=1)

    assert errors == []