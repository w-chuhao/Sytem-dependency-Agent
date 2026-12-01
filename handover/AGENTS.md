# Handover agent guide

This folder is the colleague-facing handbook for taking over the company
Linux/Coder deployment. It explains the product, current and planned behavior,
source layout, infrastructure, setup, operations and recovery. It is not a
deployment package or proof that a candidate transfer is running live.
Follow a chapter folder's `AGENTS.md` for its short file map.

## Choose the right document

- Start at `README.md` for the product overview and chapter map.
- `initial-setup.md` is the checklist linking first-installation procedures;
  `code-changes.md` covers code updates, low disk space, document processing,
  search repair, workspace refresh and deliberate data operations.
- `setup-instructions/README.md` gives the ordered company setup chapters;
  `company/` covers environment, source authority and operations.
- `architecture/`, `development/`, `data/`, `ai/`, `quality/` and `roadmap/`
  explain their named areas. `environment-examples/` contains templates only.
- For planned whole-document replacement and version retention, follow
  `roadmap/AGENTS.md` to `roadmap/document-versioning.md`.

## How to maintain this handbook

- Write for the incoming operator: explain when to run a command, what it
  changes, and a concrete example. Keep command paths and relative links valid.
- Distinguish the local source, `../company-context/company_code/` reference snapshot, dated
  `../company-context/transfers/` packages and the live company checkout. The live
  checkout, configuration and mounted volumes decide what is actually present.
- Do not claim that a candidate change was deployed unless there is live
  evidence. Keep current implementation distinct from future roadmap items.
- Never place private `.env` values, credentials, CA material, uploaded files
  or model assets in the handbook. Data-clearing commands need explicit scope
  and retained-volume context.

Write the maintained handbook around the up-to-date application baseline:
capabilities, architecture, setup, operation, and future additions. Keep release
labels, transfer chronology, and old rollout-status commentary in company-context
records rather than repeating them in the handbook. Explain future work as
concrete additions with completion criteria.

Company takeover documentation assumes the operator already has company access.
Start from the shared company repository and explain configuration, storage,
retained data and ordered startup. Keep CA setup conditional on missing/changed
trust; keep personal local development and historical evidence clearly separate.
