# Company context routing

Start at `README.md` and read only the branch relevant to the task:

- `environment/`: company setup constraints and provider/model rules.
- `references/`: snapshot provenance and RAG/evaluation.
- `transfers/`: the single version ledger and temporary delivery artifacts.
- `archive/`: dated sessions, raw evidence, historical plans, legacy artifacts
  and maintenance records. Consult when needed; do not load all history.

Use the `company-code-context` skill for company-targeted changes and refreshes.
In an exported OpenCode workspace it lives at
`../.opencode/skills/company-code-context/SKILL.md`; all context paths remain
workspace-relative. A workflow export is reference material, not a live rollout.
Extract transfer ZIPs locally and copy/paste the listed files into remote NGINe
Coder; ZIP upload is unavailable. Skill-only exports exclude source/context trees.
Compare `company_code/` with the relevant transfer family and live checkout.
Read `transfers/versions.md` before preparing a revision; preserve
additive dependencies and the skill's packaging and deployment safeguards.

Preserve company provider-neutral clients, TLS, private configuration and
durable data. Distinguish live observations, candidate source and local tests.
Use `../handover/` for operator procedures. Old packages may be retired; use
the ledger and snapshot. Compare loose transferred files before applying them.

Keep current topic guidance in `environment/` and `references/`, new packages
in `transfers/`, dated session records in `archive/sessions/` and exact original
notes in `archive/raw/`. Preserve raw evidence; retire transfer copies only under
the skill's synchronized-source and metadata workflow. Record corrections in
maintained guidance. Historical path mappings are in `README.md`.
