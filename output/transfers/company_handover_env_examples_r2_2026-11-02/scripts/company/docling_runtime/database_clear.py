"""Explicit record clearing in the app's existing Postgres and Neo4j databases."""
TABLES = (
    'agent_sessions', 'session_events', 'session_state', 'user_preferences',
    'long_term_memories', 'long_term_memory_ingestion_jobs', 'long_term_memory_sources',
    'long_term_memory_chunks', 'long_term_memory_pipeline_evaluations',
    'evidence_sources', 'evidence_source_systems', 'evidence_ingestion_jobs',
    'evidence_chunks', 'evidence_events', 'evidence_metric_samples',
    'evidence_memory_promotions', 'long_term_memory_evidence_links',
)


def clear_records(connection, graph):
    """Keep definitions/category seeds; refuse foreign-key cascades outside the list."""
    from psycopg import sql
    # Authenticate graph access before committing any SQL clearing.
    graph.run('RETURN 1 AS ready').consume()
    with connection.cursor() as cursor:
        cursor.execute('SELECT tablename FROM pg_tables WHERE schemaname = %s AND tablename = ANY(%s)', ('public', list(TABLES)))
        names = [row[0] for row in cursor.fetchall()]
        if names:
            targets = sql.SQL(', ').join(sql.SQL('ONLY {}').format(sql.Identifier('public', name)) for name in names)
            cursor.execute(sql.SQL('TRUNCATE TABLE {} RESTART IDENTITY RESTRICT').format(targets))
    connection.commit()
    # Bounded transactions avoid holding the complete graph deletion in memory.
    while True:
        result = graph.run('MATCH (n) WITH n LIMIT 5000 DETACH DELETE n RETURN count(*) AS deleted')
        deleted = result.single()['deleted']
        result.consume()
        if deleted == 0:
            break


def main():
    import psycopg
    from psycopg.conninfo import conninfo_to_dict
    from app.core.config import get_settings
    from app.core.neo4j import get_driver
    settings = get_settings()
    target = conninfo_to_dict(settings.postgres_dsn)
    if (target.get('host') not in {'127.0.0.1', 'localhost'} or target.get('port') != '5434'
            or target.get('dbname') != 'postgres' or target.get('user') != 'postgres'):
        raise ValueError('POSTGRES_DSN must select the existing company postgres/postgres on localhost:5434.')
    driver = get_driver(settings)
    try:
        driver.verify_connectivity()
        with psycopg.connect(settings.postgres_dsn) as connection, driver.session(database='neo4j') as graph:
            clear_records(connection, graph)
    finally:
        driver.close()
    print('CLEARED: application SQL records and Neo4j graph. Schemas, credentials, category seeds and upload files retained.')


if __name__ == '__main__':
    main()
