# Migration and data-command map

Start at `README.md`. The `company_*_schema_2560.sql` files create fresh
Postgres tables; dated SQL files upgrade existing evidence schema.
`migrate_simplified_graph_schema.py` audits Neo4j before optional `--apply`;
`reembed_qwen3_embedding_4b.py` changes stored vectors;
`clear_postgres_tables.sql` deletes data.

Choose the live database and backup before any write. Setup and recovery
commands with their prerequisites are in `../../handover/initial-setup.md`
and `../../handover/future-changes.md`. A code/image rebuild does not apply SQL.
