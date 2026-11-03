# Company context routing

Start at `README.md` and read only the branch relevant to the task:

- `environment/`: company setup constraints and provider/model rules.
- `references/`: snapshot provenance, RAG/evaluation and transfer revision ledger.
- `transfers/`: package selection, manifests and handoff artifacts.
- `archive/`: dated sessions, raw evidence, historical plans, legacy artifacts
  and maintenance records. Consult when needed; do not load all history.

Use the `company-code-context` skill for company-targeted changes and refreshes.
Compare `company_code/` with the relevant transfer family and live checkout.
Read `references/transfer-revisions.md` before preparing a revision; preserve
additive dependencies and the skill's packaging and deployment safeguards.

Preserve company provider-neutral clients, TLS, private configuration and
durable data. Distinguish live observations, candidate source and local tests.
Use `../handover/` for operator procedures. ZIP-only packages are intentional;
inspect their members or extract outside the live target before applying files.

Keep current topic guidance in `environment/` and `references/`, new packages
in `transfers/`, dated session records in `archive/sessions/` and exact original
notes in `archive/raw/`. Preserve raw and packaged bytes; record corrections in
maintained guidance. Historical path mappings are in `README.md`.
