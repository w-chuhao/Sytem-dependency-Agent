# Company AI provider and model rules

Latest runtime evidence and pending JSON-mode method replacement are recorded
in [the September 7 handover](current-session-2026-09-07.md). Live text roles
were `deepseek-v4-flash` and verifier `qwen3-5-122b`. JSON mode support and
resolution of the final-response parsing failure remain unverified. The
snapshot `ai_clients.py` is not the inspected live OpenAI-compatible client.

Company code is provider-neutral. Use the existing `AITextClient` and `AIEmbeddingClient`, not Gemini classes, settings, labels, migrations, test names, UI copy, or transfer documentation.

The company gateway routes text work to its configured Qwen, GPT-OSS, or approved DeepSeek model. Preserve the live `.env` assignments rather than guessing a model role from its name. The current embedding migration targets `AI_EMBEDDING_MODEL=Qwen/Qwen3-Embedding-4B` and `AI_EMBEDDING_DIMENSIONS=2560`. It stores vectors as `halfvec(2560)` because pgvector HNSW supports ordinary `vector` only through 2000 dimensions. Provider metadata uses the neutral label `ai`.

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

The key runtime settings and the historical endpoint behaviour are documented verbatim in [the raw environment note](raw/other_machine_environment.md) and [the raw consolidated context](raw/context.md). Do not copy any local credentials, company CA files, or `.env` into source control.
