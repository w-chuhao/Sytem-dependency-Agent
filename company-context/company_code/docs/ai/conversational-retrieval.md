# Conversational retrieval and evidence sufficiency

Implemented in the local backend. Company deployment and live-model quality
have not been validated by the offline tests.

## Follow-up retrieval

Request preparation retains `question` and adds `retrievalContext` containing
the original question, a bounded retrieval query, the nearest prior user question,
and up to five previous result-system hints. Only explicit follow-up wording
uses prior context; explicit topic changes keep the new question. Assistant
answers are not copied into the derived query. Context comes from at most six
recent turns; the query is capped at 2,000 characters.

The fallback query combines the current request with its prior user question.
The agent can construct a more precise standalone search using those hints and
current tool-resolved system IDs. Backend-required shared search uses the derived
query immediately. Document searches that repeat the original question also use
it. Explicit model-selected queries remain unchanged. System/source/date filters
and authorized team scope are never inherited by this helper.

The runner returns `retrievalContext`; actual search arguments remain in
`toolTrace`. The original question remains authoritative for answer writing,
system-resolution guards, and verification.

## Structured coverage and bounded lookups

The agent's draft includes `evidenceSufficiency`:

```json
{
  "sufficient": false,
  "answeredParts": [
    {"part": "Recovery procedure", "source": "document", "evidenceSteps": [1]}
  ],
  "missingParts": ["Current downstream impact"],
  "nextTools": [
    {"tool": "listAffectedSystems", "args": {"systemId": "AUTH-SVC"},
     "reason": "Read current downstream relationships"}
  ]
}
```

Sources are `graph`, `document`, `memory`, and `operational`. The backend checks
that cited steps succeeded and used a tool for the proposed source category.
Combined knowledge search must actually contain that category's results.
Failed lookups, empty document searches, capability descriptions, and system
resolution alone do not support factual graph/document coverage. Invalid
coverage moves the requested part to `missingParts`. Execution errors are
recorded separately in `sourceFailures`; successful empty searches are not
execution failures.

At most one next lookup is proposed per assessment and two are scheduled per
run. Each must be a registered read-only tool and uses the existing argument,
system-resolution, scope, context-window, and global tool-budget guards.
Recovery reserves the final tool-budget slot so it can return a partial answer
instead of exhausting the existing tool loop.
Identical previously executed calls are not scheduled again. Parent expansion
continues to require a chunk retrieved in this run and the existing bounded
window. Model-selected ordinary tools and verifier recovery still share the
global tool/review budgets.

When no useful lookup can run, coverage and remaining gaps go to the answer
writer and verifier. They must provide supported facts and precise limitations.
Coverage decisions and scheduled actions appear in `orchestrationTrace`.
Clients that omit coverage retain the existing verifier path and are explicitly
marked `not_provided`; they are not marked sufficient. Malformed assessments
are treated as incomplete coverage. These provenance checks do not prove
semantic entailment: the answer verifier remains responsible for checking the
answer against the evidence. Claim-level grounding is only a [claim-grounding proposal](claim-grounding.md); it is not implemented.

## Verification

`backend/tests/test_conversational_retrieval.py` exercises follow-ups, topic
changes, query bounds, preserved filters, mixed graph/document recovery,
failed/empty lookups, incorrect provenance, forbidden actions, duplicate
prevention, and both local and global budgets. Tests use scripted model
responses without external services. Evaluate real follow-ups and multi-part
questions against the deployed models before claiming a quality improvement.

## Question-specific answer presentation

Writer and verifier prompts agree on the requested layout. Outage-impact answers
present supported potential impact, relevant cited historical context when
retrieved, then recovery/check suggestions in the final answer paragraph.
Next-step/troubleshooting/recovery requests lead with actions in answer.
Missing relevant historical support is disclosed; only justified evidence-gathering
checks are suggested in that case. Every non-simple investigation/explanatory answer also requests aiExplanation:
evidence-based rationale, implications, context or limitations without duplicating
the main answer. It may include supported advice but is not limited to it. Only
simple fact/count/system/direct-dependency lookups leave it empty. The UI labels
this section AI explanation; requested actions remain directly in answer. Plain lookups/counts stay concise.
This is conditional prompt guidance, not a new schema or code format validator.
The explanation interprets the result rather than narrating retrieval: connect
supported findings to consequences, explain why a documented past incident is
relevant, and identify the specific unresolved fact. Document incident passages
and recalled memories can both supply history; an empty memory list is not
evidence that no history was retrieved. Cite the supporting incident inline and
keep retrieval metadata in traces unless the user asks about it. The verifier
must reconcile the Overview and explanation against the same evidence, correcting
contradictions without erasing valid historical facts or inventing present causes.
Check live output against retrieved evidence and verifier revisions using the
[first-use examples](../../handover/setup-instructions/06-testing-and-first-use.md#6-test-ai-answers-memory-review-and-saved-conversations).
Offline retrieval tests do not establish live-model compliance with this layout.


## Reviewed memory and independent document evidence

Ingestion offers a temporary AI overview and no memory promotion. Reusable
learning requires distinct incident sources or an attributed undocumented user
outcome and explicit human approval. Legacy memories remain stored but excluded
from recall until re-curated. Document search is independent; at most two
approved memories supplement a query. Conditional original-source lookup uses
`getMemorySourceEvidence` for current-run memory IDs, bounded to two calls/six
passage anchors within the normal tool budget. Missing originals permit
attributed summary-level history only. Writer/verifier receive source outcomes
and coverage omissions. See [current memory policy](current-memory.md).
