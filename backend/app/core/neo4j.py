from neo4j import GraphDatabase

from .config import Settings, get_settings


_driver = None


def get_driver(settings: Settings | None = None):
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
    return get_driver().session()


def close_driver() -> None:
    global _driver

    if _driver is not None:
        _driver.close()
        _driver = None
