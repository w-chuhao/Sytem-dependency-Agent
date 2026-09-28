# Context update — 2026-09-14

This handover records the latest local company-targeted source state and the
user-reported Coder runtime investigation. It does not prove what is currently
deployed on `/home/coder/projects/cs-innovation`; compare the live checkout and
containers before applying another change.

## Evidence-RAG precision and evaluation

The P1-P3 precision work is present in the current source and was packaged as
R8. New ingestion skips heading-only and table-label-only chunks, retrieval
filters legacy structural noise and restricts document-profile chunks to
profile questions, semantic-only candidates below `0.30` are rejected, and
the automatic evidence path uses focused-first search with one bounded
empty-result fallback and at most three chunks.

The R9-R14 evaluator lineage changed the benchmark from broad retrieval
diagnostics to a compact, document-only simulation of what the application can
answer from its first result:

- exactly one Rank-1 chunk is retrieved and passed to the configured text model;
- graph, dependency, memory, and other tools are excluded;
- `expectedAnswerSpans` are checked against the generated answer;
- the saved result shows the question, expected answer, Rank-1 text and source,
  semantic/lexical/hybrid scores, and generated answer;
- `evaluation_cases.json` is the live contract file; the optional sample is not
  required by the test suite;
- `answer_generator` is optional for compatibility callers, while the live
  benchmark explicitly uses `DocumentOnlyAnswerGenerator`.

The evaluation-case JSON contract did not need to change. In detailed internal
results, `retrievalPassed` means any supplied source, chunk, and citation
assertions matched Rank 1. `generationPassed` means generation succeeded and
the generated answer contains the required answer spans.
`sourceAssertionProvided` only reports whether `expectedSourceIds` is non-empty.
`answerSpanDiagnostics` compares the expected spans with the generated answer;
`retrievedAnswerSpanDiagnostics` compares them with the raw retrieved chunk.

The compact report is intentionally easier to inspect but is not a full
LangGraph evaluation. A lower pass count after switching to Rank 1 plus model
generation can reveal either a retrieval miss or a generation/paraphrase miss
that the earlier top-ten retrieval-only benchmark did not measure.

R14 makes the compact Rank-1 diagnosis explicit even when retrieval fails.
Every saved case now has top-level `returnedSourceId`, `semanticScore`,
`lexicalScore`, and `hybridScore` fields. They are null when Rank 1 is absent;
the console reports the same state as `none` and `unavailable`. This changes
report visibility only, not retrieval, generation, or pass/fail scoring.
The R14 ZIP and source snapshot are prepared; the user chose the ZIP delivery
path, but application of R14 to the live checkout has not been confirmed.

## PostgreSQL schema and volume findings

The user-reported connection reached database `postgres`, schema `public`, on
port `5434`, but `to_regclass` returned null for both
`long_term_memory_ingestion_jobs` and `evidence_chunks`. That result means the
connected database did not contain the application schema; it does not mean a
workspace restart deleted a named volume. The user subsequently applied the
consolidated schema and ran the application-table clear script, accepting that
documents would be ingested again.

A later live query returned both `long_term_memory_ingestion_jobs` and
`evidence_chunks`, confirming that the expected Postgres application tables
were then present in database `postgres`, schema `public`.

Direct Podman inspection confirmed these container mounts:

```text
postgres -> cs-innovation_htx-postgres-data -> /var/lib/postgresql
neo4j    -> cs-innovation_htx-neo4j-data     -> /data
neo4j    -> cs-innovation_htx-neo4j-logs     -> /logs
```

The active repository now keeps only two ordered PostgreSQL schemas in both
`backend/migrations/` and `company_code/backend/migrations/`:

```text
company_backend_memory_schema_2560.sql
company_frontend_evidence_schema_2560.sql
```

They are transactional fresh-database schemas using `halfvec(2560)`. Apply the
backend/memory file first and the evidence file second. The older numbered
incremental and vector-conversion files were removed from the active migration
directories; historical transfer archives remain unchanged. Deleting those
files does not alter an already initialized database. A schema-only change
does not require an image rebuild, but the SQL must be applied to a database
that is missing the tables.

`backend/scripts/clear_postgres_tables.sql` remains the data-reset operation.
It clears application rows while retaining tables, indexes, extensions, and
seeded evidence categories.

## Persistent volumes and authentication

The company Compose candidate pins exact external volume names for Postgres,
Neo4j data, Neo4j logs, and evidence uploads. This prevents a different Compose
project identity after a workspace restart from silently creating a second set
of project-scoped volumes. The external volumes must exist before Compose is
started.

The user applied this layout and live Podman inspection confirmed the expected
Postgres and Neo4j data mounts. This provides persistence across normal
restarts and container/image recreation within the same Coder/Podman storage;
it does not protect against volume pruning, Podman storage reset, workspace
deletion/replacement, or host loss.

A project-root `.env` is used for Compose interpolation and may contain
`COMPOSE_PROJECT_NAME=cs-innovation` and the private `NEO4J_PASSWORD`. It does
not replace or conflict with `backend/.env` or `infra/sql/postgres.env`:

- root `.env`: Compose interpolation and stable project identity;
- `backend/.env`: application runtime configuration;
- `infra/sql/postgres.env`: PostgreSQL container initialization settings.

Never record the real passwords in source or handover documents. Backend,
memory-worker, and Neo4j must receive the same Neo4j username/password. The
custom direct-Java Neo4j image does not run the official entrypoint, so its
repository entrypoint now consumes `NEO4J_AUTH` only when `/data` has no
existing authentication store. On an existing volume, the password stored in
Neo4j remains authoritative: changing Compose environment values does not
change it. PostgreSQL initialization variables have the same fresh-volume
property; they do not reset an existing role password.

The live Neo4j connection accepted the default credential on the `system`
database and required password rotation before granting access to the `neo4j`
graph database. The user subsequently reported that the attached database
appeared completely new. This indicates a fresh/default authentication state;
it does not prove that any former populated graph was deleted, because an older
volume may still exist under another name. The final password rotation,
backend connectivity check, and `System` node count were not reported, so they
remain live verification items. Do not record or reuse any credential exposed
during troubleshooting.

The intended environment ownership is now explicit: project-root `.env`
provides Compose interpolation, `backend/.env` retains non-Neo4j application
settings, Compose injects `NEO4J_URI`, `NEO4J_USER`, and `NEO4J_PASSWORD` into
backend and memory-worker, and Neo4j receives `NEO4J_AUTH` directly. Neo4j does
not require its own `env_file` entry.

A SHA-256 value printed during diagnosis was only a one-way comparison digest,
not the password. Different digests proved that the compared values differed
without revealing them.

## Podman Compose compatibility

The company `docker compose` wrapper delegates to Podman Compose 1.0.6. It does
not support `docker-compose ps -q SERVICE`, so a check based on that command can
incorrectly report that Postgres is stopped. Inspect matching containers with
`podman ps -a`, then use `podman inspect` and `podman port` directly.

A preflight message such as `provider-neutral import check passed` is a static
source/import result, not database connectivity or schema proof. Likewise,
`Postgres is not running, so volume identity was not checked` is inconclusive
when it came from the unsupported Compose command.

No rebuild is needed for documentation, evaluation-case data, or SQL execution
alone. Rebuild Neo4j when its Dockerfile or entrypoint changes. For backend
Python changes, rebuild the shared backend image and force-recreate both
`backend` and `memory-worker` without `-v`.

## Next RAG work

P1-P3 are implemented; a further P4 change has not been implemented in this
handover. Record and compare the compact Rank-1 baseline first. Then use the
failures to choose the next bounded improvement—prefer normalized source
metadata/filtering or a feature-flagged reranker only when the baseline shows
that it addresses the observed misses.
