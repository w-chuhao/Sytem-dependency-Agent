# Handover agent guide

> Retained snapshot handbook copy. In this workspace, use the
> [maintained company handbook](../../../handover/README.md) and
> [current company source context](../../references/current-company-code.md#handover-audit-and-current-entry-points).
> This copy predates the November 3 documentation audit; its older source and
> transfer-storage statements do not describe the reconciled candidate.

This folder is the colleague-facing handbook for taking over the company
Linux/Coder deployment. It explains the product, current and planned behavior,
source layout, infrastructure, setup, operations and recovery. It is not a
deployment package or proof that a candidate transfer is running live.
Follow a chapter folder's `AGENTS.md` for its short file map.

## Choose the right document

- Start at `README.md` for the product overview and chapter map.
- `initial-setup.md` is the command guide for a first installation;
  `future-changes.md` covers code updates, low disk space, document processing,
  search repair, workspace refresh and deliberate data operations.
- `setup-instructions/README.md` gives the ordered company setup chapters;
  `company/` covers environment, source authority and operations.
- `architecture/`, `development/`, `data/`, `ai/`, `quality/` and `roadmap/`
  explain their named areas. `environment-examples/` contains templates only.

## How to maintain this handbook

- Write for the incoming operator: explain when to run a command, what it
  changes, and a concrete example. Keep command paths and relative links valid.
- Distinguish the local source, `../company_code/` reference snapshot, dated
  `../output/transfers/` packages and the live company checkout. The live
  checkout, configuration and mounted volumes decide what is actually present.
- Do not claim that a candidate change was deployed unless there is live
  evidence. Keep current implementation distinct from future roadmap items.
- Never place private `.env` values, credentials, CA material, uploaded files
  or model assets in the handbook. Data-clearing commands need explicit scope
  and retained-volume context.
