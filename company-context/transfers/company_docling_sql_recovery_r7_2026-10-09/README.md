# Missing company SQL folder — R7 add-on

Requires the R6 single-Compose/fresh-setup files already copied into your company
repository. R7 is a narrow additive package, not another full Docling ZIP.
The R6 integration carries Docling R1–R5. Earlier archives remain unchanged.

This reconstructs the missing build context; it is NOT the recovered original.
It is for your intentional fresh installation. Do not apply the changed PGDATA
path to a populated volume as an upgrade: it could select a different empty store.

1. Extract outside the repository. Copy the `infra/sql` folder inside
   `COPY_TO_REPO` into your repository, producing these four files:

   ```text
   infra/sql/Dockerfile
   infra/sql/postgres.env.example
   infra/sql/.dockerignore
   infra/sql/.gitignore
   ```

2. From the repository root, create the private configuration if it is missing:

   ```bash
   cp -n infra/sql/postgres.env.example infra/sql/postgres.env
   chmod 600 infra/sql/postgres.env
   ```

   Edit `infra/sql/postgres.env` and replace the placeholder with your private
   Postgres password. Keep it identical to the password used by `POSTGRES_DSN`
   in `backend/.env`. That DSN connects to `127.0.0.1:5434`, user/database
   `postgres/postgres`; URL-encode special characters in the DSN password.
   If your old password is lost, choose a new one and update both files.
   Keep your Neo4j password separate. Never commit or transfer the real env file.

3. Check the retained setup and verify Nexus can build the replacement image:

   ```bash
   bash scripts/company/fresh-setup.sh --check
   docker compose build postgres
   ```

   The Dockerfile uses the company proxy image
   `public-docker-grp.nexus.ngine.htd.gov.sg/pgvector/pgvector:0.8.7-pg16-bookworm`.
   Its availability in company Nexus has NOT been verified. If Nexus blocks or
   lacks that tag, stop before resetting anything and have this PG16/pgvector
   image made available there. Do not disable TLS or switch to a public registry.
   The earlier --check verifies retained files/tools, not passwords or registry access.

4. Continue the R6 fresh setup. If old project data still exists and you intend
   to delete it, use the R6 `--reset-project` command (PERMANENT data loss).
   If you have already deleted the project containers/images/volumes, run:

   ```bash
   bash scripts/company/fresh-setup.sh
   ```

The existing R6 compose.yaml and setup script need no changes for this add-on.
The image uses port 5434 and stores active data at `/var/lib/postgresql/pgdata`,
inside your named volume mounted on `/var/lib/postgresql`. This avoids using the
base image's separate anonymous `/var/lib/postgresql/data` volume for active data.
The R6 script applies the complete memory/evidence schemas and Docling migration;
no duplicate initialization SQL is necessary in this folder.

Only these four production files are included. No passwords, JSON files, tests,
database contents, images or dependencies are bundled. File/Compose/archive
contracts are verified locally; actual Nexus build and SQL startup are unverified.

Upstream image/tag reference: https://github.com/pgvector/pgvector#docker
