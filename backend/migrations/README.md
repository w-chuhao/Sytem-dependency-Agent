# Local schema and data migrations

Run from the repository root against the explicitly selected local database.
The [initial setup](../../handover/commands/initial-setup/README.md) and
[future changes](../../handover/commands/future-changes/README.md) guides give
the commands and prerequisites.

| Area | Files | Use |
| --- | --- | --- |
| Backend and memory | `company_backend_memory_schema_2560.sql` | First fresh Postgres schema |
| Evidence | `company_frontend_evidence_schema_2560.sql` | Second fresh Postgres schema; filename is historical |
| Docling upgrade | `20261008_docling_preparation.sql` | Conditional upgrade for existing evidence tables |
| Parent passages | `20261014_evidence_chunk_parents.sql` | Conditional evidence schema upgrade |
| Neo4j | `migrate_simplified_graph_schema.py` | Audit by default; `--apply` writes |
| Embeddings | `reembed_qwen3_embedding_4b.py` | Reviewed 2560-dimension data migration |
| Data clearing | `clear_postgres_tables.sql` | Explicit destructive local reset |

Frontend has no SQL migration. OpenSearch projection and parent-passage
backfills are application modules; their commands are in the operator guides.
