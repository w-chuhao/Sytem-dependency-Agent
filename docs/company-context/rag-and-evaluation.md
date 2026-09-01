# RAG improvements and evaluation

The long-term RAG improvement reference is [Future RAG improvements](../future-rag-improvements.md). Its content was preserved exactly from the supplied strategy material.

The current evaluation harness lives in `backend/app/evaluation_test/evidence_rag/`, with the pytest entrypoint at `backend/tests/test_evidence_rag_evaluation.py`. It evaluates evidence-RAG retrieval/answer quality only; it does not yet test the whole agent's graph-tool versus RAG-tool routing.

For the company machine, use the current copy under [company_code](../../company_code/README.md) and the dated `evidence_rag_evaluation_overlay_2026-08-31.zip` only if the target checkout lacks those files. The case template is deliberately shipped as `.txt` in the transfer archive; rename it to `.json` when preparing the real cases file.

The raw company context records important current constraints: text-based PDF/DOCX/TXT extraction, explicit evidence citations, graph-first impact answers augmented by bounded evidence retrieval, and the temporary `150` token target / `20` token overlap workaround for unstable larger MXBai embedding requests. See [raw context](raw/context.md) for the unabridged history.
