# Handbook R12: document versioning plan

Documentation only. This package does not implement document replacement.

## Baseline and contents

Additive/non-cumulative overlay on handbook R11/R10/R9 or the equivalent current
handbook. R9 incorporates R1-R8. Existing runtime revisions, including company
stored-document refresh and reviewed-learning behavior, remain separate; no
runtime revision needs installing just to read/copy these docs. The plan uses the
saved company candidate, not a verified live deployment. No earlier revision is
bundled cumulatively.

Exact destination files:

- `handover/roadmap/document-versioning.md` (new implementation plan)
- `handover/roadmap/AGENTS.md` (new roadmap agent guidance)
- `handover/AGENTS.md` (navigation)
- `handover/README.md` (navigation)
- `handover/roadmap/future-platform.md` (roadmap link)

No skills, runtime code, tests, private configuration, data, or local context
records are included. This README is local guidance, not a destination file.

## Copy into company Coder

1. Unzip locally into a separate folder outside any checkout.
2. Compare the five files with the live shared company repository. Merge newer
   or conflicting edits, especially in existing navigation files, rather than
   overwriting them. Create the new roadmap files if absent.
3. Copy/paste individual files or their contents into remote NGINe Coder at the
   exact relative paths above. Keep the ZIP and this README local; do not upload
   or extract the ZIP over the live repository.
4. Open `handover/README.md` in Coder, follow the document versioning link, and
   confirm the plan and roadmap AGENTS.md are readable and links resolve.

No commands, rebuilds, restarts, migrations, reindexing, re-embedding, or cleanup
are needed to install these docs. No filename conversion is needed. Implementing
the plan is separate future work.

## Verification and status

Company snapshot, staged files and ZIP members were checked for byte equality.
Local handbook matches except for preserved company-specific AGENTS.md wording. ZIP inventory/CRC and changed handbook relative links were checked.
Application tests/builds were not rerun for Markdown-only edits. Prepared November
27, 2026; sending, live comparison/copying and deployment remain unverified.
