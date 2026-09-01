# Company AI provider and model rules

Company code is provider-neutral. Use the existing `AITextClient` and `AIEmbeddingClient`, not Gemini classes, settings, labels, migrations, test names, UI copy, or transfer documentation.

The company gateway routes text work to its configured Qwen and GPT-OSS models. Preserve the live `.env` assignments rather than guessing a model role from its name. Embeddings use `AI_EMBEDDING_MODEL=mxbai-embed`, return native 1024-value vectors, and must not receive a `dimensions` request parameter. Provider metadata uses the neutral label `ai`.

The key runtime settings and the historical endpoint behaviour are documented verbatim in [the raw environment note](raw/other_machine_environment.md) and [the raw consolidated context](raw/context.md). Do not copy any local credentials, company CA files, or `.env` into source control.
