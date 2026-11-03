# Context update — 2026-09-15

This handover records the local company-targeted AI-agent orchestration work,
the user-reported runtime symptoms, and the current transfer lineage. It is not
proof of what is deployed in `/home/coder/projects/cs-innovation`. Compare the
live checkout, environment, and container logs before applying another overlay.

## Current authority decision

The company-targeted graph-chat candidate uses three bounded model roles:

```text
AI_AGENT selects registered tools and prepares an evidence brief
-> AI_MODEL_NAME writes the operator-facing answer without tools
-> AI_VERIFIER_MODEL approves, revises, or requests more evidence
```

`AI_AGENT` is an application-role name, not a provider name. Application code,
prompts, settings, logs, state, and tests remain provider-neutral. The first
example model value is confined to R1's placeholder-only `.env.example`.
Company deployment may use the existing OpenAI-compatible gateway without
renaming the client or application code.

The established frontend presentation remains authoritative. The orchestration
model improves evidence acquisition; it must not redesign the answer:

- `answer` is the detailed narrative displayed below the UI's **Summary**
  label and must not repeat a Summary or Results heading;
- structured `data` remains the authoritative **Results** panel;
- `aiExplanation` contains **Impact Analysis Summary**, **Key Observations**,
  and **Recommended Next Steps**;
- uploaded-report facts and recalled memories enrich those existing sections;
- recalled memories are explicitly historical advisory context, not evidence
  of current graph state or current cause.

## Transfer lineage

The AI-agent tool-orchestration family is additive:

1. `company_ai_agent_tool_orchestration_r1_2026-09-14.zip` introduces the
   separately configured OpenAI-compatible `AIAgentClient`, staged LangGraph
   flow, ten-tool budget, three reasoning/verifier passes, and placeholder-only
   `AI_AGENT*` environment example.
2. `company_ai_agent_tool_orchestration_r2_2026-09-15.zip` supplies the matched
   service/router contract, restores backend routing safety overrides, passes
   full recalled memories and authoritative graph data to the reasoning stage,
   expands representative graph samples from five to ten, and adds sanitized
   AI-agent response/failure metadata logs.
3. `company_ai_agent_tool_orchestration_r3_2026-09-15.zip` is the current
   presentation-compatibility overlay. It requires R1 and R2, restores the
   exact Summary/Results/separate-explanation UI roles, and lets the verifier
   revise `answer` or `aiExplanation` independently.

R3 is intentionally narrow: four production Python files plus README,
manifest, and preflight. It contains no tests, frontend files, configuration,
`.env`, credentials, certificates, migrations, data, or deployment changes.
Its archive SHA-256 is:

```text
c1fbf2298c09bec8c154e15256d8dffd2f15e4688418e98cf73478cdaed90004
```

Do not treat R3 as standalone or skip the R1/R2 prerequisites. R1 contains the
only `.env.example` in this family because later revisions add no settings.
Never replace the live `backend/.env`; merge only approved values.

## Evidence and memory behavior

For an incident, outage, degradation, troubleshooting, dependency-impact, or
system-status request, `AI_AGENT` receives the registered tools and accumulated
evidence. The current prompt asks it to resolve a named system, gather the
current graph evidence, recall relevant long-term memory, and perform a focused
uploaded-evidence search when those tools are available. This can add a tool
round trip but is intended to preserve the richer pre-pipeline report.

The reasoning model receives no tools. It receives the complete evidence brief,
successful evidence, citations, authoritative graph/tool data, full recalled
memory objects, recent history, and the audit trace. Failed tool entries remain
auditable but are not authoritative grounding evidence.

The verifier receives the generated summary and explanation, authoritative
successful tool trace, graph data, and full recalled memories. It may approve,
revise the summary, revise the explanation, revise both, or request specific
additional evidence. Only a `needs_more_evidence` result re-enters `AI_AGENT`.

## User-reported runtime observations

The user reported a live route-contract failure in which a string reached a
routing-policy method, producing an error equivalent to:

```text
'str' object has no attribute 'has_memory_retrieval_intent'
```

The relevant mismatch was a four-argument service call against a five-argument
`classify_route(intent_classifier, routing_policy, question, history,
session_state)` implementation. R2 carries the matched five-argument service
and router files while retaining deterministic backend safety overrides.
Whether the complete R2 pair is deployed live remains unconfirmed.

Later server logs showed graph intent classification followed by:

```text
[AI_AGENT] orchestration step 1 using kimi-k2-6
```

This is runtime evidence that at least the R1-style `AI_AGENT` stage, or an
equivalent manual merge, reached the live backend. It does not prove that every
R1 file was applied as a matched set. There was no subsequent provider-response
metadata. That locates the failure at or
before the provider request/client boundary rather than in tool execution. R2
moves client acquisition inside the logged failure boundary and records safe
error type and HTTP status without logging prompts, credentials, tool
arguments, or generated answers.

The observed model ID `kimi-k2-6` differs from R1's assumed example
`kimi-k2.6`. This is an unresolved configuration check, not proof that either
identifier is valid for the company gateway. Verify the exact approved model
route with the live gateway before changing it. Keep model-specific values out
of application identifiers.

Browser developer tools will show the frontend-to-backend request but not the
backend's server-to-model-provider HTTP call. Inspect backend container logs
and the configured gateway observability for that request.

Neo4j also emitted `UnknownPropertyKeyWarning` for `displayName` in the system
resolution query. This warning means the current graph has no observed
`displayName` property token. It is not by itself a query exception, but the
live repository query should be compared with the current schema and cleaned
up separately if the property is no longer supported. Do not attribute the
AI-agent provider failure to that warning without a corresponding exception.

## Logging contract

The current candidate logs:

- AI-agent stage and configured model ID;
- response finish reason, response character count, JSON mode, action type,
  and selected tool name;
- safe provider failure metadata: purpose, attempt, exception type, and HTTP
  status;
- graph-tool execution status and summarized result;
- reasoning response metadata and verifier outcome;
- existing memory-tool audit events.

It intentionally does not log credentials, full prompts, full AI-agent answer
content, or tool arguments in the new response-metadata log. Existing graph
tool audit logging should still be reviewed against company data-classification
requirements because it may contain backend-owned summarized results.

## Verification and deployment status

- Changed Python source and focused test files passed `py_compile` with the
  available MSYS2 Python runtime.
- R2 and R3 were each extracted and their packaged preflight completed
  successfully.
- Local pytest execution was unavailable: one Windows Python launcher could
  not start and the available MSYS2 Python had no pytest installation.
- No company model endpoint, live checkout, container, database, `.env`, or
  deployment was accessed or changed while preparing R1-R3.

After live file comparison and focused tests, backend Python changes require:

```text
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
```

Do not add `-v`, replace certificates or `.env`, disable TLS verification, or
remove named volumes.
