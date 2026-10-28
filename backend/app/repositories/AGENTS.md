# Repository map

`neo4j_graph_repository.py` and `graph_queries.py` own dependency graph reads
and Cypher. `evidence_repository.py`, `long_term_memory_repository.py`,
`postgres_session_repository.py`, `ingestion_pipeline_repository.py` and
`operational_data_repository.py` own their named Postgres records.

Start with the service calling the repository, then inspect only its query and
mapping tests in `../../tests/`. Preserve stable system/edge IDs, directed
`AFFECTS` meaning, scope and row ownership. Do not treat OpenSearch indexes
as authoritative records.
