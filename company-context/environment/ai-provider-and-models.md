# Company AI provider and model rules

## Bounded chat context configuration

The prepared context-assembly candidate adds optional positive byte caps:
`AI_CONTEXT_AGENT_MAX_BYTES=65536`, `AI_CONTEXT_WRITER_MAX_BYTES=98304`,
`AI_CONTEXT_VERIFIER_MAX_BYTES=131072`, and `AI_CONTEXT_FALLBACK_MAX_BYTES=65536`.
Defaults work without adding private environment entries. These limit complete
rendered prompt text; they are separate from existing output-token budgets and
are not gateway/model context-window guarantees. Existing model routes, keys,
URLs, TLS, retries and embedding settings stay under company configuration.
No provider counter calls or new dependency is introduced. Deployment and
real-model token fit remain unverified; see the
[source contract](../company_code/docs/ai/current-graph-chat.md#bounded-context-assembly).

## November 6 user-reported current configuration

The user reported `AI_AGENT=kimi-k2-6`, `AI_MODEL_NAME=deepseek-v4-flash`,
`AI_VERIFIER_MODEL=qwen3-5-122b`, `AI_EMBEDDING_MODEL=qwen3-embedding-4b` and
2560 dimensions; main/verifier output budgets are 16384, request timeout 120,
memory source cap 120000 and candidate pool 40. OpenSearch is selected.
The minimal company examples preserve these choices while leaving keys/URLs/DSN
passwords as placeholders. This is user-reported configuration, not a live
connectivity/model-access test. Do not replace it with the old 4096-token or
12000-character generic examples. Model spelling is a gateway route contract.
Other omitted settings use code defaults; generated/Compose connection values
are explained in [the configuration guide](../../handover/environment-examples/README.md).


## V6 withdrawn; no grounding-mode configuration

The V6 claim-level implementation was reverted at the user's request on November
6. It is a suggestion only. `RAG_GROUNDING_MODE` is not used by the restored
application and may be removed from a private env file; no private file was
edited. The earlier V5 verifier remains. Keep all approved provider/model roles,
output budgets, embedding dimensions and gateway/TLS settings unchanged.
See [rollback operations](../../handover/code-changes.md#return-to-v5-after-the-withdrawn-v6-candidate).

## October 22 evaluator and model-role clarification

The company evaluator log confirms `qwen3-5-122b` was selected as the judge.
The user reports `AI_VERIFIER_MAX_OUTPUT_TOKENS=16384`. R27 overrode this with
4,096 at the evaluator call site; one diagnostic request ended with
`finish_reason=length`. R28 removes that override and uses the existing client's
configured defaults. The local client retains its own provider defaults; the
company setting is not copied into local configuration. R28 live success remains
unverified; see [October 22 handover](../archive/sessions/current-session-2026-10-22.md).

| Component | Default role/configuration |
| --- | --- |
| `AIAgentClient` | `AI_AGENT` selects approved tools/arguments and drafts from evidence; Kimi is the example assignment, not a hardcoded live guarantee. |
| `AITextClient` | Generic text-model communication, JSON mode, budgets, logging and retries; normally `AI_MODEL_NAME`, or an explicitly supplied model. |
| `GraphExplanationService` | Builds graph/tool-result explanation prompts and uses `AITextClient()` with `AI_MODEL_NAME`; deterministic fallback on failure. It does not choose the next tool. |
| Offline relevance judge | Explicitly selects `AI_VERIFIER_MODEL`, unless the evaluator-only model override is set; separate from graph explanation and live answer verification. |

Model roles do not imply identical prompt sizes or output needs. On reasoning
models, hidden reasoning may count toward an output budget depending on the
gateway; no usage breakdown was captured in this diagnostic. Keep assignments,
endpoint/TLS and private settings unchanged when applying evaluator fixes.

## Earlier provider baseline

Earlier runtime evidence is recorded in [the September 8 handover](../archive/sessions/current-session-2026-09-08.md).
Live text roles were `deepseek-v4-flash` and verifier `qwen3-5-122b`. The
user-supplied live OpenAI-compatible client requests JSON mode for graph intent,
investigation steps, evidence memory-draft stages, and the R5 evidence document
section-classification stage. This is a source snapshot
only; deployment and gateway acceptance remain unverified.

Company code is provider-neutral. **Do not generate, copy, or retain Gemini-specific company code.** Use the existing `AITextClient` and `AIEmbeddingClient`, the OpenAI-compatible client path, and `AI_*` settings. Before a company build, scan deployable Python, dependency, and environment-example files for Gemini client names, `GEMINI_`, `google-genai`, and `langchain-google-genai`. Preserve legacy `gemini` values only inside clearly labelled data migrations and verbatim historical handovers.

The September 15 candidate adds a third provider-neutral text role:
`AIAgentClient` reads only `AI_AGENT`, `AI_AGENT_API_KEY`, and
`AI_AGENT_BASE_URL` and uses OpenAI-compatible Chat Completions for registered
tool selection and evidence-draft generation. `AI_MODEL_NAME` remains the
tool-free answer writer, and `AI_VERIFIER_MODEL` remains the verifier. The R1
`.env.example` uses a Moonshot direct endpoint and one example model ID only as
local placeholders; a company deployment may route the same `AI_AGENT` role
through the approved internal gateway. R2 and R3 add no environment settings
and must not replace the live `.env`.

A user-reported server log showed `kimi-k2-6`, while R1's example is
`kimi-k2.6`. Treat that spelling difference as an unresolved live-gateway
configuration check. Confirm the exact approved model route before changing
the environment; do not encode either spelling in application identifiers.
Backend-to-provider requests do not appear as separate calls in the browser's
Network panel. Use sanitized backend logs and gateway observability instead.

The current candidate logs AI-agent purpose/model, finish reason, response
size, selected action/tool, retry number, exception type, and HTTP status. It
must not log credentials, complete prompts, full generated answers, or the new
response's tool arguments. See
[the September 15 handover](../archive/sessions/current-session-2026-09-15.md) for the R1-R3
lineage and verification status.

The company gateway routes text work to its configured Qwen, GPT-OSS, or approved DeepSeek model. Preserve the live `.env` assignments rather than guessing a model role from its name. The active consolidated schemas target `AI_EMBEDDING_MODEL=Qwen/Qwen3-Embedding-4B` and `AI_EMBEDDING_DIMENSIONS=2560`. They store vectors as `halfvec(2560)` because pgvector HNSW supports ordinary `vector` only through 2000 dimensions. Provider metadata uses the neutral label `ai`. The numbered conversion migrations are historical rather than part of fresh-database setup.

The provider-neutral OpenAI-compatible `AITextClient` and `Settings` class are
a coupled contract. `Settings` must define the fields used by the client:
`ai_model_api_key`, `ai_model_base_url`, `ai_model_name`, `ai_verifier_model`,
`ai_request_timeout_seconds`, `ai_model_max_output_tokens`, and
`ai_verifier_max_output_tokens`. The matching `.env` uses their `AI_*` names.
Adding a variable to `.env` does not repair a missing field in `config.py`.
Do not retain Gemini defaults or `GEMINI_*` aliases in the company
provider-neutral configuration.

For a structured LangGraph action, the text model must return JSON. If a
gateway model wraps JSON in Markdown or surrounding prose, graph chat needs a
parser that accepts optional fences and extracts the first complete JSON object;
an empty response remains a model/gateway failure and should be logged without
logging credentials or full sensitive prompts.

Mixed-DOCX section classification is also a structured model action. R5 sends
at most eight sections per call, caps each call at 4,096 output tokens, requires
exactly one result for every supplied section ID, and makes one repair retry
before returning the section for manual review. A `finish_reason=stop` response
can still be invalid JSON or invalid schema; do not treat it as a token-limit
failure. Gateway acceptance of `response_format` is verified only after a live
R5 deployment.

The key runtime settings and the historical endpoint behaviour are documented verbatim in [the raw environment note](../archive/raw/other_machine_environment.md) and [the raw consolidated context](../archive/raw/context.md). Do not copy any local credentials, company CA files, or `.env` into source control.
