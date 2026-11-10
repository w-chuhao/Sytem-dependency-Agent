# 02. Configure private environment files and company AI models

[Setup index](README.md) | [Next: containers and databases](03-company-containers-and-databases.md)

## 1. Keep working private settings and create only missing files

Copy-ready, placeholder-only templates are maintained under [company environment examples](../environment-examples/README.md). Their subfolders mirror the company checkout. An earlier handover package placed them directly at repository-relative paths;
when using this tree, copy only the selected template with its documented destination; keep the generated Docling example separate from its manager-owned live file.

For an existing company deployment, retain its root `.env`, `backend/.env`, `infra/sql/postgres.env`, approved CA/Nexus configuration and runtime records. Back up through the approved private process before changing them. Do not replace them with the Windows development examples.

For a genuinely new company test environment, create missing private files with an editor and mode 0600. Use chapter 01's local excludes first. Copy `infra/sql/postgres.env.example` to `infra/sql/postgres.env` only when the destination does not already exist. Its password must match the intended stored database role.

## 2. Configure the root `.env` for Compose

Create/edit privately with these **field names**, replacing all placeholders:

```dotenv
COMPOSE_PROJECT_NAME=cs-innovation
NEO4J_PASSWORD=REPLACE_WITH_PRIVATE_EXISTING_OR_NEW_TEST_PASSWORD
OPENSEARCH_INITIAL_ADMIN_PASSWORD=REPLACE_WITH_PRIVATE_SEARCH_PASSWORD
```

Keep the working `NGINE_ROOT_CA_CERT` source/export from chapter 01. Prefer the existing approved build mechanism rather than saving its base64 contents in docs. The project name does not replace explicit external volume names.

Compose maps the Neo4j password into graph/app consumers and the OpenSearch initial password into search/app consumers. Existing database authentication and existing search security data are not reset by changing initialization environment variables. Use the approved rotation procedure when credentials actually need rotation.

## 3. Configure Postgres credentials in `infra/sql/postgres.env`

The company application uses:

```dotenv
POSTGRES_PASSWORD=REPLACE_WITH_THE_PRIVATE_STORED_POSTGRES_PASSWORD
```

Compose supplies `POSTGRES_USER=postgres`, `POSTGRES_DB=postgres` and port 5434;
only the private password needs to be in this file. The service listens on 5434. The retained volume is PostgreSQL 18. Its entrypoint reuses that cluster instead of initializing another one. Root `.env` and this SQL env file have separate purposes; defining a password in one does not necessarily populate the other.

## 4. Configure company backend inputs

Use [the minimal backend example](../environment-examples/backend/.env.example).
It contains the Postgres DSN, shared main/verifier/embedding gateway, separate
tool-agent gateway, embedding model/dimensions and the user's chosen non-default
limits. Keep existing approved keys, model routes and budgets when copying code.
The examples retain `kimi-k2-6`, `deepseek-v4-flash`, `qwen3-5-122b` and
`qwen3-embedding-4b` exactly as reported; confirm routes only when configuring a
different environment. Writer/verifier token budgets remain 16,384, request
timeout 120 seconds, memory source limit 120,000 characters and candidate pool 40.

URL-encode DSN passwords and match the retained Postgres role/database. The model
API key/base URL also serve embeddings; confirm that the selected route returns
2560 values matching existing Postgres and search vectors. Do not change model
identity or dimensions merely to match a generic template.

The main company Compose file supplies Neo4j and OpenSearch connection values
from its explicit environment entries and private root inputs. Generated Docling
configuration comes from the runtime file described below. They do not need to
be repeated in `backend/.env`. Backend and both workers share the same files.
For direct host Python runs without Compose, supply those service connections
separately; this template targets the company Compose setup.

OpenSearch is selected in the example because it is the user's current setup.
For a genuinely new environment, configure and verify its server/CA/projections
before choosing that backend. A baseline or rollback can deliberately use
`EVIDENCE_SEARCH_BACKEND=postgres`; do not change a working OpenSearch deployment
because an older example used that baseline.

Other omitted fields use code defaults. See [which values are supplied where](../environment-examples/README.md).

### Keep optional search ranking settings off for the baseline

These settings need no lines in your private file while disabled. The code
defaults to `EVIDENCE_RANKING_METHOD=legacy`,
`EVIDENCE_EXACT_MATCH_BOOST_ENABLED=false` and `EVIDENCE_RERANKER_ENABLED=false`.
Add an override only when deliberately testing that experiment; configure a
reranker endpoint/key/model only when enabling a reranker.

The ranking-method switch is Postgres-only; OpenSearch already uses RRF.
An enabled reranker needs a separately approved endpoint matching the adapter
contract; credentials require HTTPS. An environment-only change requires
consumer recreation, without reingestion or a schema migration. Compare one
option at a time using the [quality guide](../quality/testing-and-search-evaluation.md).
The placeholder templates may omit newer optional settings; backend defaults
apply when they are absent. Do not overwrite private files to add a switch.

## 5. Let the Docling manager generate its runtime configuration

Run the temporary manager in chapter 04 to generate:

```text
scripts/company/docling_runtime/.runtime-records/runtime.env
```

It contains `EVIDENCE_CONVERSION_ENGINE=docling`, `DOCLING_BACKEND=http`, loopback URL, converter version `2.92.0`, a timeout of 610 seconds, runtime marker, and a generated private API key. Preserve it with mode 0600, owned by the Coder user; keep its directory at 0700. Do not create a fake token or copy local-container Docling settings over it.

Company Compose loads that file after `backend/.env` into backend and workers. The converter runs on host loopback because the consumers use host networking. A new token or runtime URL requires affected consumers to be recreated; stopping/starting the host process with unchanged records does not.

## 6. Provide the private document search test cases

The company application bind-mounts:

```text
backend/app/evaluation_test/evidence_rag/evaluation_cases.json
```

Obtain the approved existing private file. For an isolated trial, copy the placeholder sample to this exact filename and fill it with approved test data before evaluation. Add it to local excludes and verify it is a regular file before starting backend. Otherwise a missing bind source can become a directory. The placeholder sample is not a usable quality benchmark until reviewed and populated.

## 7. Validate configuration without printing secrets

```sh
test -f .env
test -f backend/.env
test -f infra/sql/postgres.env
test -f backend/app/evaluation_test/evidence_rag/evaluation_cases.json
docker compose config >/dev/null
```

Run the Compose check **after** chapter 04 generates the referenced runtime env. It may fail earlier because the env file is intentionally absent. Do not paste expanded `docker compose config`, full `podman inspect` environments, or private file contents into logs. Do not `source` an arbitrary dotenv file as a shell script; Compose/settings loaders own parsing.

Check the live source for forbidden company provider-specific clients/dependencies before rebuilding, using the provider-neutral preflight or a targeted filename-only scan. The company implementation must not contain active `GeminiTextClient`, `GeminiEmbeddingClient`, `GEMINI_`, `google-genai`, or `langchain-google-genai` paths. Historical raw notes and isolated data-migration literals are separate from deployable code.
