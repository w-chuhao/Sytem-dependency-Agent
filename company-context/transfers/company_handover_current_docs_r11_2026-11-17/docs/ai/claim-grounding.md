# Proposed claim grounding and feedback

**Status: future work, not implemented.** The current application uses bounded
retrieval, evidence sufficiency and answer-level verification. Claim-level
checking and reviewed user feedback are separate possible extensions.

## Purpose

Check whether individual answer claims are supported by cited passages or
graph-tool results. This concerns answer verification and traceability; it does
not itself improve extraction, embeddings, candidate retrieval or ranking.
The current application already retains source/chunk identities, citations,
team scope, approved read-only tools and an answer verifier.

## Acceptance criteria

- Evaluate reviewed questions and correct paraphrases before adding enforcement.
- Distinguish supported paraphrases from new numbers, causation, certainty or
  current-state assumptions that the evidence does not support.
- Report unsupported claims, contradictions, uncertainty, invalid references and
  technical verifier failures separately.
- Measure false rejections, answer completeness, citation support, abstention,
  latency and cost. A verifier's own approval is not an independent quality score.
- Preserve useful explanations and recommendations; introduce formats or labels
  only when they improve the operator's decisions.
- Design feedback storage/review explicitly. Feedback must not silently retrain
  models or promote long-term memory.

Use backend-owned access checks and bounded approved tools. Keep graph data
authoritative for current topology and documents/memory as historical evidence.
Any future implementation needs focused tests and a controlled deployment plan.

See [future RAG work](../future-rag-improvements.md) and the
[current conversational workflow](conversational-retrieval.md).
