"""Shared Neo4j driver and session helpers."""

from neo4j import GraphDatabase

from .config import Settings, get_settings


_driver = None


def get_driver(settings: Settings | None = None):
    """Create or reuse the shared Neo4j driver for database access."""

    global _driver

    if _driver is None:
        resolved_settings = settings or get_settings()

        if not all(
            [
                resolved_settings.neo4j_uri,
                resolved_settings.neo4j_user,
                resolved_settings.neo4j_password,
            ]
        ):
            raise RuntimeError("NEO4J_URI, NEO4J_USER, and NEO4J_PASSWORD are required.")

        _driver = GraphDatabase.driver(
            resolved_settings.neo4j_uri,
            auth=(resolved_settings.neo4j_user, resolved_settings.neo4j_password),
        )

    return _driver


def get_session():
    """Open a Neo4j session from the shared driver."""

    return get_driver().session()


def close_driver() -> None:
    """Close the shared Neo4j driver during application shutdown."""

    global _driver

    if _driver is not None:
        _driver.close()
        _driver = None
