"""Short-lived Postgres connection helper for repository operations."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from .config import get_settings


@contextmanager
def postgres_connection() -> Iterator[Any]:
    """Open a short-lived Postgres connection for memory repositories."""

    dsn = get_settings().postgres_dsn.strip()
    if not dsn:
        raise RuntimeError("POSTGRES_DSN is not configured.")

    try:
        import psycopg
        from psycopg.rows import dict_row
    except ImportError as error:
        raise RuntimeError("psycopg is required for Postgres memory storage.") from error

    with psycopg.connect(dsn, row_factory=dict_row) as connection:
        yield connection
