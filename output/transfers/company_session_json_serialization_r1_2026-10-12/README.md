# Session JSON serialization correction — R1

Graph chat failed while persisting a `tool_call` event through
`PostgresSessionRepository.append_event`: a nested Python UUID reached Psycopg's
default JSON encoder and raised `TypeError: Object of type UUID is not JSON
serializable`. This happens while encoding a JSON parameter, before that INSERT
can be sent to Postgres. Changing PostgreSQL versions or clearing data cannot
repair this Python serialization path.

R1 converts nested UUID values to canonical strings and date/datetime values to
ISO text using a per-value Psycopg JSON dumper. It covers tool/message payloads,
initial session state and state updates. Native SQL UUID parameters, JSON scalar
types, input objects, SQL statements, schemas and global driver settings remain
unchanged. Unsupported object types still raise rather than being silently
stringified. This fixes the supplied finalization traceback; an earlier agent
fallback may have another cause, which requires its earlier log lines.

## Scope and prerequisites

This starts the **session JSON serialization R1** family. It is independent of
Docling R10 and does not replace or incorporate the Docling R1–R10 packages.
No earlier revision exists in this family. It is a one-file additive patch for
the existing company app/session repository, not a cumulative deployment.
Keep previously applied Docling, graph-agent, evidence and database changes.
The supplied file matches the maintained repository's pre-change SQL/interface;
preflight detects conflicting live edits for manual review.

Exact production file (also FILES_TO_COPY.txt):

`backend/app/repositories/postgres_session_repository.py`

Transfer-only files are README.md, FILES_TO_COPY.txt, PRE_DEPLOY_CHECK.py,
BASELINE_SHA256SUMS.txt and SHA256SUMS.txt. No tests, migrations, containers,
dependencies, private settings, documents or data are included.

## Compare and copy

Transfer/extract the folder outside the company checkout. The ZIP is transport
only; deploy the individual path from FILES_TO_COPY.txt.

```bash
TRANSFER_DIR=/home/coder/company-transfers/company_session_json_serialization_r1_2026-10-12
TARGET_REPO=/home/coder/projects/cs-innovation
python3 "$TRANSFER_DIR/PRE_DEPLOY_CHECK.py" "$TARGET_REPO"

while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Merge newer/conflicting live edits instead of copying over them unchanged.
For the reviewed matching baseline, copy the one file:

```bash
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python3 "$TRANSFER_DIR/PRE_DEPLOY_CHECK.py" "$TARGET_REPO" --installed
```

The installed check expects the exact supplied file; intentional manual merges
require separate review. Private env values and credentials are never loaded by
the preflight. Its source scan checks the company provider-neutral boundary.

## Rebuild the shared backend and recreate its consumers

From the actual company checkout, run each command only after the previous one
succeeds. Finish active imports before recreating the workers.

```bash
cd "$TARGET_REPO"
docker compose -f compose.yaml build --no-cache backend
docker compose -f compose.yaml up -d --force-recreate --no-deps backend memory-worker evidence-worker
curl --fail http://127.0.0.1:8000/health
```

Retry the same chat question and confirm its answer/transcript can be saved:

```bash
podman logs --tail 100 backend
```

No Postgres/Neo4j/frontend rebuild, database clearing, volume deletion, schema
migration or Docling reinstall is needed. Preserve the separate interrupted
setup state rather than invoking fresh-setup for this backend patch. A failure
earlier in the agent workflow remains separate from the UUID persistence failure.

## Verification

The original failure was reproduced locally with the real Psycopg JsonbDumper.
After the patch, 18 focused tests passed: six JSON-adapter regression cases plus
the existing session-memory service/repository suite. Coverage includes nested
UUIDs and dates, SQL UUID preservation, create/update state, unchanged JSON
scalars and input values, unsupported-object rejection and no global adapter
changes. Tests remain in company_code/backend/tests/test_postgres_session_json.py
and test_memory_service.py, outside the transfer.

No company deployment, live database INSERT or model request was performed.
Verify the original chat request after rebuilding. Psycopg supports a per-value
JSON dumper: https://www.psycopg.org/psycopg3/docs/basic/adapt.html#json-adaptation
