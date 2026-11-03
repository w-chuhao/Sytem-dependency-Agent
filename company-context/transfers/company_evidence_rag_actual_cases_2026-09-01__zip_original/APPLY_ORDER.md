# Apply order

Compare the target checkout with `company_code/` first. Apply this overlay after the historical 2026-08-31 evaluation overlay, if that overlay was used.

For a backend source change on the company machine, rebuild the shared image and recreate both consumers while preserving dependencies and volumes:

```text
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
```

Do not use `-v`, remove named volumes, or copy `evaluation_cases.json` from another environment.
