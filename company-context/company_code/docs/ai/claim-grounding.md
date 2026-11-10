# V6 suggestion: claim grounding and feedback

**Status: suggestion only; not implemented.** The V6/R34 implementation was
withdrawn on November 6, 2026 at the user's request. Local and company candidate
code use the V5 answer flow and its existing verifier. V6 status/advisory labels,
structured claim enforcement, feedback controls/API/table creation and the
separate full-investigation evaluator were removed.

## What the suggestion would address

V6 proposed checking whether individual answer claims are supported by cited
passages or graph-tool results, making citations easier to inspect and recording
optional user feedback. This is answer verification and traceability work; it
does not itself improve extraction, embeddings, candidate retrieval or ranking.
No measured retrieval or end-to-end answer-quality benefit was established.

V5 already has document citations, a bounded evidence-gathering workflow,
conversational retrieval, evidence sufficiency and answer-level verification.
These remain implemented. Existing source/chunk IDs, scope checks, source
provenance and approved read-only tools remain intact.

## Conditions before considering a new implementation

- Evaluate representative reviewed questions and correct paraphrases first.
  Preserve meaning across wording differences; exact text matching is insufficient.
- Distinguish a supported paraphrase from an inference or a claim that adds new
  numbers, causation, certainty or current-state assumptions.
- Report unsupported content, contradictory evidence, uncertain judgment,
  invalid references and technical verifier failures separately. None should
  be labelled as proof that a correct statement is false.
- Measure false rejections and answer completeness alongside unsupported-claim
  rate, citation support, abstention, latency and cost. Online verifier approval
  is not an independent quality score.
- Preserve useful answer explanations and recommendations. Avoid enforcing a
  new output format or suppressing correct content without measured benefit.
- Introduce user-facing labels, feedback storage or a full-workflow evaluator
  only through a separately approved design with useful review/operating flows.
  Feedback must not silently retrain models or promote long-term memory.

Any future implementation should use backend-owned evidence identity and access
checks, preserve graph/current-state authority, reuse bounded tools, and remain
separate from retrieval-quality experiments. There is no active V6 configuration
switch, feedback endpoint, migration requirement or evaluator command to run.

## If the withdrawn implementation was previously installed

Use the reviewed V5 rollback files and deployment steps in
[the operator guide](../../handover/code-changes.md#return-to-v5-after-the-withdrawn-v6-candidate).
The old `RAG_GROUNDING_MODE` entry is obsolete and may be removed from private
configuration; it does not control the restored application. Do not delete
existing feedback records during source rollback. An already-created feedback
table can remain unused. No document refresh, re-embedding or search backfill is
needed. Earlier R34 preparation/testing remains historical evidence, not a
current feature or evidence of live installation.

See [future RAG work](../future-rag-improvements.md) and
[the current V5 workflow](conversational-retrieval.md).
