"""Core application wiring for postgres."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from .config import get_settings


# Opens short-lived Postgres connections for memory repositories.
@contextmanager
def postgres_connection() -> Iterator[Any]:
    """Perform postgres connection."""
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