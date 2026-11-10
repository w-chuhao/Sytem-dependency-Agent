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
POSTGRES_USER=postgres
POSTGRES_DB=postgres
POSTGRES_PASSWORD=REPLACE_WITH_THE_PRIVATE_STORED_POSTGRES_PASSWORD
```

The service listens on 5434. The retained volume is PostgreSQL 18. Its entrypoint reuses that cluster instead of initializing another one. Root `.env` and this SQL env file have separate purposes; defining a password in one does not necessarily populate the other.

## 4. Configure database connections and company AI in `backend/.env`

Use the company settings/client pair and the current approved gateway. Representative field layout:

```dotenv
NEO4J_URI=bolt://127.0.0.1:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=REPLACE_WITH_PRIVATE_STORED_NEO4J_PASSWORD
POSTGRES_DSN=postgresql://postgres:URL_ENCODED_PRIVATE_PASSWORD@127.0.0.1:5434/postgres
AI_MODEL_API_KEY=REPLACE_PRIVATELY
AI_MODEL_BASE_URL=https://APPROVED_COMPANY_GATEWAY/v1
AI_MODEL_NAME=APPROVED_MAIN_MODEL_ID
AI_VERIFIER_MODEL=APPROVED_VERIFIER_MODEL_ID
AI_AGENT=APPROVED_TOOL_AGENT_MODEL_ID
AI_AGENT_API_KEY=REPLACE_PRIVATELY
AI_AGENT_BASE_URL=https://APPROVED_AGENT_GATEWAY/v1
AI_REQUEST_TIMEOUT_SECONDS=90
AI_MODEL_MAX_OUTPUT_TOKENS=4096
AI_VERIFIER_MAX_OUTPUT_TOKENS=4096
AI_EMBEDDING_MODEL=Qwen/Qwen3-Embedding-4B
AI_EMBEDDING_DIMENSIONS=2560
EVIDENCE_SEARCH_BACKEND=postgres
OPENSEARCH_EVIDENCE_INDEX=evidence-chunks-v1
OPENSEARCH_MEMORY_INDEX=memory-chunks-v1
EVIDENCE_CHUNK_TOKEN_TARGET=150
EVIDENCE_CHUNK_TOKEN_OVERLAP=20
```

These are placeholders, not live gateway addresses/model assignments. Preserve existing main/verifier roles; dated logs showed DeepSeek main and Qwen verifier. Confirm the tool agent route's exact approved spelling. The company client uses the configured compatible gateway for embeddings; check that it supports the Qwen route and returns exactly 2560 values. Do not infer embeddings from a successful text-model request.

URL-encode special characters in a DSN password. Do not print a DSN or pass it in an incident screenshot. Initialization and migration commands in later chapters select the same `postgres` database; if the live deployment intentionally uses another database/role, adapt all consumers and commands together.

Company Compose overrides some backend env values, including Neo4j settings and OpenSearch connection credentials/CA path. OpenSearch configuration leaves search-backend selection in `backend/.env`; start with `postgres` while establishing the baseline, populate/verify projections, then switch to `opensearch` or `auto`. The memory worker receives the same search settings and CA mount.

### Keep optional search ranking settings off for the baseline

Leave experiments at their defaults while establishing acceptance:

```dotenv
EVIDENCE_RANKING_METHOD=legacy
EVIDENCE_EXACT_MATCH_BOOST_ENABLED=false
EVIDENCE_RERANKER_ENABLED=false
EVIDENCE_RERANKER_URL=
EVIDENCE_RERANKER_API_KEY=
EVIDENCE_RERANKER_MODEL=
EVIDENCE_RERANKER_CANDIDATE_LIMIT=40
EVIDENCE_RERANKER_MAX_CHARS=4000
EVIDENCE_RERANKER_TIMEOUT_SECONDS=3
```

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
