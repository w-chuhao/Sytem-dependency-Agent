# Company evidence RAG R21: OpenSearch in the main Compose file

Amended 2026-10-16 at the user's request, before R21 was applied, including
the stable index name `evidence-chunks-v1`. This ZIP
**replaces the earlier R21 optional-overlay ZIP**: use this version only. It
adds OpenSearch to the existing `compose.yaml`, so ordinary `docker compose`
and `scripts/company/compose.sh` commands use one Compose file. The user-shown
Nexus browse tree contains `opensearchproject/opensearch:3.6.0` under
`public-docker-grp`; pulling and running that image in company Coder remain
unverified.

R21 is additive and non-cumulative. Apply evidence R20 first; R20 requires
evidence R5–R19, AI-agent orchestration R6 and Docling R9/R10 (or verified
equivalent merged behavior). The exact two production paths are in
`FILES_TO_COPY.txt`:

- `compose.yaml`
- `scripts/company/opensearch_runtime/.gitignore`

The other package files—`README.md`, `FILES_TO_COPY.txt`, `preflight.py`, and
`SHA256SUMS.txt`—are transfer-only. The ZIP contains no image, Python package,
certificate, password, model, case, data or `.json` member. It is a transport
folder, not an archive to extract over the live checkout.

The full Compose file carries forward the company's six existing services,
Docling runtime environment, host networking, backend image, and four exact
external Postgres/Neo4j/upload volumes. It adds a pinned single-node OpenSearch
server and a **new** external volume `cs-innovation_opensearch-data`. Backend
and evidence-worker receive a private password and a verified CA path for
`https://localhost:9200`. The endpoint binds to host loopback. Retrieval
defaults to Postgres until `EVIDENCE_SEARCH_BACKEND` is switched in the
project-root `.env`. OpenSearch Dashboards and `opensearch-py` are unnecessary
for this implementation; R20 uses Python's built-in HTTP client. No Dockerfile
changes. This initial single-node setup uses OpenSearch's demo certificates
and admin account; a production deployment needs company-approved certificates
and a limited user.

## Stage, compare and copy

Verify the actual live checkout path; notes mention `~/projects/systems` and
an older `~/projects/cs-innovation`. Stage this ZIP outside the checkout:

```sh
mkdir -p "$HOME/transfer-staging"
unzip /path/to/company_evidence_opensearch_runtime_r21_2026-10-14.zip -d "$HOME/transfer-staging"
TRANSFER_DIR="$HOME/transfer-staging/company_evidence_opensearch_runtime_r21_2026-10-14"
TARGET_REPO="$HOME/projects/systems"  # replace with the verified checkout
test -d "$TARGET_REPO/backend/app" || exit 1
python3 "$TRANSFER_DIR/preflight.py" --target "$TARGET_REPO"

while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

The bundled full `compose.yaml` was based on the October 13 company snapshot.
Preflight compares the live Compose file with that baseline, ignoring line
ending differences. If it reports a difference, **merge only the R21 additions
shown by the diff** into the live file; do not overwrite newer company work.
The exact intended diff is also visible by comparing the bundled file with
the snapshot. If the baseline matches, back up and copy the two listed files:

```sh
BACKUP_DIR="$HOME/transfer-backups/evidence-r21-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    install -D -m 0644 "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Keep the old four external volumes and private `.env` files. Never use
`down -v`, volume pruning or a database-clearing/fresh-setup command for this
change. After R21, a plain `docker compose up -d` will include OpenSearch; the
existing Docling fresh-setup helper does not provision its new volume or CA.
Finish the steps below before routine full-stack recreation.

## Prepare the server and TLS without touching existing stores

From the verified checkout, inspect disk/RAM and the host map-count setting
before pulling. OpenSearch needs additional storage and memory. If
`vm.max_map_count` is below 262144, ask the Coder administrator to set the
host value; do not alter the host blindly.

```sh
cd "$TARGET_REPO"
df -h .
free -h
cat /proc/sys/vm/max_map_count
```

Put a strong, private `OPENSEARCH_INITIAL_ADMIN_PASSWORD` in the existing
project-root `.env`; Compose interpolates it into the OpenSearch service and
the two app consumers. Do not put it in this transfer or paste it into a
command. The password must satisfy the image's bootstrap requirements.
Leave `EVIDENCE_SEARCH_BACKEND=postgres` in that **same project-root `.env`**
or omit it to use the Compose default. This Compose environment value
overrides any same-named value in `backend/.env`. Put a fresh
`OPENSEARCH_EVIDENCE_INDEX=evidence-chunks-v1` in private `backend/.env`.
An existing OpenSearch cluster does not change its admin password just because
`.env` is edited later.

Check configuration without printing its secrets, pull the pinned image from
company Nexus, create **only** the new volume, and start OpenSearch alone:

```sh
docker compose config >/dev/null
podman pull public-docker-grp.nexus.ngine.htd.gov.sg/opensearchproject/opensearch:3.6.0
podman volume create cs-innovation_opensearch-data
docker compose up -d --no-deps opensearch
docker compose logs --tail=100 opensearch
```

If the pull, CPU architecture, bootstrap or capacity check fails, keep
retrieval on Postgres. No image or dependency is downloaded on the local
Windows machine by this package.

The OpenSearch image generates a demo root CA. Copy **only its public certificate**
to the Git-ignored runtime location mounted read-only into the backend and
evidence-worker; do not copy node/admin private keys:

```sh
mkdir -p scripts/company/opensearch_runtime/.runtime-records
podman cp opensearch:/usr/share/opensearch/config/root-ca.pem \
  scripts/company/opensearch_runtime/.runtime-records/root-ca.pem
chmod 0644 scripts/company/opensearch_runtime/.runtime-records/root-ca.pem
curl --fail --cacert scripts/company/opensearch_runtime/.runtime-records/root-ca.pem \
  --user admin https://localhost:9200/
```

`curl --user admin` prompts for the password without putting it in shell
history. Check that the response identifies OpenSearch 3.6.0. If certificate
or hostname validation fails, inspect the certificate and endpoint; do not
disable TLS verification.

## Connect, backfill and compare

R20's SQL migration and parent backfill should already be complete, and its
backend image should already be rebuilt. Recreate the backend and evidence
worker from that shared image, keeping Postgres retrieval during indexing:

```sh
docker compose up -d --force-recreate --no-deps backend evidence-worker
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill --apply
```

Run the same private R19 retrieval cases with Postgres. To compare, set
`EVIDENCE_SEARCH_BACKEND=opensearch` in the **project-root `.env`**, recreate
backend with `docker compose up -d --force-recreate --no-deps backend`, and
rerun the cases. Compare answer-bearing passages at ranks 1/5/20, citations,
scope/no-answer behavior and latency. The R19 phrase-coverage metric is
literal, not semantic relevance. R20 rechecks visibility in Postgres and
falls back there on OpenSearch request errors. Index data are rebuildable
projections, not authoritative document or memory records.

For a quick retrieval rollback, set the root `.env` value back to `postgres`
and recreate backend. To stop the optional server as well, run
`docker compose stop opensearch` only after retrieval is back on Postgres.
Keep its new volume for investigation or retry. Do not remove any of the five
named volumes as part of rollback. If reverting the R21 Compose code, restore
the backed-up `compose.yaml`; ensure backend/evidence-worker no longer depend
on the CA mount before removing the private CA file.

## Verification limits

Package hashes and ZIP member bytes were checked locally. Docker Compose
v5.1.4 validated the full file and confirmed the six old services, four old
external volumes and Docling environment remain present. The actual company
Podman Compose 1.0.6 behavior, Nexus pull, CA mount, server startup, Faiss
index, host capacity and retrieval quality remain unverified.

OpenSearch references: [Docker installation](https://docs.opensearch.org/latest/install-and-configure/install-opensearch/docker/),
[demo security](https://docs.opensearch.org/latest/security/configuration/demo-configuration/),
[demo CA and localhost TLS](https://docs.opensearch.org/latest/install-and-configure/install-dashboards/tls/).
