# Corrected reset — keep the same volumes (R8)

**Only six changed/new production files are in this ZIP.** This additive revision
requires your R6 single-Compose setup and R7 SQL folder already copied. R6 carries
the prior Docling R1–R5 integration. Do not apply the older volume-deletion reset.

## 1. Copy these files

Extract outside the repository. Copy everything inside `COPY_TO_REPO` into your
existing repository, replacing matching files and reviewing any company edits:

```text
compose.yaml
scripts/company/docling_runtime/setup.py
scripts/company/docling_runtime/database_clear.py
infra/sql/Dockerfile
infra/sql/postgres-entrypoint.sh
infra/sql/.dockerignore
```

No frontend/backend source, prior schemas, runtime dependencies, private env files,
tests or database contents are included. The existing `fresh-setup.sh` launcher
stays unchanged; it runs the replaced setup.py.

The Compose change mounts the SAME Postgres volume a second time at
`/company-postgres-store`. This exposes existing data without the upstream image's
nested anonymous-volume mount. The SQL entrypoint detects an existing PostgreSQL
16 cluster in the volume's `pgdata/`, `data/` or root directory; it refuses multiple
clusters or a different major version. No directory is renamed or deleted.

## 2. Keep all four volumes and private files

Keep your source checkout, `.env`, `backend/.env`, `infra/sql/postgres.env`, company
Dockerfiles/certificates/Nexus settings and `.runtime-records` directory.
Keep all these named volumes:

```text
cs-innovation_htx-postgres-data
cs-innovation_htx-neo4j-data
cs-innovation_htx-neo4j-logs
cs-innovation_evidence_uploads
```

Keep the SAME stored database passwords in your private configuration. Existing
volume credentials remain authoritative; changing postgres.env does not change
the existing database password. Backend POSTGRES_DSN must select postgres/postgres
on localhost:5434 with the existing password. Neo4j also keeps its existing password.

## 3. Manually remove containers and images, keeping volumes

Stop imports and other application users first. Remove only this project's
containers: backend, memory-worker, evidence-worker, frontend, postgres, neo4j.
Then remove its old images if you need that space. Do NOT remove/prune volumes,
use `down -v`, or run a host-wide Podman reset. Never force removal of an image
used by other containers. The new setup script performs no container/image/volume
deletion and creates no replacement named volumes.

## 4. Rebuild and clear database records

From your repository root, run:

```bash
bash scripts/company/fresh-setup.sh --check
bash scripts/company/fresh-setup.sh --clear-databases
```

The first command checks retained files/tools and all four volume names; it changes
nothing. The second restores the temporary Docling converter and builds Postgres,
Neo4j, backend and frontend. It checks the existing database data read-only before
starting databases. Missing data, incompatible PostgreSQL versions or missing
volumes stop setup instead of silently selecting a new empty store.

If the original Postgres data was in a different/anonymous volume, these checks
will stop. Locate that original store before proceeding; do not delete anonymous
volumes assuming they are unused. This replacement cannot recover lost data.

With only the databases running, an isolated backend client authenticates to both
databases, empties the known application SQL tables and deletes nodes/relationships
from the `neo4j` graph in bounded batches. SQL table definitions, database users,
extensions, category seeds and Neo4j indexes/constraints remain. Unrelated SQL
tables are not cleared; foreign-key references outside the explicit list stop
SQL clearing rather than cascading into other data. Then the existing schemas and
Docling migration are applied, and the application/workers are started and checked.

**--clear-databases permanently removes application records and the graph.**
There is no automatic backup; export any records you want before choosing it.
The four volume identities, passwords and uploaded document files are retained.
Old upload files become unreferenced after SQL records are cleared; they are not
automatically deleted and are not automatically re-ingested. Reimport systems
and documents through the normal UI.

The two databases are not cleared in one atomic transaction. If clearing fails,
some records may already be gone. Fix the error and rerun the same command:
the private progress record resumes unfinished clearing and skips completed
clearing before retrying later setup checks. Do not import while setup is incomplete.
After a fully successful run, another --clear-databases invocation is a NEW reset.
The old `--reset-project` option is removed and rejected.

To rebuild against retained volumes WITHOUT clearing records, use the plain
`bash scripts/company/fresh-setup.sh` after manually removing the old app containers.

## 5. Later source changes and /tmp recovery

Frontend changes:

```bash
docker compose build frontend
docker compose up -d --force-recreate --no-deps frontend
```

Backend/worker changes:

```bash
docker compose build backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
```

When /tmp is cleared or the workspace restarts:

```bash
bash scripts/company/docling-runtime.sh start
docker compose up -d
```

These operations use one Compose file and do not clear database records. PDF/OCR
still needs approved model weights restored into the converter's temporary storage.

## Verification and limits

Local mocked setup/clearing/deployment tests passed, including retained volume
scope, refusal of the old destructive option, authentication before clearing,
restricted SQL targets, graph batching and retry phases. Linux entrypoint checks,
Compose/Python/shell syntax and ZIP hashes are verified. No real company database
was cleared and no company image build or rollout was performed. Nexus access and
the existing data/passwords must work on the company host.

The new active images and retained data still need to fit in persistent storage.
Graph deletion reserves store space for reuse; it does not necessarily shrink
Neo4j's files or increase host free space. Uploaded files also retain their space.
See the upstream behavior: https://neo4j.com/docs/cypher-manual/5/clauses/delete/
SQL clearing uses TRUNCATE RESTRICT: https://www.postgresql.org/docs/16/sql-truncate.html
