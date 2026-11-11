# Company migrations and explicit data operations

All schema and migration helpers live here. See ../../handover/initial-setup.md
and ../../handover/future-changes.md for commands, examples and prerequisites.
company_setup_migrations.py supplies the ordered backend/memory, evidence and
Docling SQL plan for scripts/company/fresh-setup.sh. The two company_* SQL files
are fresh-database inputs; dated SQL files are conditional existing-schema upgrades.
Frontend has no SQL migration. Parent passages use 20261014_evidence_chunk_parents.sql.
Graph normalization, re-embedding and clearing are separate explicit operations.
Installing these files does not authorize running SQL or clearing any database.
