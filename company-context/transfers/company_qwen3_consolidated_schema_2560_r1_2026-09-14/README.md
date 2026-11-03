# Company Qwen3 consolidated schema 2560 R1

This migration-only package bootstraps an intentionally empty company
Postgres database with the current session, long-term-memory, and evidence
schemas. It uses `halfvec(2560)` for Qwen3 embeddings and replaces the need
to apply migrations 001-009 one at a time on a fresh database.

This package is cumulative for a fresh database. It does not require the
historical `company_qwen3_embedding_4b_2560_2026-09-03.zip`, which converts
and re-embeds an existing populated database. It does not include or replace
`.env`, credentials, certificates, application code, or named volumes.

## First decide whether this is the correct recovery path

Restarting a workspace does not normally delete a named Docker/Podman volume.
It can, however, start Compose from a different project directory/name and
therefore attach a newly named empty volume. Before creating any tables, run:

```bash
docker-compose ps postgres
POSTGRES_ID="$(docker-compose ps -q postgres)"
podman inspect "$POSTGRES_ID" --format '{{range .Mounts}}{{println .Type .Name .Source "->" .Destination}}{{end}}'
podman volume ls | grep -E 'postgres|cs-innovation'
```

The established company volume is `cs-innovation_htx-postgres-data`. If that
volume still exists but the current Postgres container mounts a different
volume, stop here and restore the intended Compose project/volume attachment.
Do not initialize the new empty volume merely to make the missing-table error
disappear; doing so would leave the old application data disconnected.

Use this package only after confirming either:

- the current container mounts `cs-innovation_htx-postgres-data` and that
  volume genuinely has no application schema; or
- this is intentionally a new empty database and losing prior application
  rows is expected.

Run the included preflight from the company project root:

```bash
bash PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
```

## Apply

Stop the two services that query these tables, then apply the backend/memory
schema before the evidence schema:

```bash
cd /home/coder/projects/cs-innovation
docker-compose stop backend memory-worker
docker-compose exec -T postgres psql -v ON_ERROR_STOP=1 -U postgres -d postgres < backend/migrations/company_backend_memory_schema_2560.sql
docker-compose exec -T postgres psql -v ON_ERROR_STOP=1 -U postgres -d postgres < backend/migrations/company_frontend_evidence_schema_2560.sql
```

Do not run `006_align_evidence_embeddings_768.sql` or
`010_qwen3_embedding_4b_2560.sql` after these fresh bootstrap files. The
tables and HNSW indexes are already created with `halfvec(2560)`, and there
are no existing vectors to convert or re-embed.

Verify the schema on the same connection used by the application:

```bash
docker-compose exec -T postgres psql -U postgres -d postgres -c "SELECT current_database(), current_schema(), to_regclass('public.long_term_memory_ingestion_jobs') AS memory_jobs, to_regclass('public.evidence_chunks') AS evidence_chunks;"
docker-compose exec -T postgres psql -U postgres -d postgres -c "SELECT table_name, column_name, data_type, udt_name FROM information_schema.columns WHERE table_schema = 'public' AND table_name IN ('long_term_memories','long_term_memory_chunks','evidence_chunks') AND column_name = 'embedding' ORDER BY table_name;"
docker-compose up -d backend memory-worker
docker-compose logs --tail=100 backend memory-worker
```

No image rebuild is required for this SQL-only repair. Both `to_regclass`
columns must return table names instead of `NULL`. The embedding columns must
be `halfvec(2560)` when inspected with `\d+` in `psql`.

## Included files

- `backend/migrations/company_backend_memory_schema_2560.sql`
- `backend/migrations/company_frontend_evidence_schema_2560.sql`
- `README.md`
- `PRE_DEPLOY_CHECK.sh`
