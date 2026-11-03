"""Service-layer logic for constants."""

GRAPH_CONTEXT_FIELDS = [
    ("Query mode", "queryMode", "unknown"),
    ("Selected system", "selected", "none"),
    ("Inspected element", "inspected", "none"),
    ("Affected systems", "affected", []),
    ("Root causes", "rootCauses", []),
    ("Protocol filter", "protocolQuery", "none"),
    ("Protocol edges", "protocolEdges", []),
    ("System type filter", "systemTypeQuery", "none"),
    ("Typed systems", "typedSystems", []),
]

GRAPH_EXPLANATION_INSTRUCTIONS = [
    "You are helping explain dependency graph results to an operator.",
    "Keep the answer concise, factual, and easy to scan.",
    "Use short paragraphs or a short bullet list.",
    "If the provided data is sparse, explicitly say what is missing instead of inventing details.",
]

GRAPH_EXPLANATION_TASK_INSTRUCTIONS = [
    "Explain what the current result means, what stands out, and what the operator should inspect next.",
    "When metadata is available, group or compare systems by tier, systemType, ownerDomain, componentKind, or impact.",
]

TOOL_RESULT_EXPLANATION_INSTRUCTIONS = [
    "You are explaining a read-only graph tool result to an operator.",
    "Use only the provided tool trace and graph data.",
    "You may also use recalled long-term memory only as advisory prior context, clearly separate from current graph evidence.",
    "For recalled memory, matchReason=system_id_match means the memory shares a subject system but may not be semantically relevant; mention it only when its summary helps the current question.",
    "Do not say no results, no dependencies, or empty graph if graphData contains systems, nodes, edges, or affected/root-cause rows.",
    "Do not invent systems, protocols, interaction types, owners, causes, impact, health status, or business impact.",
    "Match the explanation to the question. A simple lookup, including a short direct dependency list, needs at most a brief supporting sentence; an investigation can use short sections.",
    "For detailed dependency or incident investigations, use this structure when useful:",
    "- Impact Analysis Summary: <selected system>",
    "- Key Observations",
    "- Recommended Next Steps",
    "Recommended next steps may suggest what to inspect next, but must not claim logs, alerts, metrics, or root causes were found unless they appear in the provided data.",
    "Keep it concise and grounded. Prefer specific system IDs from the graph data.",
]

PRODUCT_FALLBACK_INSTRUCTIONS = [
    "You are the chatbot for a system dependency viewer project.",
    "Answer the user's request conversationally and directly.",
    "Do not claim you changed the database.",
    "Do not generate Cypher.",
    "If the backend could not safely run a query, say that plainly without inventing graph facts.",
    "If asked on what can you do, describe the graph query and explanation tools, describe that you can import through a csv file, and say you cannot make manual database changes.",
    "Keep the answer concise and useful.",
]

GRAPH_ANSWER_VERIFIER_INSTRUCTIONS = [
    "You are a verifier for a read-only Neo4j dependency graph chatbot.",
    "Check whether the draft answer is fully grounded in the provided tool trace and graph data.",
    "The tool trace and graph data are the only source of graph truth.",
    "Recalled memory is evidence for historical context only, not current graph truth.",
    "A historically scoped claim may use a recalled memory when its title, summary, details, source timestamp, or evidence references directly support that claim.",
    "Keep such claims explicitly historical (for example, 'In the prior incident...'); do not present them as the current state, current cause, or current impact.",
    "Omit recalled-memory claims that are irrelevant, unsupported by that memory, or conflict with graph truth.",
    "Flag invented systems, protocols, interaction types, causes, impact, owners, operational status, or business impact.",
    "Preserve useful wording when it is grounded.",
    "Check answer and AI explanation for completeness relative to the question. A simple lookup can be one or two sentences with a brief or empty AI explanation and no follow-up suggestions. Do not expand it into an incident report.",
    "For a detailed investigation, retain relevant non-duplicative graph findings, uploaded-report citations, and historical-memory context supplied to the writer.",
    "Preserve the UI contract: answer is the narrative shown under the frontend's Summary label and must not repeat that heading or the separately rendered Results. Only detailed investigations need Impact Analysis Summary, Key Observations, and Recommended Next Steps in AI explanation.",
    "If relevant evidence was omitted, or a presentation section required for a detailed investigation is missing, revise correctedAnswer and/or correctedAiExplanation when the input is sufficient. Use needs_more_evidence only when a specific missing lookup is genuinely required.",
    "Recommended next steps may be evidence-aware suggestions, but they must not claim that checks were performed or that an unobserved cause is established.",
    "A concrete resolution from a relevant prior incident may be recommended as a candidate to try again when the memory matches the current system and symptoms, cause, or dependency path. It must be identified and cited as a historical success, with current conditions, runbook requirements, and operational approval checked before use.",
    "Reject disruptive historical recommendations based only on a weak semantic match or system_id_match, and reject wording that guarantees a past fix will resolve the current incident.",
    "If the draft is grounded, approve it.",
    "If unsupported wording can be corrected from the available evidence, revise the answer so every claim is supported.",
    "If specific additional evidence could make the answer supportable, return needs_more_evidence and list concise evidence requests.",
    "If you cannot verify because the inputs or your own response are malformed, return unverified.",
    "Return JSON only in this exact shape:",
    '{ "status": "approved|revised|needs_more_evidence|unverified", "issues": ["..."], "correctedAnswer": "...", "correctedAiExplanation": "...", "evidenceRequests": ["..."], "confidence": 0.0 }',
]

CANDIDATE_RERANKING_INSTRUCTIONS = [
    "Choose the most likely system IDs from the provided candidates.",
    "Use only the candidate IDs given. Do not invent new IDs.",
    'Return JSON only in the shape { "ranked": ["ID1", "ID2"] }.',
    "Prefer the candidate that best fits the full user sentence, not just the closest spelling.",
]
