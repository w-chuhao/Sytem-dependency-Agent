"""Service-layer logic for concurrency."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from threading import BoundedSemaphore, Lock
from typing import TypeVar

from ...core.config import get_settings


T = TypeVar("T")


class SessionLockTimeoutError(TimeoutError):
    """Encapsulates session lock timeout error behavior."""
    pass


class GlobalConcurrencyTimeoutError(TimeoutError):
    """Encapsulates global concurrency timeout error behavior."""
    pass


@dataclass
class _LockEntry:
    """Encapsulates lock entry behavior."""
    lock: Lock
    users: int = 0


class SessionLockManager:
    """Encapsulates session lock manager behavior."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self._guard = Lock()
        self._locks: dict[str, _LockEntry] = {}

    @contextmanager
    def acquire(self, user_id: str, session_id: str, timeout_seconds: float) -> Iterator[None]:
        """Perform acquire."""
        key = self._key(user_id, session_id)
        entry = self._entry_for(key)
        acquired = entry.lock.acquire(timeout=max(0.0, float(timeout_seconds)))
        if not acquired:
            self._release_entry(key)
            raise SessionLockTimeoutError("This chat session is already processing another request.")
        try:
            yield
        finally:
            entry.lock.release()
            self._release_entry(key)

    def _entry_for(self, key: str) -> _LockEntry:
        """Internal helper for entry for."""
        with self._guard:
            entry = self._locks.get(key)
            if not entry:
                entry = _LockEntry(lock=Lock())
                self._locks[key] = entry
            entry.users += 1
            return entry

    def _release_entry(self, key: str) -> None:
        """Internal helper for release entry."""
        with self._guard:
            entry = self._locks.get(key)
            if not entry:
                return
            entry.users -= 1
            if entry.users <= 0:
                self._locks.pop(key, None)

    def _key(self, user_id: str, session_id: str) -> str:
        """Internal helper for key."""
        return f"{str(user_id or '').strip()}:{str(session_id or '').strip()}"


class ConcurrencyLimiter:
    """Encapsulates concurrency limiter behavior."""
    def __init__(self, limit: int):
        """Internal helper for initialize the instance."""
        self._semaphore = BoundedSemaphore(max(1, int(limit)))

    @contextmanager
    def acquire(self, timeout_seconds: float) -> Iterator[None]:
        """Perform acquire."""
        acquired = self._semaphore.acquire(timeout=max(0.0, float(timeout_seconds)))
        if not acquired:
            raise GlobalConcurrencyTimeoutError("Too many graph-chat requests are running. Try again shortly.")
        try:
            yield
        finally:
            self._semaphore.release()


class GraphChatConcurrencyController:
    """Encapsulates graph chat concurrency controller behavior."""
    def __init__(
        self,
        session_locks: SessionLockManager | None = None,
        graph_chat_limiter: ConcurrencyLimiter | None = None,
    ):
        """Internal helper for initialize the instance."""
        settings = get_settings()
        self.session_locks = session_locks or SessionLockManager()
        self.graph_chat_limiter = graph_chat_limiter or ConcurrencyLimiter(settings.max_concurrent_graph_chat_requests)
        self.session_lock_timeout_seconds = settings.session_lock_timeout_seconds
        self.graph_chat_timeout_seconds = settings.graph_chat_concurrency_timeout_seconds

    def run(self, user_id: str, session_id: str, action: Callable[[], T]) -> T:
        """Perform run."""
        with self.session_locks.acquire(user_id, session_id, self.session_lock_timeout_seconds):
            with self.graph_chat_limiter.acquire(self.graph_chat_timeout_seconds):
                return action()