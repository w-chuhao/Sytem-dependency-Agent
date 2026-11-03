# Context update — 2026-09-01

This update consolidates the company reference materials after the user confirmed that the current repository working tree is the latest company code snapshot.

What changed in this consolidation:

- Created `company_code/`, a 296-file source mirror of the working tree. It covers backend, frontend, Dockerfiles, Compose files, migrations, tests, and docs; it excludes secrets, generated outputs, dependency folders, caches, and Git metadata.
- Converted every top-level `.txt` context record from `output/other_machine_context_2026-08-21/` into an exact `.md` copy under [raw](raw/). The originals remain as provenance records.
- Added this navigation layer so future agents read the live/snapshot/transfer precedence before making a company change.
- Recorded the RAG strategy reference and the evidence-RAG evaluation harness in [RAG and evaluation](rag-and-evaluation.md).

The current working-tree code contains a broad provider-neutral company update: the new AI client module, removed Gemini-specific client module, associated graph/evidence/memory workflow and verifier changes, embedding-schema alignment, focused tests, and documentation naming updates. Treat these as one coordinated snapshot; do not cherry-pick a single old transfer over it without a file-by-file comparison.

When additional company changes are made, refresh `company_code/` from the user-confirmed source and add a dated context note here. If the live company state differs materially from the snapshot, record that difference before replacing this reference.

Evidence-RAG benchmark follow-up: the 2026-09-01 actual-cases overlay removes the template dependency and leaves the company-local `evaluation_cases.json` untouched. It produces per-case source and answer-span diagnostics, closest-evidence excerpts for misses, and `passedCases/totalCases` statistics. `systemIds` is an exact source-association filter; case `filters` are not executed by the evidence-only runner.

Benchmark execution follow-up: live evaluation remains a strict pytest test, so an incomplete benchmark returns exit status `1` even after it writes a valid JSON artifact. This is the intended score signal, not a Docker Compose failure. Reports live first in the named upload volume and can be copied to the Git-ignored `backend/evaluation_reports/` directory for local before/after comparison; do not commit them.

Graph-chat corrective follow-up: the historical provider-neutral cleanup overlay shipped `langgraph_workflow/workflow.py` but omitted the companion `edges.py`, even though the runner inherits `LangGraphWorkflowEdgeMixin` and calls `_should_start_with_evidence`. The resulting partial deployment fails at graph-chat runner construction. Use the dated `company_langgraph_workflow_edge_fix_2026-09-01.zip`; copy only its `edges.py`, rebuild backend and memory-worker, and verify the deployed class exposes that method before testing graph chat. The corrective edge file is an exact byte match for the current snapshot; never reuse the historical cleanup archive as a standalone graph-chat overlay.

Qwen3 embedding follow-up: the requested runtime is `Qwen/Qwen3-Embedding-4B` at 2560 dimensions (not 2056). The dated 2560 overlay migrates evidence and long-term-memory vector columns to `halfvec(2560)`, updates all repository casts and HNSW operator classes, and clears/rebuilds only derived embeddings through a resumable script. It requires pgvector 0.7.0 or newer for `halfvec`; update the live `.env` separately and never transfer it.
