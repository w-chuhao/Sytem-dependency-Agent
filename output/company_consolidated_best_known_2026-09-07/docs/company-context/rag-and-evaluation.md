# RAG improvements and evaluation

The long-term RAG improvement reference is [Future RAG improvements](../future-rag-improvements.md). Its content was preserved exactly from the supplied strategy material.

The current evaluation harness lives in `backend/app/evaluation_test/evidence_rag/`, with the pytest entrypoint at `backend/tests/test_evidence_rag_evaluation.py`. It evaluates evidence-RAG retrieval/answer quality only; it does not yet test the whole agent's graph-tool versus RAG-tool routing.

For the company machine, use the current snapshot and the 2026-09-01 actual-cases overlay. The company keeps its filled `evaluation_cases.json` locally; it is not transferred because it contains environment-specific uploaded-evidence IDs. The harness has no template dependency, supports whitespace-normalized paragraph spans, prints case-by-case diagnostics, and can persist an opt-in before/after report.

The benchmark is strict: a failed case returns pytest exit status `1` even when
the report was written successfully. Reports are written to the persistent
upload volume and may be copied into the Git-ignored
`backend/evaluation_reports/` directory for local comparison; they must not be
committed because they include internal evidence identifiers and excerpts.

The raw company context records important historical constraints: text-based PDF/DOCX/TXT extraction, explicit evidence citations, graph-first impact answers augmented by bounded evidence retrieval, and the temporary `150` token target / `20` token overlap workaround. The active Qwen3-Embedding-4B migration replaces the historical MXBai vector setup with `halfvec(2560)` and a full re-embedding pass. See [raw context](raw/context.md) for the unabridged history.
