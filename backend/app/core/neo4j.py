"""Core application wiring for neo4j."""

from neo4j import GraphDatabase

from .config import Settings, get_settings


_driver = None


# Creates or reuses the shared Neo4j driver for database access.
def get_driver(settings: Settings | None = None):
    """Return driver."""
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


# Opens a Neo4j session from the shared driver.
def get_session():
    """Return session."""
    return get_driver().session()


# Closes the shared Neo4j driver during application shutdown.
def close_driver() -> None:
    """Perform close driver."""
    global _driver

    if _driver is not None:
        _driver.close()
        _driver = None