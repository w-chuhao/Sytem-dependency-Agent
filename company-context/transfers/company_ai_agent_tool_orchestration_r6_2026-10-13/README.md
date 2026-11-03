# Company AI agent tool orchestration R6 — flexible data capabilities

Prepared 2026-10-13. Additive, **not cumulative or standalone**. Not deployed.

The agent chooses and combines approved tools according to the requested facts.
New describeDataCapabilities advertises supported fields and operators;
queryOperationalData supports filtering, projection, ordering, pagination and
aggregation across evidence sources, ingestion jobs, uploaded events and metric
samples. getEvidenceContext expands a retrieved passage with scoped citations.
Backend code validates parameters and constructs read-only parameterized SQL.
The model never supplies SQL or Cypher. Discovery is not factual evidence.
The verifier can request another suitable source for missing facts. There is
no mandatory graph/document/memory order. Unsupported data remains an explicit
capability gap; these tools do not expose arbitrary database tables or live telemetry.

## Required existing baseline

- AI agent orchestration **R1, R2, R3, R4 and R5**, or their equivalent merged
  state. R6 retains their relevant changes in overlapping files; other files
  from those revisions are prerequisites, not included here. In particular,
  R5's intent_routing.py (has_read_only_information_request and company retries)
  and R5 browser presentation must already be installed.
- Existing company evidence/document baseline: evidence-first R5 required by
  agent R2, existing filtered hybrid retrieval, and current Docling R9 plus R10
  correction or equivalent merged state as tracked on October 12. This package
  adds passage_context to the current evidence_repository.py; merge that method
  instead of downgrading a newer live repository. Evidence evaluator revisions
  R16–R19 are separate and are not replaced by this package.
- Existing Postgres evidence schema, team scope, Neo4j, LangGraph, and neutral
  AITextClient/AIEmbeddingClient/AIAgentClient infrastructure. No migrations,
  dependencies, model assignments, environment or deployment config changes.

Company JSON parsing and agent diagnostics are preserved. The local
chat_service/service.py and workflow_state.py changes are omitted because the
company versions already lack the obsolete evidence-first plumbing; copying
local versions would remove company behavior. No provider client, settings,
frontend, tests, credentials, reports or unrelated dirty files are included.

## Exact production files

- `backend/app/repositories/evidence_repository.py`
- `backend/app/repositories/operational_data_repository.py`
- `backend/app/services/ai_agent/constants.py`
- `backend/app/services/ai_agent/langgraph_workflow/edges.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/services/ai_agent/langgraph_workflow/workflow.py`
- `backend/app/services/ai_agent/run_context.py`
- `backend/app/services/ai_agent/tool_execution_guard.py`
- `backend/app/services/ai_agent/tools/dependency_graph.py`
- `backend/app/services/ai_agent/tools/evidence_search.py`
- `backend/app/services/ai_agent/tools/long_term_memory.py`
- `backend/app/services/ai_agent/tools/operational_data.py`
- `backend/app/services/ai_agent/tools/operational_data_schemas.py`
- `backend/app/services/ai_agent/tools/tool_metadata.py`
- `backend/app/services/evidence/context.py`
- `backend/app/services/graph/graph_chat_support.py`
- `backend/app/services/graph_chat/chat_service/routing.py`
- `backend/app/services/graph_chat/constants.py`
- `backend/app/services/memory/tool_trace.py`
- `backend/app/services/operational_data/__init__.py`
- `backend/app/services/operational_data/catalog.py`
- `backend/app/services/operational_data/schemas.py`
- `backend/app/services/operational_data/service.py`
- `backend/app/services/shared/constants.py`

Transfer-only files: README.md, FILES_TO_COPY.txt, preflight.py and MANIFEST.txt.
The manifest hashes every other transfer file. FILES_TO_COPY.txt is the complete
production deployment list; all 24 files are needed together.

MANIFEST.txt contains JSON-formatted hash data under a .txt extension for transfer.
You may rename it to MANIFEST.json after extraction if desired; preflight.py
accepts either name. Do not include the manifest in FILES_TO_COPY.txt or copy it
into the company application. The ZIP contains no .json files.

## Stage, compare, then copy individual files

Carry the ZIP to a directory outside the checkout and extract there. Do not
extract over the live repository. Set TARGET_REPO to the actual existing
checkout (the example is not an instruction to create another checkout).

```sh
mkdir -p "$HOME/transfer-staging"
unzip /path/to/company_ai_agent_tool_orchestration_r6_2026-10-13.zip -d "$HOME/transfer-staging"
TRANSFER_DIR="$HOME/transfer-staging/company_ai_agent_tool_orchestration_r6_2026-10-13"
TARGET_REPO="$HOME/projects/cs-innovation"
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

Stop on a failed preflight. It checks source markers, not proof of all historical
revisions or database compatibility. Resolve missing prerequisites first.
Review the diffs; if there are newer/conflicting live changes, merge those files
manually rather than running the copy loop unchanged. Once the comparison is
resolved, back up existing listed files outside the checkout and copy:

```sh
BACKUP_DIR="$HOME/transfer-backups/agent-r6-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    install -D -m 0644 "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

python3 "$TRANSFER_DIR/preflight.py" --target "$TARGET_REPO"
cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
docker compose ps
docker compose logs --tail=100 backend memory-worker evidence-worker
curl --fail http://127.0.0.1:8000/health
```

Use the configured backend port if different. Keep existing company models,
Nexus, TLS certificates, .env and named volumes. No volume removal or resets.
The ZIP is transport only; deployment uses individual FILES_TO_COPY.txt paths.

## Verification and smoke prompts

74 focused tests passed against a temporary company backend overlay with the
R5 classifier prerequisite and these exact production files. Coverage includes
capability schemas, query validation and scope, aggregation before pagination,
metric units, citation expansion, source selection, verifier follow-up,
invalid-query recovery and existing company pipeline/document behavior.
One old company presentation assertion was updated in the temporary test copy
to match the already-required R5 overview/recommendations contract. Tests stay
local under tmp/company_agent_r6_validation/backend/tests and backend/tests;
they are not packaged. One upstream LangChain deprecation warning remains.
No live company model/database execution or deployment was performed.

Try prompts against records/documents known to exist in the company data:

- "According to our knowledge base, what is the maintenance process for ABC?"
  Expect cited document facts; a system name alone need not trigger Neo4j.
- "How many ingestion jobs are in each status?"
  Expect a grouped aggregation over all matching scoped records, not a page count.
- "Which systems depend on ABC, and what uploaded events mention those systems?"
  Expect graph plus uploaded-event queries using returned stable identifiers.
- "Show more context around that passage."
  The agent must retrieve a chunk in this run before expanding its neighbors.
- "What is ABC's live CPU usage right now?"
  Expect an explicit live-telemetry limitation; uploaded samples are historical.

Inspect tool traces, requested filters, scope, citations and pagination. Tool
selection is model-driven, so these describe grounded outcomes rather than a
hardcoded sequence. A successful health check alone does not validate answers.
