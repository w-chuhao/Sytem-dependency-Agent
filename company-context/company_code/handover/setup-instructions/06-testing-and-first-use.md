# 06. Start the application and verify it end to end

[Setup index](README.md) | [Next: maintenance](07-recovery-and-maintenance.md)

## 1. Confirm prerequisites before startup

Databases must be ready with the intended schema and retained/test credentials. Docling `status` and `smoke` must pass. The generated runtime env, private benchmark fixture and OpenSearch CA bind source must be regular files. Check matched provider-neutral company source and R24 fixes if using shared search.

```sh
test -f scripts/company/docling_runtime/.runtime-records/runtime.env
test -f scripts/company/opensearch_runtime/.runtime-records/root-ca.pem
test -f backend/app/evaluation_test/evidence_rag/evaluation_cases.json
docker compose config >/dev/null
docker compose up -d --no-deps backend
curl --fail http://127.0.0.1:8000/health
```

If the health request initially fails, inspect startup logs and wait for readiness before proceeding. Do not treat `up -d` as synchronous functional success.

```sh
docker compose up -d --no-deps memory-worker
docker compose up -d --no-deps evidence-worker
docker compose up -d --no-deps frontend
podman ps -a
docker compose logs --tail=100 backend memory-worker evidence-worker frontend
```

Check backend and workers use the same image:

```sh
podman inspect backend memory-worker evidence-worker --format '{{.Name}} {{.Image}}'
```

Different image IDs after a backend change require consumer recreation, not a database reset. Verify evidence-worker reaches Docling with the authenticated command in chapter 04. Return to chapter 05 to populate and qualify search.

## 2. Open browser and API

On the host, the recorded endpoints are frontend `http://127.0.0.1:8080`, backend `http://127.0.0.1:8000`, API docs `/docs`, and process health `/health`. In Coder, open the approved forwarded frontend port. Do not put host `127.0.0.1` into a remote browser and expect it to refer to the Coder host.

Check one actual browser request in Network. The current candidate uses API-relative frontend build values; old raw notes used proxy-relative routes. Verify the live frontend server/proxy before changing `VITE_*` settings. The generic snapshot Nginx Dockerfile and historical company Vite Preview server are not interchangeable.

An HTTP 200 health result proves process liveness, not Neo4j authentication, worker health, model compatibility or index population. API docs show the exact route models of the deployed image.

## 3. Seed a small fictional graph through preview/apply

Use an approved test dataset/environment. Local canonical five-column CSV:

```csv
source_node_name,source_node_type,target_node_name,target_node_type,propagate
Handover Database,Internal,Handover Application,Internal,true
Handover Application,Internal,Handover Portal,External,true
```

The company snapshot's parser retains a protocol column. If the deployed template requires that contract, use:

```csv
source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate
Handover Database,Internal,Handover Application,Internal,TCP,true
Handover Application,Internal,Handover Portal,External,HTTPS,true
```

Paste into Import, preview and inspect names/types/edge direction. Explicitly apply only the valid intended test batch. Select the database and show downstream application/portal; select the portal and inspect upstream candidates. Source-to-target is failure-impact direction. Copy stable IDs from returned data rather than guessing slug generation.

Also preview one invalid type/boolean and an ambiguous reference; verify no writes occur and errors identify rows. Do not use clearing scripts to remove test data from a retained graph; use the approved test-data cleanup process or isolated environment.

## 4. Ingest and inspect an approved test document

Create a small local Markdown test file containing only fictional data:

```markdown
# Handover Application runbook

Handover Application supports the fictional Handover Portal.
For this test, its operational owner is Example Operations Team.
The example recovery check is to verify database connectivity before restarting a component.
This is test documentation, not an instruction for a live service.
```

Upload through Import, choose an appropriate category, follow preparation, inspect selected sections and real graph system associations, then explicitly confirm. Follow the evidence job until indexing completes. Inspect extracted text/citations rather than relying on status alone.

Test PDF/OCR separately after approved weights make `pdfReady=true`. Markdown success is insufficient evidence for PDF or table extraction. Original documents/chunks remain evidence; a summary is a derived proposal.

## 5. Test document retrieval before chat

```sh
curl --fail -X POST http://127.0.0.1:8000/api/evidence/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"Who is the operational owner of Handover Application?","scopeId":"default-team","limit":5}'
```

Require the owner-containing passage and inspect its source/chunk IDs, citation, lifecycle and scope. For OpenSearch acceptance inspect `searchBackend`/`rankingMethod`; a result from Postgres fallback is not a successful OpenSearch test. Repeat with the intended actual scope if it differs.

For R23 shared search:

```sh
curl --fail -X POST http://127.0.0.1:8000/api/knowledge/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"Handover Application owner","scopeId":"default-team","limit":5}'
```

It can initially return only documents. After an explicitly promoted/eligible memory exists, test a query that should return it and inspect separate backend diagnostics. Verify a draft alone does not appear as active memory and another scope's source does not leak into results.

## 6. Test chat and review separately

Ask: "What systems could be affected by Handover Database?" Verify graph-tool output and highlight. Then ask: "According to the uploaded runbook, who owns Handover Application?" Inspect actual evidence/shared-search tool choice and the owner citation. A bounded search can miss relevant data; the answer must not claim database-wide absence from one empty result.

Generate an editable memory draft from the test source. Inspect title, summary, system IDs and original references. Promote/review through the intended UI path; check job/lifecycle before expecting recall. Confirm rejected/inactive/expired memory is excluded. Ask a historical question and verify memory wording remains historical.

Ask an ambiguous system question and a request to delete/change the graph through chat. Expect clarification or unsupported/write-blocking behavior, not execution. Replay a session. Inspect normal loading/error states and verify narrative, structured results, citations and graph actions all render.

For a blank response, capture response status/body shape, browser exception, tool trace and image identity together. Do not assume converter failure from a memory-only trace.

## 7. Run source checks in a matching development environment

From the **matching repository root**, with Python test dependencies installed:

```sh
python3 -m pytest backend/tests/test_neo4j_graph_repository.py backend/tests/test_csv_import_service.py -q
python3 -m pytest backend/tests/test_ai_agent_pipeline.py backend/tests/test_graph_chat_service.py -q
python3 -m pytest backend/tests/test_docling_conversion.py backend/tests/test_evidence_service.py -q
```

Confirm the selected company revision has the named tests and their dependencies. Production containers may not contain repository-root tests/import layout. For a full checkout, focused source tests are different from tests inside the app-only image. Do not interpret missing `backend.app`, pytest, or test files as a live product regression.

From a configured frontend checkout, using the approved registry:

```sh
npm ci
npm run typecheck
npm run test
npm run build
```

The personal local environment instructions in chapter 08 explain the virtualenv and separate dev servers. Scripted model tests do not qualify the actual company gateway.

## 8. Retrieval-only benchmark and handover record

Use the [report-v22 evaluator instructions](../quality/verification-and-evaluation.md)
with matching R25-R28 source and approved populated private cases. For a company
container with normal configured settings:

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/first-use-v22.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

This makes real embedding/database/search calls. Add
`-e EVIDENCE_RAG_EVALUATION_AI_JUDGE=1` before `backend` only when optional
AI precision is desired; smoke-test the R28 judge before a full run. The default
and maximum limit are ten. It does not generate answers or test browser routing.
Exit zero means completed execution, not quality passed; missing labels and
uncertain judgments can leave metrics null. Judge/cache failures can save partial
results while exiting nonzero. Inspect report `generatedAt` and separate error counts.

For R29/R30 acceptance, retain a pre-change report, compare retrieval-only R29
filtering first, then dry-run/apply one source with R30 and inspect its chunks,
citations and pending-projection status. Rerun the benchmark under a new report
name, reviewing changed chunk-ID labels. The refresh command does not restart
containers; installing its source still requires the shared-image rebuild.

Record source commit/local changes, image identities, data/index/model versions, commands/results, known gaps and owners in the approved company handover record. A complete setup claim requires functional evidence, not just `podman ps` output.
