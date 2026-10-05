# Company advisory recall verifier — code overlay

This is the code-file version of the advisory recall-verifier fix for the
company/Linux Coder workspace. It follows the earlier company transfer format:
the archive contains full files at the paths where they belong in
`/home/coder/projects/cs-innovation`.

## Included files

- `backend/app/services/memory/long_term/online_evaluation/gate.py`
- `backend/app/services/memory/long_term/online_evaluation/verifier.py`
- `backend/tests/test_long_term_memory.py`

The source behavior is:

- keep `expected` and `acceptable` recalls as verified context;
- block only an explicit `irrelevant` verifier judgment;
- preserve unknown or omitted judgments as `unverified` advisory context;
- retain plausible candidates outside the verifier's top-five sample;
- document that the verifier judges relevance, not whether a successful backend
  result is factually true.

## Company AI adaptation

The supplied `verifier.py` uses the company provider-neutral import:

```python
from ....ai_model import AITextClient
```

It creates `AITextClient(model=self.model)`, so `AI_VERIFIER_MODEL` continues
to select the company GPT-OSS verifier through the existing AI-model module.
It does not include Gemini code. It does not modify the configured Qwen main
model, MXBAI embedding model, 1024-dimensional vectors, environment variables,
or model client implementation.

## Merge into the company checkout

Do not blindly overwrite the live company files. These are complete merge
references, matching the earlier company-overlay approach. First compare the
paths with the company checkout:

```bash
cd /home/coder/projects/cs-innovation
git status --short
diff -u backend/app/services/memory/long_term/online_evaluation/gate.py \
  /path/to/company_advisory_recall_verifier_code_overlay_2026-08-31/backend/app/services/memory/long_term/online_evaluation/gate.py
diff -u backend/app/services/memory/long_term/online_evaluation/verifier.py \
  /path/to/company_advisory_recall_verifier_code_overlay_2026-08-31/backend/app/services/memory/long_term/online_evaluation/verifier.py
```

If the company files already have the same long-term-memory implementation,
copy the three files to the matching repository paths. If they differ, merge
only this fix and retain any company-specific AI client, deployment, or local
changes.

Then verify:

```bash
python -m pytest backend/tests/test_long_term_memory.py -q
python -m compileall -q backend/app/services/memory/long_term
```

## Coder / Podman deployment

The company workspace uses Podman through `docker compose`. Confirm the target
services before deployment:

```bash
docker compose config --services
```

If `backend` and `memory-worker` are present, rebuild and recreate only those
services:

```bash
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
docker compose ps
docker compose logs --tail=100 backend memory-worker
```

Do not add `-v`, delete volumes, prune/reset Podman, modify `.env`, or copy an
AI client module. The update is backend source only and preserves the named
Postgres and Neo4j volumes.
