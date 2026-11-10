# Minimal environment examples — handover R5

Prepared November 6, 2026. This narrow replacement contains only configuration
examples and their explanations. It updates the template subset of handover
R1/R2/R3; Markdown-only R4 remains the prior documentation delivery. This is
not a cumulative handbook or application package and does not require copying
those earlier ZIPs to use these examples. Keep the existing handbook/code.

The target is the existing company Compose layout (R22/R24 and the compatible
Docling R9/R10/R11 manager, or equivalent merged behavior): root .env supplies
Compose passwords; backend/.env supplies gateway/DSN inputs; generated Docling
runtime.env is loaded after it. This package does not install that infrastructure
or include V5/V6 application code. No evidence-family revision is created.

## Use the examples

Unzip locally into a separate folder outside your checkout. Copy/paste the
individual files into remote NGINe Coder at their listed relative paths after
comparing existing edits. The ZIP stays outside Coder; no remote unzip is needed.
The transport README stays on your local computer.

These are .example files, not replacements for your working private .env files.
Your current backend/.env already contains the needed settings. You do not need
to replace it or delete its harmless default-valued overrides. Only if a private
file is missing, copy the relevant example to its documented destination and
fill placeholders privately. Keep existing passwords, endpoints, CA setup,
model routes, embedding dimensions and working budgets.

The company backend example now contains 16 deliberate inputs/overrides. It
preserves the user's reported kimi-k2-6 / deepseek-v4-flash / qwen3-5-122b /
qwen3-embedding-4b routes, both 16384-token limits, 120-second timeout,
120000-character source limit and 40-system candidate pool. OpenSearch remains
selected. It omits connections supplied by Compose, Docling-generated values
and unchanged code defaults. It adds no new mandatory environment variable.

The SQL example has only its password; Compose supplies user/database/port.
The frontend example has one public API base; graph/AI URLs are derived.
The Docling example is reference-only: do not copy it into .runtime-records.
Use the manager to generate its real token and private runtime config.
Root postgres.env.example belongs only to the separate standalone development
Compose file; main company deployment uses infra/sql/postgres.env instead.

Copying these examples requires no build, restart, SQL migration, backfill,
document refresh, re-embedding or index rebuild. If you later deliberately change
a real private env value, recreate the affected consumers using the existing
operator procedure. No application/client/Compose code is changed here.

Checks: all 17 maintained local/company/handbook templates parsed successfully;
all matching company/handbook copies agree; both backend Settings classes accept
the keys; reported routes/budgets and omitted defaults were checked; Compose
injection, frontend URL derivation and all seven generated Docling fields were
verified against source. No private env file or certificate was read. Live
configuration and deployment are not established by these checks.

Earlier recorded archives remain historical and unchanged. Use this R5 set for
the current examples instead of taking templates from the old R34/R3 packages.

## Exact included destination paths

- `.env.example`
- `backend/.env.example`
- `frontend/.env.example`
- `infra/sql/postgres.env.example`
- `postgres.env.example`
- `scripts/company/docling_runtime/runtime.env.example`
- `handover/environment-examples/.env.example`
- `handover/environment-examples/backend/.env.example`
- `handover/environment-examples/frontend/.env.example`
- `handover/environment-examples/infra/sql/postgres.env.example`
- `handover/environment-examples/scripts/company/docling_runtime/runtime.env.example`
- `handover/environment-examples/README.md`
- `handover/setup-instructions/02-configuration.md`
