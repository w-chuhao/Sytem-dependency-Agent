# Context update — 2026-09-07

## Authority and unresolved outcome

User-supplied running-container source and logs are authoritative for this
session. `company_code/` remains a 2026-09-01 base with targeted later edits,
not a refreshed live checkout. In particular, its `ai_clients.py` still uses
the older SDK path and must not replace the live OpenAI-compatible client.
No complete live base client, configuration, or embedding implementation was
provided. Preserve those files and company settings when preparing fixes.

The live investigation failure is **not yet confirmed fixed**. The user
requested debugging/application code without additional Python test files.
Continue with runtime evidence, not another test-inclusive overlay by default.

## Routing decision and observed runtime

The approved design makes the AI classifier select the route and the LangGraph
agent select approved tools. Keyword route overrides and direct graph fallback
after agent failure were removed in the company-targeted edits. Keep backend
tool validation, query construction, and answer verification. Do not describe
the delete-request detector alone as comprehensive write/remediation blocking.

One initial planning/classification attempt plus three retries means four
attempts total; it is not four tool steps. The live client also has its own
transport retries (`max_retries=2`), so an outer attempt may involve multiple
provider requests. Exhaustion retains the existing `unsupported` status.

Live logs show accepted calls to `resolveSystemReference`, `getSystemById`,
and `listAffectedSystems`. The latter returned nine items. At the next step,
four nonempty responses (1039, 1090, 863, and 1108 characters) failed parsing
with `invalid_json`. The subsequent HTTP 200 reports successful HTTP handling,
not a successful investigation. The LangChain deprecation warning is unrelated.

The running `extract_json` was inspected and contains `JSONDecoder.raw_decode`
with Markdown/prose scanning. Rebuilding that same parser is not the remaining
fix. No rejected response content or finish reason was supplied, so prose,
malformed JSON, and truncation remain unconfirmed explanations. Earlier claims
that Markdown wrapping was the proven cause were too strong.

## Live text-client contract

Observed non-secret settings:

| Field | Observed value |
| --- | --- |
| Main model | `deepseek-v4-flash` |
| Verifier model | `qwen3-5-122b` |
| Request timeout | 120 seconds |
| Main output-token limit | 16384 |
| Verifier output-token limit | 8192 |

Container versions: openai 1.109.1, httpx 0.28.1, langgraph 0.6.11,
langchain 0.3.30, langchain-core 0.3.86. The container uses Python 3.13;
the reported host test run used Python 3.12.11.

The live `AITextClient` inherits `_AIClientBase`, calls
`client.chat.completions.create`, sends the entire prompt as one user message,
uses temperature 0 and `max_tokens=self.max_output_tokens`, and reads
`response.choices[0].message.content`. No `response_format` is requested.
The inspected outer planner resends the same prompt after every failure.
Reading the final content field does not demonstrate a reasoning-field mix-up.

## Proposed method replacement — verification pending

A replacement for **only** `AITextClient.generate_text` in the live
`backend/app/services/ai_model/ai_clients.py` was supplied in chat. It:

- Selects JSON mode only for purpose `graph intent classification` or a purpose
  beginning `investigation agent step `.
- Adds `response_format={"type": "json_object"}` and a system instruction
  requiring one JSON object, no fences/prose, and escaped string content.
- Retains plain-text behavior for other purposes, existing transport retries,
  constructor, base client, and embedding implementation.
- Logs purpose, finish reason, content length, JSON-mode flag, exception class,
  and HTTP status without logging prompts or response text.
- Rejects empty choices/content and `finish_reason=length` explicitly.

This method is a proposed live edit, **not included in any September 7 ZIP**
and not applied to the stale snapshot client. Its application and the gateway's
support for JSON mode have not been confirmed. JSON mode is not action-schema
or answer-correctness validation. Corrective retry prompts were recommended
but are not implemented in the supplied method or current planner.

Next: after the user applies the method, build backend; only after success,
recreate backend and memory-worker using the commands in `coder-environment.md`.
Retry the same app question with a real system ID and inspect metadata:

- Accepted final answer: check grounding against the successful tool results.
- HTTP 400: inspect the sanitized provider error before concluding JSON mode
  is unsupported; other request-validation errors can also return 400.
- `finish_reason=length`: investigate truncation/reasoning token usage.
- `finish_reason=stop` plus `invalid_json`: privately inspect one rejected
  response and whether the gateway honors response format.

Do not blindly increase token limits or retries. Avoid permanent raw-response
logging; any private diagnostic capture may contain company evidence.

## Evidence section-review resilience — transfer prepared, deployment unconfirmed

The user reported mixed-DOCX cards showing “AI classification response could
not be read” with a misleading `0% confidence`. This is an evidence-upload
section-classification failure, distinct from the unresolved graph-agent JSON
failure above. The prepared additive overlay is
`company_evidence_section_review_resilience_2026-09-07.zip`.

It changes only `backend/app/services/evidence/service.py`,
`frontend/src/components/import/EvidenceImportPanel.tsx`, and
`frontend/src/styles/controls.css`. Malformed/incomplete section JSON and a
`RuntimeError` from the model now become editable sections with empty category,
`classificationStatus: "unavailable"`, and no numeric confidence. The UI shows
a neutral message, lets the user select a category, and exposes a collapsed
360-character deterministic excerpt. The classifier prompt is capped at 1,200
characters per section. Logs contain only a stage and exception class, never
document text or model output.

The package does not include or require the pending `AITextClient` JSON-mode
replacement. It includes no tests, AI/client/configuration changes, migrations,
or data changes. Before applying, compare the three files against the live
checkout. Rebuild both changed images and recreate their consumers without
removing named volumes:

```text
docker compose build --no-cache backend frontend
docker compose up -d --force-recreate --no-deps backend memory-worker frontend
```

After deployment, upload a mixed DOCX that previously failed classification;
confirm that manual category selection and ingestion remain available, and that
a valid suggestion still displays confidence. No deployment or runtime result
has been supplied yet.

## Tests and transfers

Dummy-system service tests use graph/resolver/model stubs and do not verify
live Neo4j, HTTP endpoints, or DeepSeek output. A reported run had 56 passes
and 10 failures: missing router mocks caused actual gateway calls; retry test
mixins lacked `_build_step_prompt`; some expectations still assumed forced
tools. The r3 test edit attempted to address these. No passing r3 run was
reported, and local checks were syntax-only because pytest was unavailable.
One obsolete expectation remains in
`test_graph_chat_service_does_not_apply_default_grouping_without_explicit_tool_call`:
it expects automatic `recallLongTermMemory` although the fake model does not
select it. Do not label the r3 suite fully verified or infer live correctness.

The image layout exposes `/app/app`; repository tests use `backend.app`.
Repository-root execution requires host dependencies. Container execution
requires test files present and compatible imports; the snapshot Dockerfile
copies application source only. Do not assume running-container tests use newly
edited host source before copy/rebuild. No tests need shipping for the pending
live-client fix.

See `company-context/transfers/README.md` for archive order and limitations. Preserve
historical archives, secrets, TLS/Nexus settings, evidence IDs, and named volumes.
