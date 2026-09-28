# Context update — 2026-09-03

## Live graph-chat diagnosis

A company Coder graph-chat run reached the configured text model
`deepseek-v4-flash`, then the first LangGraph investigation step failed with
`Expecting value: line 1 column 1 (char 0)`. This is a structured-response
parsing failure, not evidence of an embedding-dimension, pgvector, or Neo4j
failure. The model response was empty or not valid JSON for the tool-loop
parser. The parser should accept optional Markdown fences and surrounding
prose, while preserving an explicit error for an empty response. Do not log
credentials or complete sensitive prompts when diagnosing the response.

The running container verified that both prior graph-chat deployment fixes are
present: `GraphToolRoutingPolicy.has_evidence_intent` and
`LangGraphInvestigationAgentRunner._should_start_with_evidence` both exist.

## Provider configuration contract

The same live run exposed `Settings` missing
`ai_model_max_output_tokens`. This proves a partial provider-neutral rollout:
the deployed `AITextClient` expects OpenAI-compatible configuration while the
copied `config.py` retained a Gemini-oriented shape. Do not fix this with only
an `.env` entry. Update `Settings` and `.env` together so the class defines
the exact properties consumed by the deployed client:

- `ai_model_api_key` / `AI_MODEL_API_KEY`
- `ai_model_base_url` / `AI_MODEL_BASE_URL`
- `ai_model_name` / `AI_MODEL_NAME`
- `ai_verifier_model` / `AI_VERIFIER_MODEL`
- `ai_request_timeout_seconds` / `AI_REQUEST_TIMEOUT_SECONDS`
- `ai_model_max_output_tokens` / `AI_MODEL_MAX_OUTPUT_TOKENS`
- `ai_verifier_max_output_tokens` / `AI_VERIFIER_MAX_OUTPUT_TOKENS`

Keep the active embedding target separate: Qwen3-Embedding-4B uses 2560
dimensions and the existing migration uses `halfvec(2560)`. The Qwen archive's
SQL migration and re-embedding script remain applicable to vector storage, but
its copied stale `config.py` is not a complete company AI-provider overlay.

No live company source, `.env`, credentials, TLS configuration, or volumes
were changed by this context update. Before deployment, compare the live
`ai_clients.py` and `config.py`, then rebuild the shared image and recreate
both `backend` and `memory-worker` without deleting volumes.
