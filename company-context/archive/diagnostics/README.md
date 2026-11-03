# Retained transfer diagnostics and tools

These exceptional artifacts were not treated as deployed production source
during transfer retirement:

- `company_docling_temp_smoke_*`: standalone diagnostic kits and their transport
  variants. They exercise temporary installation and conversion, not app rollout.
- `staging/`: historical AI-agent verification staging, retained because it may
  contain distinct test/debug work.
- `transfer-tools/`: original loose API/package examples and the handover bundle
  builder. These are historical helpers, not current production files.

Their bytes were checked before/after relocation. These are historical versions;
check current environment guidance before executing them. Do not copy the old
files over the current snapshot. Normal work starts at the
[company hub](../../README.md) and [version ledger](../../transfers/versions.md).
