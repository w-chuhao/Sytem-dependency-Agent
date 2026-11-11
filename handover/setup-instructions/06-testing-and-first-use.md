# 06. Start the application and test the main user workflows

[Setup index](README.md) | [Next: maintenance](07-recovery-and-maintenance.md)

## 1. Verify prerequisites and start backend, workers, and frontend

Databases must be ready with the intended schema and retained/test credentials. Docling `status` and `smoke` must pass. The generated runtime env, private benchmark fixture and OpenSearch CA bind source must be regular files. Use compatible provider-neutral company source and worker search settings.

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

## 2. Open the frontend and verify browser API access

On the host, the recorded endpoints are frontend `http://127.0.0.1:8080`, backend `http://127.0.0.1:8000`, API docs `/docs`, and process health `/health`. In Coder, open the approved forwarded frontend port. Do not put host `127.0.0.1` into a remote browser and expect it to refer to the Coder host.

Check one actual browser request in Network. The application uses API-relative frontend build values; old raw notes used proxy-relative routes. Verify the live frontend server/proxy before changing `VITE_*` settings. The generic snapshot Nginx Dockerfile and historical company Vite Preview server are not interchangeable.

An HTTP 200 health result proves process liveness, not Neo4j authentication, worker health, model compatibility or index population. API docs show the exact route models of the deployed image.

## 3. Import a fictional test graph using preview and apply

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

## 4. Upload a test document and inspect indexing results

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

## 5. Test document and memory search before testing chat

```sh
curl --fail -X POST http://127.0.0.1:8000/api/evidence/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"Who is the operational owner of Handover Application?","scopeId":"default-team","limit":5}'
```

Require the owner-containing passage and inspect its source/chunk IDs, citation, lifecycle and scope. For OpenSearch acceptance inspect `searchBackend`/`rankingMethod`; a result from Postgres fallback is not a successful OpenSearch test. Repeat with the intended actual scope if it differs.

For shared search:

```sh
curl --fail -X POST http://127.0.0.1:8000/api/knowledge/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"Handover Application owner","scopeId":"default-team","limit":5}'
```

It can initially return only documents. After an explicitly promoted/eligible memory exists, test a query that should return it and inspect separate backend diagnostics. Verify a draft alone does not appear as active memory and another scope's source does not leak into results.

## 6. Test AI answers, memory review, and saved conversations

Ask: "What systems could be affected by Handover Database?" Verify graph-tool output and highlight. Then ask: "According to the uploaded runbook, who owns Handover Application?" Inspect actual evidence/shared-search tool choice and the owner citation. A bounded search can miss relevant data; the answer must not claim database-wide absence from one empty result.

Generate an editable memory draft from the test source. Inspect title, summary, system IDs and original references. Promote/review through the intended UI path; check job/lifecycle before expecting recall. Confirm rejected/inactive/expired memory is excluded. Ask a historical question and verify memory wording remains historical.

Ask an ambiguous system question and a request to delete/change the graph through chat. Expect clarification or unsupported/write-blocking behavior, not execution. Replay a session. Inspect normal loading/error states and verify narrative, structured results, citations and graph actions all render.

Check answer presentation with the deployed models:

- Ask a simple owner/count/direct-dependency lookup: expect a concise answer and
  no AI explanation section.
- Ask "What could happen if Handover Database is down?": expect potential impact,
  relevant cited history if found, then a final paragraph of supported recovery
  checks. Expect a separate AI explanation of the evidence or its limits.
- Follow with "What should I do next?": expect actions directly in the answer,
  with citations for retrieved procedures or historical fixes. Verify missing
  history is disclosed and no current outage, cause or recovery is invented.

Inspect the tool trace, citations and verifier result together. The
[answer presentation contract](../../docs/ai/conversational-retrieval.md#question-specific-answer-presentation)
is prompt guidance; copying documentation does not change model behavior.

For a blank response, capture response status/body shape, browser exception, tool trace and image identity together. Do not assume converter failure from a memory-only trace.

### Run additional feature-specific checks

After the basic journey, run the [document review, ranking, and continuity checks](../quality/testing-and-search-evaluation.md#test-document-review-search-ranking-chat-history-and-graph-traversal)
for proposals, active-source refresh, session context, saved-chat navigation,
and bounded reachability. Use the same test dataset and deployed image identities.

## 7. Run automated checks in the matching source checkout

Use the [development checks](../quality/testing-and-search-evaluation.md#run-backend-and-frontend-source-checks)
from the matching source checkout. The [local setup](08-local-development.md)
explains development dependencies; production images may omit tests and the
repository-root import layout. Scripted model tests do not qualify the live gateway.

## 8. Benchmark document search and record handover results

Run the [report-v22 evaluator](../quality/testing-and-search-evaluation.md#run-the-document-search-evaluator-report-v22)
with approved populated cases. Follow its report/exit-code interpretation and
[processing-change comparison procedure](../quality/testing-and-search-evaluation.md#compare-search-quality-before-and-after-a-change).
Use a distinct report filename for first-use evidence. This benchmark qualifies
document retrieval; the graph, memory, chat, and browser checks above remain separate.

Record source commit/local changes, image identities, data/index/model versions, commands/results, known gaps and owners in the approved company handover record. A complete setup claim requires functional evidence, not just `podman ps` output.
