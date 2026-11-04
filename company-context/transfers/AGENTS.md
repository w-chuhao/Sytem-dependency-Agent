# Temporary transfer workflow

Read `README.md` and the relevant family in `versions.md`. Current source is
`../company_code/`; history and prerequisites live in the ledger and linked
metadata/session records. Missing old packages are normal, not a blocker.

Follow the `company-code-context` skill. Synchronize and verify the snapshot
before packaging; retain narrow scope, explicit prerequisites, transport renaming
and manual file-copy instructions. New ZIPs contain only requested destination
files; add a README for required commands/setup. No separate copy lists, hashes,
manifests or helpers unless requested or essential. Verify integrity locally.
Record exact paths, provenance and checks in the single ledger. Do not duplicate
its history in another index or require deleted R1-through-latest archives.

ZIPs are extracted locally, then individual files/contents are copied into remote
NGINe Coder; ZIP upload and remote unzip are unavailable. Skill-only packages
carry only requested skill files plus local instructions, not the source snapshot.

Once source synchronization and metadata are verified, redundant loose staging
copies can be removed. Keep newer unsent ZIPs and one verified latest confirmed-sent ZIP per family.
Only retire an older sent copy after the newer sent copy is verified; retain
revision metadata. User deletion of a sent ZIP changes retention, not delivery history. Record reported sending/removal without
inferring deployment. Preserve unresolved differences or unique diagnostics
outside temporary delivery space. Never recreate retired packages automatically.
