# Context update — 2026-09-01

This update consolidates the company reference materials after the user confirmed that the current repository working tree is the latest company code snapshot.

What changed in this consolidation:

- Created `company_code/`, a 296-file source mirror of the working tree. It covers backend, frontend, Dockerfiles, Compose files, migrations, tests, and docs; it excludes secrets, generated outputs, dependency folders, caches, and Git metadata.
- Converted every top-level `.txt` context record from `output/other_machine_context_2026-08-21/` into an exact `.md` copy under [raw](raw/). The originals remain as provenance records.
- Added this navigation layer so future agents read the live/snapshot/transfer precedence before making a company change.
- Recorded the RAG strategy reference and the evidence-RAG evaluation harness in [RAG and evaluation](rag-and-evaluation.md).

The current working-tree code contains a broad provider-neutral company update: the new AI client module, removed Gemini-specific client module, associated graph/evidence/memory workflow and verifier changes, 1024-vector migration alignment, focused tests, and documentation naming updates. Treat these as one coordinated snapshot; do not cherry-pick a single old transfer over it without a file-by-file comparison.

When additional company changes are made, refresh `company_code/` from the user-confirmed source and add a dated context note here. If the live company state differs materially from the snapshot, record that difference before replacing this reference.
