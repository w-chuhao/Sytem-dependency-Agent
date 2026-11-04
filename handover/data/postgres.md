# Understand application data and embeddings in Postgres

[Back to handbook](../README.md)

## Data that Postgres owns

Postgres is the durable application record. Search can be rebuilt from it; the reverse is not a complete recovery strategy. Keep lifecycle, ownership, review status and scope checks here even when a search engine supplies candidates.

| Family | Contents and purpose |
| --- | --- |
| `agent_sessions`, `session_events`, `session_state` | Session identity, conversation/tool events, compact current state and replay |
| User preferences | User-facing defaults; distinct from shared operational knowledge |
| `long_term_memories` and associated sources/chunks | Governed cross-session records, types, details, status, expiry, provenance and embeddings |
| Memory ingestion jobs | Accepted proposal processing and stage/status tracking |
| Evidence sources and jobs | Uploaded-source metadata, categorization, associations, preparation and lifecycle |
| `evidence_chunks` | Searchable child text, stable citations, embeddings and source identity |
| `evidence_chunk_parents` | Bounded context passages linked from children |
| Extracted operational records | Uploaded event/metric data and metadata used by typed operational queries |

The exact schema is defined by SQL and repositories. Table names in this chapter are a navigation aid, not a replacement migration specification.

## Embedding model, vector dimensions, and storage

The documented company target is `Qwen/Qwen3-Embedding-4B` at **2560 dimensions**. Backend embedding clients generate vectors; Postgres stores and searches them. The consolidated schemas use `halfvec(2560)` to support the selected dimension/index design. MXBai/1024 notes describe historical deployments and must not be reused as the current setup.

Model identity matters as well as dimension. Two different embedding models with equal dimensions do not automatically produce compatible vectors. A model change needs a reviewed re-embedding and search-index rebuild plan, a baseline comparison, and rollback. Never pad/truncate vectors to hide configuration mismatch. Do not add `pgai` or database-side embedding calls.

## Choose initialization or an additive schema migration

The two consolidated fresh-database files are:

1. [company_backend_memory_schema_2560.sql](../../backend/migrations/company_backend_memory_schema_2560.sql).
2. [company_frontend_evidence_schema_2560.sql](../../backend/migrations/company_frontend_evidence_schema_2560.sql).

Apply them in that order only under an approved initialization procedure for the intended database. They do not imply that a non-empty company database should be recreated. Compare the relevant company/transfer SQL before running local schema files in Coder.

Existing installations may need additive migrations, including [Docling preparation](../../backend/migrations/20261008_docling_preparation.sql) and [parent passages](../../backend/migrations/20261014_evidence_chunk_parents.sql). Inspect current tables, migration content and applied state first. The local fresh evidence schema already includes parent support; avoid treating every migration as an unconditional bootstrap step.

For legacy chunks, the parent backfill links existing rows without re-extraction or re-embedding. This is a targeted Postgres data migration. It is different from an OpenSearch projection backfill.

## Match PostgreSQL 18 to the existing company data volume

The company Postgres cluster uses major version **18**, the Nexus pgvector
image `0.8.6-pg18-bookworm`, and retained data at
`/company-postgres-store/18/docker`. Match the image and existing cluster before startup.

The same named volume is mounted at `/var/lib/postgresql` and `/company-postgres-store`. The alternate mount exposes the retained cluster despite the upstream image's nested-volume layout. It is not a second database or a data copy. Missing or ambiguous stores should stop setup rather than create a new empty cluster. Confirm the actual running server/extension versions before planning upgrades.

The company service listens on port **5434** in the snapshot. Do not use the local README's host Postgres port or credentials by assumption. Existing database users/passwords remain authoritative after restart.

## Team visibility, review status, and access checks

Long-term memory and evidence default to `default-team`. `scope_id` is the team/workspace visibility boundary; `user_id` and `session_id` retain attribution and continuity. The current anonymous-browser model is not a complete company identity/authorization design. Production isolation needs trusted identity and server-enforced authorized scope rather than accepting a client-selected scope as permission.

Only eligible active, unexpired memory should be recalled. Evidence must be active and in scope. Search rechecks cannot be omitted to improve latency without an equivalent authorization/lifecycle design.

## Where document reviews and refresh versions are stored

Document review keeps `documentReviews` under `evidence_sources.metadata`, keyed by document
or selected section. A source checksum and passage digest reject stale edits;
accepted items retain exact quotations and physical source provenance. It adds
no SQL table or migration. Stored-document refresh includes the review digest in its processing
version so a saved active review is not silently skipped as unchanged.

Optional ranking experiments also add no SQL schema or OpenSearch mapping migration.
They cannot resolve an incompatible embedding model/dimension.

## What backups and search indexes can restore

Refresh stores source version/checkpoint state in metadata and replaces prepared
chunks/parents transactionally. Search reconciliation follows that commit; see
[refresh failure handling](../company/operations.md#understand-stored-document-refresh-and-handle-failures).

Follow the [backup and rollback procedure](../setup-instructions/07-recovery-and-maintenance.md#back-up-data-and-roll-back-code-or-search-settings)
before schema/data changes. Uploads or search indexes alone cannot restore
sessions, memory review history, citations, or source relationships.

The session JSON serialization patch serializes nested UUID/date values for JSONB events/state. It does not migrate the database or change SQL UUID columns. An import-cycle traceback or JSON serialization error should be fixed in code rather than by clearing tables.

Further detail: [database router](../../docs/database.md), [session schema](../../docs/database/postgres-session-memory.md), [memory schema](../../docs/database/postgres-long-term-memory.md), [Testing and search evaluation](../quality/testing-and-search-evaluation.md).
