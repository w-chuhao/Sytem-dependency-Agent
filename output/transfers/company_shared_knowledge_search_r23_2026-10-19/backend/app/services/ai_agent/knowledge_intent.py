"""Backend-owned decision for when chat must search documented knowledge."""

import re


KNOWLEDGE_TERMS = re.compile(
    r"\b(document|report|runbook|procedure|manual|memory|memories|prior|previous|"
    r"historical|history|incident|outage|mitigation|recommendation|resolution|"
    r"own|owns|owner|ownership|responsible|what happened|what did|how to)\b",
    re.IGNORECASE,
)
EXPLICIT_KNOWLEDGE_TERMS = re.compile(
    r"\b(document|report|runbook|procedure|manual|memory|memories|prior|previous|historical|history)\b",
    re.IGNORECASE,
)
GRAPH_ONLY_TERMS = re.compile(
    r"\b(how many systems|which systems|affected systems|downstream|upstream|"
    r"dependency path|dependencies|graph topology|graph|protocol|impact|root cause|"
    r"how many services|count systems|list systems)\b",
    re.IGNORECASE,
)
INFORMATION_REQUEST = re.compile(r"^\s*(what|who|why|how|where|when|explain|describe|tell me)\b", re.IGNORECASE)


def requires_knowledge_search(question: str) -> bool:
    """Search knowledge for historical/document requests, preserving graph-only turns."""
    value = str(question or "")
    if EXPLICIT_KNOWLEDGE_TERMS.search(value):
        return True
    if GRAPH_ONLY_TERMS.search(value):
        return False
    return bool(KNOWLEDGE_TERMS.search(value) or INFORMATION_REQUEST.search(value))
