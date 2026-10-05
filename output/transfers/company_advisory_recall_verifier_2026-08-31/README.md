# Advisory recall verifier — company/Linux overlay

This small, provider-neutral overlay prevents the long-term-memory recall
verifier from removing useful, plausibly matched context merely because the
verifier returns `unknown` or omits a judgment.

## Behavior after applying

- `expected` and `acceptable` verifier judgments remain verified recall.
- An explicit `irrelevant` judgment still blocks a noisy memory.
- An `unknown` or omitted judgment is returned to Graph Chat as
  `retrievalEvaluation.relevance = "unverified"`: advisory context, not a
  confirmed fact.
- All plausible candidates beyond the verifier's top-five sample are retained
  as advisory unless the verifier explicitly marks them irrelevant.

The verifier continues to judge relevance only. It does not decide whether a
successful backend graph or tool result is factually true.

## Company provider and Coder constraints

This patch intentionally changes none of the company AI-provider integration:

- Keep the existing `AITextClient` and `AIEmbeddingClient` implementation.
- Keep the working Qwen main-model and GPT-OSS verifier-model configuration.
- Keep MXBAI embeddings at their existing native 1024 dimensions.
- Do not copy local Gemini clients, settings, metadata labels, migrations,
  `.env` files, certificates, credentials, Dockerfiles, or Compose files.

The company machine is the Linux Coder workspace at
`/home/coder/projects/cs-innovation`, where `docker compose` delegates to
Podman Compose. This is a backend-source-only update.

## Apply on the company machine

Copy this zip into the company checkout, extract it, and run the following
from the repository root. The check is intentional: the source snapshot here
does not include the company versions of the target files, so never force the
patch onto a different implementation.

```bash
cd /home/coder/projects/cs-innovation
git status --short
git apply --check /path/to/company_advisory_recall_verifier_2026-08-31/verifier_advisory_recall.patch
git apply /path/to/company_advisory_recall_verifier_2026-08-31/verifier_advisory_recall.patch
python -m pytest backend/tests/test_long_term_memory.py -q
python -m compileall -q backend/app/services/memory/long_term
```

If `git apply --check` fails, stop. Compare the current company versions of
the three paths named in the patch and merge the same narrowly defined logic;
do not use `--reject`, overwrite files, or alter the company AI client.

Before deployment, confirm the expected services exist:

```bash
docker compose config --services
```

If both `backend` and `memory-worker` are listed, rebuild and replace only
those consumers:

```bash
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
docker compose ps
docker compose logs --tail=100 backend memory-worker
```

Do not add `-v`, delete volumes, prune Podman storage, reset Podman, or change
the model configuration. The rebuild preserves the named Postgres and Neo4j
volumes.

## Runtime check

Ask Graph Chat a question that recalls a known relevant long-term-memory item.
The answer may treat the item as supporting context, but must not claim an
`unverified` memory is a confirmed current fact without current graph/tool or
other cited evidence. Confirm an explicitly irrelevant memory still does not
appear.
