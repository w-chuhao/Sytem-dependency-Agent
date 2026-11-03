# Company transfer agent guide

This folder contains dated candidate packages and historical transfer records
for the separate company Linux/Coder checkout. A ZIP or extracted folder is
transport and review material, not proof of deployment. Read `README.md` here,
`../../company_code/README.md` and
`../references/transfer-revisions.md` before selecting a change.

- Compare the live checkout before copying any file. A later revision can be
  an additive overlay with earlier prerequisites, not a complete replacement.
- Stage ZIPs outside the live repository. Follow each package's README and
  `FILES_TO_COPY.txt`; copy or merge only the listed production paths. Keep
  package README, preflight and hashes in the staging area.
- Preserve historical packages. For a new package, review its revision family,
  state prerequisites and exact file scope, and update the transfer index and
  revision ledger. Do not silently edit an old ZIP or make its extracted folder
  disagree with it.
- ZIP-only revisions are intentional: exact extracted duplicates were removed
  after every member path and SHA256 matched. Inspect the ZIP README and
  manifest, or extract into staging outside the live checkout. The loose R11
  and R30 folders differ from their ZIPs; compare both before using either.
  The hub README maps historical paths embedded in preserved packages.
- Never package secrets, private cases, certificates, model assets or tests by
  default. Run package preflight and integrity checks before handoff, then
  record separately what was verified locally and on the live host.
