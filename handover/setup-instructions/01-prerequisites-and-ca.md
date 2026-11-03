# 01. Obtain access, choose source, and establish CA trust

[Setup index](README.md) | [Next: configuration](02-configuration.md)

## 1. Obtain the required company material

Ask the outgoing owner/company administrators for authorized access to the Coder workspace, live repository and branch, Nexus package/image repositories, model gateway, CA distribution, retained data/backup location and approved evaluation documents. Record owners/access references rather than copying credentials into documentation.

Obtain the **company-approved** backend/frontend Dockerfiles and their supporting configuration. Recorded backend build inputs include `backend/config/pip.conf` and `backend/config/debian.sources`; confirm their actual live locations and contents with the owner. Frontend package manifests/lockfile and registry/CA configuration must match the live company build. The local snapshot is not a complete reproducible record of those infrastructure files.

For a new checkout use the company's repository URL and approved revision. For an existing checkout do not clone over it or overwrite it with `company_code/`. From that actual checkout:

```sh
pwd
git rev-parse --show-toplevel
git branch --show-current
git rev-parse HEAD
git status --short
```

Verify it is the intended project. Notes mention both `~/projects/cs-innovation` and `~/projects/systems`; the directory name alone does not identify the right checkout. Commands in the following company chapters run from this root, not from the Windows repository or inside its `company_code/` subfolder.

## 2. Establish the source baseline

Compare the live files against the [revision ledger](../../company-context/references/transfer-revisions.md) and [snapshot provenance](../../company-context/company_code/README.md). The applicable baseline includes Docling R9 with PostgreSQL 18 correction R10, AI-agent prerequisites through R6, evidence R22 and its earlier baseline, then shared search R23/R24 where required. Session JSON R1 is independent.

Use a staging directory outside the live checkout when inspecting an existing transfer. Run its read-only preflight, compare the listed production files, and merge newer live changes before copying. Do not unzip an overlay over the live repository. This task does not create a new code transfer or establish that every prior overlay is installed.

For the current evaluator use R25-R28; quality processing is R29 and the
stored-document refresh command is additive R30. These follow the earlier
application baseline, not a replacement checkout. Older ZIPs were removed only
after their extracted contents were verified; use the retained transfer folders
and the latest R30 ZIP listed in the [transfer index](../../company-context/transfers/README.md).

## 3. Verify tools, ports and capacity

```sh
python3 --version
python3 -m pip --version
podman --version
docker compose version
git --version
openssl version
df -h . /tmp
free -h
podman info --format '{{.Store.GraphRoot}}'
ss -ltn
```

The company baseline uses Python 3.13 and Podman Compose 1.0.6 behind `docker compose`. The converter installer accepts Python >=3.10 with `venv`, but its saved dependency lock includes the exact Python/architecture. Use the agreed company version instead of changing interpreter under an existing lock.

The converter installer requires at least **12 GiB reported free on its temporary filesystem** for the tested Torch distribution; real workspace quota can be lower. Persistent Podman storage separately needs room for databases, images, builds and OpenSearch. Historical home storage was only 9.8 GiB total. A large-looking `/tmp` does not create persistent build capacity.

The 9 October 2026 check recorded `/home/coder` at 9.8 GB total and 433 MB
free, with Podman's graphroot at
`/home/coder/.local/share/containers/cs-innovation-storage` on that filesystem.
These are historical observations, not current capacity. If the live
`podman info --format '{{.Store.GraphRoot}}'` and `df -h /home/coder` confirm the
same constraint, ask NGINE to increase the **persistent `/home/coder`
filesystem or workspace quota**, allowing for retained named volumes, required
images and build headroom. Send NGINE the current graphroot, `df -h` and
`podman system df` output. See the [operator request and full reset](../future-changes.md#persistent-disk-space-request-to-ngine).

Podman graphroot must be persistent and outside `/tmp`. If it points under `/tmp`, involve the workspace owner to migrate/configure storage with a backup plan. Do not edit graphroot blindly: selecting another directory can make existing volumes appear missing without moving them.

Check host ports 5434 (Postgres), 7687 (Neo4j Bolt), 8000 (backend), 8080 (frontend), 5001 (Docling), and 9200 (OpenSearch). Do not kill an unfamiliar process to make a port available.

## 4. Obtain and inspect the company CA

Obtain the approved PEM-encoded company root/intermediate bundle from IT or the existing trusted setup. Verify its fingerprint through the approved channel. Do not download a server's presented certificate and assume it is a trusted root.

The following paths are examples for a **private working file**, not committed project assets. Choose an existing approved destination and do not overwrite a working certificate:

```sh
COMPANY_CA_SOURCE=/path/from/approved-company-distribution/ngine-root.crt
COMPANY_CA_DIR="$PWD/.local-certs"
mkdir -p "$COMPANY_CA_DIR"
chmod 0700 "$COMPANY_CA_DIR"
install -m 0644 "$COMPANY_CA_SOURCE" "$COMPANY_CA_DIR/ngine-root.crt"
openssl x509 -in "$COMPANY_CA_DIR/ngine-root.crt" -noout -subject -issuer -dates -fingerprint -sha256
```

For a bundle, confirm every required certificate/chain with IT; `openssl x509` reports the first certificate. If the delivered file is DER rather than PEM, convert a working copy with `openssl x509 -inform DER -in SOURCE.cer -out DESTINATION.crt` before using it.

Exclude private runtime/configuration before creating or editing them. In a normal Git checkout, find its local exclude file and add only missing patterns:

```sh
EXCLUDE_FILE=$(git rev-parse --git-path info/exclude)
for pattern in '/.local-certs/' '/.env' '/backend/.env' '/infra/sql/postgres.env' \
  '/scripts/company/docling_runtime/.runtime-records/' \
  '/scripts/company/opensearch_runtime/.runtime-records/'; do
  grep -Fxq "$pattern" "$EXCLUDE_FILE" || printf '%s\n' "$pattern" >> "$EXCLUDE_FILE"
done
git check-ignore .local-certs/ngine-root.crt
```

Local excludes do not untrack files already committed; inspect `git ls-files` for the relevant paths. If a secret is already tracked, use the company's incident/rotation procedure. Keep `.local-certs` outside Docker build contexts, and ensure build contexts' `.dockerignore` files exclude private env/runtime artifacts. The intended build trust input is the approved CA argument, not a copy of all private files.

## 5. Supply host and build trust

The recorded build contract uses a base64 company CA in `NGINE_ROOT_CA_CERT`. Export it without printing the certificate/base64 value:

```sh
export NGINE_ROOT_CA_CERT=$(base64 < "$COMPANY_CA_DIR/ngine-root.crt" | tr -d '\n')
test -n "$NGINE_ROOT_CA_CERT"
export PIP_CERT="$COMPANY_CA_DIR/ngine-root.crt"
export SSL_CERT_FILE="$COMPANY_CA_DIR/ngine-root.crt"
export REQUESTS_CA_BUNDLE="$COMPANY_CA_DIR/ngine-root.crt"
export NODE_EXTRA_CA_CERTS="$COMPANY_CA_DIR/ngine-root.crt"
```

These shell settings support host clients and the Docling installer. They do not automatically configure Podman registry trust or container image builds. Preserve the company's existing Podman registry CA configuration and approved Dockerfiles. Request administrator installation of the approved CA if an image pull fails TLS verification. Do not add insecure registries or disable certificate checking.

The company backend Dockerfile is recorded as using a Nexus Python base image, decoding the argument into `/usr/local/share/ca-certificates/ngine-root.crt`, and keeping its existing pip/Debian source configuration. Verify those behaviors in the live file before building. Passing a build argument to the generic snapshot Dockerfile does not install the CA.

The temporary converter installer reads current shell/pip configuration, requires HTTPS company Nexus indexes, preserves certificate/proxy settings, disables caches and does not print authenticated pip output. Restore approved Nexus authentication privately if required. Do not use `trusted-host`, `curl -k`, `NODE_TLS_REJECT_UNAUTHORIZED=0`, or public-registry fallbacks.

## 6. Keep the two CAs distinct

Company/Nexus CA trust allows approved package, image and gateway connections. The OpenSearch server's root CA is copied later from its running container and mounted at `/app/opensearch-root-ca.pem`. One does not substitute for the other. [Chapter 05](05-opensearch.md) covers that mount and the previously observed directory-versus-file failure.

Source basis: [raw CA/build record](../../company-context/archive/raw/other_machine_environment.md), [current Coder context](../../company-context/environment/coder-environment.md), and [temporary installer](../../company-context/company_code/scripts/company/docling_runtime/install.py). Old MXBai text in the raw record is historical; current settings are in chapter 02.
