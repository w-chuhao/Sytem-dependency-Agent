# Company setup diagnosis — October 12, 2026

## Subsequent graph-chat UUID persistence failure

The user supplied a live traceback through graph_ai_routes -> chat_service
fallback finalization -> memory coordinator -> session append_event -> Psycopg
Jsonb encoding: `TypeError: Object of type UUID is not JSON serializable`.
The failing value is nested inside a tool-call payload; native SQL UUID parameters
are separate. Earlier agent-fallback log lines were not included, so its original
cause remains unknown. This trace alone does not establish completion of R10 or
all database setup checks.

Prepared independent `company_session_json_serialization_r1_2026-10-12`: one
production file, backend/app/repositories/postgres_session_repository.py. Its
per-value JSON dumper converts UUID to string and date/datetime to ISO text;
unsupported objects still fail. It covers events and session state without
changing SQL UUIDs, global adapters, schemas or data. The original exception was
reproduced with real Psycopg before the patch. Six new adapter cases and the
existing session-memory tests pass (18 total), using the existing local Docling
Python environment; sandbox access to its dependencies required elevated test
execution. No database/model calls were made. Tests stay out of the transfer.

Requires shared backend rebuild and recreation of backend, memory-worker and
evidence-worker. No Postgres/frontend rebuild, clearing, migration or Docling
reinstall. Compare/copy one file using the package README/preflight. Live rollout
and retry of the failing question are pending. Earlier Docling revisions remain
independent and unchanged.

## Confirmed live evidence

- Checkout shown: `/home/coder/projects/cs-innovation`, branch `docling-v2`.
- Podman 4.9.3 and podman-compose 1.0.6. Frontend build succeeded; its chunk-size
  warning did not cause the failure. Setup subsequently tried to pull missing
  `localhost/system-dependency-postgres:local` and stopped before database startup.
- Isolated Postgres build failed at FROM: Nexus returned `manifest unknown` for
  `pgvector/pgvector:0.8.7-pg16-bookworm`.
- Nexus browser shows pgvector tags `pg18`, `0.8.1-pg18-trixie`, `0.8.2-pg17`,
  `0.8.6-pg18-bookworm`. Plain postgres images shown separately do not by
  themselves supply the vector extension required by this application.
- A read-only `podman unshare find` of the retained named volume returned
  `/home/coder/.local/share/containers/cs-innovation-storage/volumes/cs-innovation_htx-postgres-data/_data/18/docker/PG_VERSION`
  with value `18`. This overrides the earlier unverified PG16 assumption.

## Prepared correction

Docling R10 is an additive two-file overlay requiring R9 (R1–R8 incorporated):
`infra/sql/Dockerfile` and `infra/sql/postgres-entrypoint.sh`. The base tag is
Nexus-listed `0.8.6-pg18-bookworm`, with an explicit PG18 build check. The entrypoint
detects versioned `*/docker` and legacy pgdata/data/root locations, requires exactly
one PG18 cluster, and exports its path. Both probe and startup reject missing,
multiple, empty-version or wrong-major clusters before the upstream initializer.
No files/directories in the volume are moved, initialized or cleared by this patch.
No Compose, app, schema, Docling dependency or private configuration changes.

Twelve real-shell tests with synthetic stores/stub upstream passed using Git Bash
on Windows. They exercise selection, argument handoff, rejection and unchanged
fixture contents. WSL was inaccessible and the Windows Python launcher could not
start; no live Linux database/container test is claimed. Tests remain in
company_code/backend/tests/test_company_postgres_entrypoint.sh and are excluded
from the transfer. R1–R9 artifacts remain unchanged.

## Remaining company checks

Stage the R10 folder outside the checkout; follow its README/preflight and copy
only FILES_TO_COPY.txt paths. Build Postgres separately, probe the existing volume
read-only with --pull=never, then start/check only Postgres. Check actual server
minor and installed vector extension version; neither is known from PG_VERSION.
Do not downgrade an extension newer than the image's 0.8.6 binaries. The screenshot
does not establish a successful Nexus pull. Neo4j, schema/app setup and health
remain pending; clearing completion has not been reported.

The user wants Docling dependency installation separate from containers. Its
`docling-runtime.sh start/status/smoke` commands support that. Reaching the image
build implies the R9 startup basic check had passed, but current runtime health
and PDF model readiness were not supplied. PDF/OCR weights remain a separate
prerequisite. Preserve `.runtime-records`, including interrupted setup progress;
fresh-setup resumes saved clearing intent even without a repeated clear flag.
