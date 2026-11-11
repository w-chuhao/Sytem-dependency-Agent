# 01. Take over the shared repository and check workspace storage

[Setup index](README.md) | [Next: configuration](02-configuration.md)

This guide assumes you already have company Coder, repository, Nexus, model
gateway and certificate access. Start with the shared **company repository**
in Coder. The steps below prepare that checkout for setup or takeover.

## 1. Open the shared company repository

Open the project folder containing `compose.yaml`, `backend/`, `frontend/`,
`scripts/company/` and `handover/`. Run the following chapters' commands from
that folder, not from `handover/` or a local extracted transfer folder:

```sh
pwd
ls compose.yaml backend frontend scripts/company handover
```

If this is a Git checkout, record its branch/revision and inspect `git status
--short` before changing files. For an existing running deployment, use its
current checkout and merge shared changes with any newer edits.

Keep the company-approved Dockerfiles, Nexus package configuration and registry
trust already used by that checkout. The reference snapshot still contains
generic Dockerfiles; it does not reproduce the live company build configuration.
Preserve the approved build files when applying shared application source.

## 2. Check persistent and temporary disk space

```sh
podman info --format '{{.Store.GraphRoot}}'
df -h . /home/coder /tmp "$(podman info --format '{{.Store.GraphRoot}}')"
podman system df
```

The converter installer requires at least **12 GiB reported free on its temporary
filesystem** for the tested Torch distribution; actual workspace quota can be
lower. Persistent Podman storage separately needs space for retained databases,
images, builds and OpenSearch. Free space under `/tmp` does not increase
persistent build capacity.

If persistent storage is constrained, request an increase to the filesystem or
workspace quota backing `/home/coder` and the Podman graphroot. Allow room for
retained named volumes, required images and rebuild headroom. Supply the output
above; see the [capacity request](../code-changes.md#check-persistent-disk-space-and-request-more-from-ngine).

Keep graphroot on persistent storage outside `/tmp`. Changing its location does
not migrate volumes and can make existing data appear missing; use a reviewed
storage migration if required.

## 3. Retain existing configuration before setup

For takeover, keep the working root `.env`, `backend/.env`,
`infra/sql/postgres.env`, approved certificates and both runtime-record directories
under `scripts/company/docling_runtime/` and `scripts/company/opensearch_runtime/`.
Do not replace them with examples. In a new workspace, restore the required
private settings through the existing company process and fill only missing
files using [chapter 02](02-configuration.md).

Use the same host Python version as the saved Docling dependency lock; that
lock includes the exact interpreter and architecture. The documented company
baseline uses Python 3.13 and Podman Compose 1.0.6 behind `docker compose`.

Continue with configuration, retained-volume inspection and the ordered startup
in chapters 02-06. Existing data is the default: restore missing stores rather
than initialize replacements. Certificate setup below is needed only when the
workspace lacks working trust or the approved certificate has changed.

## 4. Reuse or configure the company CA certificate

Reuse the approved PEM-encoded company root/intermediate bundle and working trust configuration already present in Coder. If setup is missing or the certificate changed, use the approved distribution and verify its fingerprint. Do not use an arbitrary server certificate as a trusted root.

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

## 5. Configure certificate trust for host tools and image builds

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

## 6. Distinguish company certificates from the OpenSearch certificate

Company/Nexus CA trust allows approved package, image and gateway connections. The OpenSearch server's root CA is copied later from its running container and mounted at `/app/opensearch-root-ca.pem`. One does not substitute for the other. [Chapter 05](05-opensearch.md) covers that mount and the previously observed directory-versus-file failure.

Source basis: [raw CA/build record](../../company-context/archive/raw/other_machine_environment.md), [current Coder context](../../company-context/environment/coder-environment.md), and [temporary installer](../../company-context/company_code/scripts/company/docling_runtime/install.py). Old MXBai text in the raw record is historical; current settings are in chapter 02.
