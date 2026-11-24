"""Validate model-proposed evidence coverage against this run's executed tools."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field


GRAPH_FACT_TOOLS = {
    "getSystemById", "listSystems", "countSystems", "listSystemTypes", "getSystemsByType",
    "groupSystemsByType", "getDownstreamGraph", "listAffectedSystems", "listRootCauses",
    "getFullGraph", "queryDependencyGraph",
}
DOCUMENT_TOOLS = {"searchUploadedEvidence", "searchKnowledge", "getEvidenceContext", "getMemorySourceEvidence"}
MAX_SUFFICIENCY_LOOKUPS = 2
EvidenceStep = Annotated[int, Field(strict=True, ge=1)]
MissingPart = Annotated[str, Field(min_length=1, max_length=500)]


class AnsweredPart(BaseModel):
    model_config = ConfigDict(extra="forbid")
    part: str = Field(min_length=1, max_length=500)
    source: Literal["graph", "document", "memory", "operational"]
    evidenceSteps: list[EvidenceStep] = Field(min_length=1, max_length=10)


class EvidenceLookup(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool: str = Field(min_length=1, max_length=100)
    args: dict[str, Any] = Field(default_factory=dict)
    reason: str = Field(default="Resolve missing evidence.", max_length=500)


class EvidenceSufficiency(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sufficient: bool = Field(strict=True)
    answeredParts: list[AnsweredPart] = Field(default_factory=list, max_length=10)
    missingParts: list[MissingPart] = Field(default_factory=list, max_length=10)
    nextTools: list[EvidenceLookup] = Field(default_factory=list, max_length=1)


def validate_sufficiency(proposal: Any, trace: list[dict[str, Any]]) -> dict[str, Any]:
    """A model cannot turn failed lookups or document passages into graph facts.

    This checks evidence provenance, not semantic entailment; the answer verifier
    still checks whether the actual evidence supports the generated answer.
    """
    assessment = EvidenceSufficiency.model_validate(proposal).model_dump()
    steps = {item.get("step"): item for item in trace if item.get("status") == "ok"}
    accepted = []
    missing = list(assessment["missingParts"])
    for part in assessment["answeredParts"]:
        evidence = [steps.get(step) for step in part["evidenceSteps"]]
        allowed = {
            "graph": GRAPH_FACT_TOOLS,
            "document": DOCUMENT_TOOLS,
            "memory": {"recallLongTermMemory", "searchKnowledge"},
            "operational": {"queryOperationalData"},
        }[part["source"]]
        if evidence and all(item and item.get("tool") in allowed
                            and _has_source_content(item, part["source"]) for item in evidence):
            accepted.append(part)
        else:
            missing.append(part["part"])
    failures = source_failures(trace)
    missing = list(dict.fromkeys(missing))
    return {**assessment, "answeredParts": accepted, "missingParts": missing,
            "sourceFailures": failures,
            "sufficient": bool(assessment["sufficient"] and accepted and not missing and not assessment["nextTools"])}


def source_failures(trace: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep execution errors distinct from successful searches with no hits."""
    return [
        {"tool": item.get("tool"), "step": item.get("step"), "errorType": item.get("errorType")}
        for item in trace if item.get("status") == "error"
    ]


def _has_source_content(item: dict[str, Any], source: str) -> bool:
    """Combined search must actually return the proposed evidence category."""
    result = item.get("result")
    if source in {"graph", "operational"}:
        return True
    if not isinstance(result, dict):
        return False
    if item.get("tool") == "recallLongTermMemory":
        return bool(result.get("sample"))
    results = result.get("results") or []
    if item.get("tool") == "searchKnowledge":
        required_type = "evidence_chunk" if source == "document" else "long_term_memory"
        return any(isinstance(hit, dict) and hit.get("type") == required_type for hit in results)
    return bool(results)
