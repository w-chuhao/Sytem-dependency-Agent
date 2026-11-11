# Setup chapter map

Start at `README.md` for the order. Chapters `01` and `02` cover host tools,
capacity, CA trust and private configuration; `03` covers containers,
database volumes and schema; `04` restores host Docling; `05` sets up
OpenSearch; `06` starts and tests the app; `07` handles recovery. `08` is the
separate Windows development path, and `09` explains setup principles and extension checks.

Use `../initial-setup.md` for the short first-setup checklist and
`../code-changes.md` for later updates. Keep retained named volumes and
temporary `/tmp` software distinct when documenting recovery.

Chapter 02 owns optional ranking defaults. Chapter 06 links first-use checks to
`../quality/testing-and-search-evaluation.md`, which owns detailed feature checks. Describe setup against the current
application baseline and keep delivery history outside this guide.

Assume the incoming operator already has company access. Focus setup on the
shared company checkout, storage capacity, retained private configuration/data
and ordered service startup. Keep certificate setup conditional on missing or
changed trust; do not repeat access-request onboarding.
