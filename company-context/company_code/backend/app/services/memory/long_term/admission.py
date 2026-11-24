"""Admission rules for reusable learnings; model proposals never approve themselves."""

from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
from uuid import UUID

POLICY_VERSION = "reviewed-learning-v1"
KINDS = {"cross_case_learning": "investigation_summary", "recurring_pattern": "failure_pattern",
         "undocumented_outcome": "resolution_note"}


def eligible(memory: dict) -> bool:
    review = ((memory.get("details") or {}).get("admission") or {}).get("review") or {}
    return review.get("version") == POLICY_VERSION and review.get("approved") is True


def candidate_details(proposal: dict) -> dict:
    """Normalize model-authored content, explicitly discarding approval metadata."""
    details = deepcopy(proposal.get("details") or {})
    if not isinstance(details, dict):
        raise ValueError("Candidate details must be an object.")
    raw = details.get("admission") or details
    if not isinstance(raw, dict):
        raise ValueError("Candidate admission must be an object.")
    kind = raw.get("candidateKind")
    if kind not in KINDS or KINDS[kind] != proposal.get("memoryType"):
        raise ValueError("Choose a supported learning candidateKind matching memoryType.")
    rationale = str(raw.get("noveltyRationale") or "").strip()
    conditions = str(raw.get("conditions") or "").strip()
    if not rationale or not conditions:
        raise ValueError("A candidate needs an added-value rationale and applicability conditions.")
    cases = raw.get("cases") or []
    if not isinstance(cases, list) or len(cases) > 6:
        raise ValueError("Provide at most six supporting incident cases.")
    normalized = []
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("Each supporting case must be an object.")
        key = str(case.get("incidentKey") or "").strip()
        refs = case.get("references") or []
        if not key or not isinstance(refs, list) or not 1 <= len(refs) <= 2:
            raise ValueError("Each case needs an incidentKey and one or two original passage references.")
        if any(not isinstance(ref, dict) for ref in refs):
            raise ValueError("Each passage reference must be an object.")
        normalized.append({"incidentKey": key[:160], "incidentDate": str(case.get("incidentDate") or "")[:40],
                           "references": refs})
    minimum = 3 if kind == "recurring_pattern" else 2
    if kind != "undocumented_outcome" and len({case["incidentKey"].casefold() for case in normalized}) < minimum:
        raise ValueError(f"This learning needs at least {minimum} distinct incident cases, not sessions or summaries.")
    statement = str(raw.get("userStatement") or "").strip()
    outcome = str(raw.get("reportedOutcome") or "").strip()
    action = str(raw.get("action") or "").strip()
    if kind == "undocumented_outcome" and (not statement or not outcome or not action):
        raise ValueError("An undocumented outcome requires the user's exact statement, outcome and action.")
    result = {"version": POLICY_VERSION, "candidateKind": kind, "noveltyRationale": rationale[:2000],
              "conditions": conditions[:2000], "cases": normalized, "userStatement": statement[:2000],
              "reportedOutcome": outcome[:1200], "action": action[:1200],
              "uncertainties": str(raw.get("uncertainties") or "")[:2000]}
    result["fingerprint"] = sha256(json.dumps({"type": proposal["memoryType"], "summary": proposal.get("summary"),
        "systems": sorted(proposal.get("systemIds") or []), "cases": sorted(c["incidentKey"].casefold() for c in normalized)},
        sort_keys=True).encode()).hexdigest()
    return result


class MemoryAdmissionService:
    def __init__(self, evidence_repository=None):
        if evidence_repository is None:
            from ....repositories.evidence_repository import EvidenceRepository
            evidence_repository = EvidenceRepository()
        self.evidence_repository = evidence_repository

    def prepare(self, proposal: dict, *, scope_id: str, question: str = "", event_id: str = "",
                session_id: str = "", available_chunk_ids: set[str] | None = None) -> dict:
        admission = candidate_details(proposal)
        if admission["candidateKind"] == "undocumented_outcome":
            statement = admission["userStatement"]
            if not event_id or not session_id or statement not in question:
                raise ValueError("The outcome must quote the current user's statement and retain its server-bound event attribution.")
            admission["statementHash"] = sha256(statement.encode()).hexdigest()
            admission["sourceEventId"] = event_id
            admission["sourceSessionId"] = session_id
        else:
            self.validate_sources(admission, scope_id, available_chunk_ids)
        result = deepcopy(proposal)
        # Only explicitly admitted content survives; raw promotion/approval flags do not.
        result["details"] = {"admission": admission}
        if admission["candidateKind"] == "undocumented_outcome":
            result["sourceText"] = admission["userStatement"]
            result["evidenceReferences"] = [{"type": "user_statement", "eventId": event_id,
                "sessionId": session_id, "quote": admission["userStatement"]}]
        else:
            result["evidenceReferences"] = [ref for case in admission["cases"] for ref in case["references"]]
            result["sourceText"] = "\n".join(ref["quote"] for ref in result["evidenceReferences"])
        return result

    def validate_sources(self, admission: dict, scope_id: str, available_chunk_ids: set[str] | None = None) -> list[dict]:
        refs = [ref for case in admission["cases"] for ref in case["references"]]
        try:
            ids = list(dict.fromkeys(UUID(str(ref["chunkId"])) for ref in refs))
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("Supporting cases require original document chunk IDs.") from error
        if available_chunk_ids is not None and any(str(value) not in available_chunk_ids for value in ids):
            raise ValueError("Learning proposals may use only original passages retrieved in this investigation.")
        rows = self.evidence_repository.active_chunks_by_ids(ids=ids, scope_id=scope_id, system_ids=[], source_id=None, filters={})
        by_id = {str(row["id"]): row for row in rows}
        seen_chunks = set()
        for case in admission["cases"]:
            for ref in case["references"]:
                row = by_id.get(str(ref.get("chunkId")))
                quote = str(ref.get("quote") or "").strip()
                if not row or str(row["source_id"]) != str(ref.get("sourceId")) or not quote or quote not in row["chunk_text"]:
                    raise ValueError("A supporting quote is missing, stale or outside the active team source.")
                if ref.get("sourceChecksum") and row.get("source_checksum") != ref["sourceChecksum"]:
                    raise ValueError("A supporting source changed; re-curate the learning before approval.")
                if str(row["id"]) in seen_chunks:
                    raise ValueError("The same passage cannot count as multiple independent incidents.")
                seen_chunks.add(str(row["id"]))
                ref.update({"type": "evidence_chunk", "citation": row["citation_label"],
                            "sourceChecksum": row.get("source_checksum")})
        return rows

    def review(self, memory: dict, confirmations: dict, reviewer_id: str, scope_id: str) -> dict:
        admission = deepcopy((memory.get("details") or {}).get("admission") or {})
        if admission.get("version") != POLICY_VERSION:
            raise ValueError("Legacy memories need re-curation with source cases or an attributed user outcome before approval.")
        proposal = {"memoryType": memory.get("memory_type") or memory.get("memoryType"), "details": {"admission": admission}}
        candidate_details(proposal)
        if confirmations.get("noveltyConfirmed") is not True or confirmations.get("sourcesConfirmed") is not True:
            raise ValueError("Confirm source support and added value/documentation status before approval.")
        if admission["candidateKind"] == "undocumented_outcome":
            if confirmations.get("outcomeConfirmed") is not True or sha256(admission["userStatement"].encode()).hexdigest() != admission.get("statementHash"):
                raise ValueError("Confirm the attributed outcome and its action before approval.")
        else:
            if confirmations.get("distinctIncidentsConfirmed") is not True:
                raise ValueError("Confirm that the supporting cases are distinct incidents.")
            self.validate_sources(admission, scope_id)
        admission["review"] = {"version": POLICY_VERSION, "approved": True, "reviewedBy": reviewer_id,
                               "reviewedAt": datetime.now(timezone.utc).isoformat(),
                               "confirmations": {key: confirmations.get(key) is True for key in ("noveltyConfirmed", "sourcesConfirmed", "outcomeConfirmed", "distinctIncidentsConfirmed")}}
        return {"admission": admission}


def retrieved_document_ids(response: dict) -> set[str]:
    """Only actual document-returning tools can authorize original-passage references."""
    found = set()
    def visit(value):
        if isinstance(value, dict):
            if value.get("chunkId") and value.get("type") != "long_term_memory" and not value.get("memoryId"):
                found.add(str(value["chunkId"]))
            for item in value.values():
                visit(item)
        elif isinstance(value, list):
            for item in value:
                visit(item)
    for trace in response.get("toolTrace") or []:
        if trace.get("status") == "ok" and trace.get("tool") in {"searchKnowledge", "searchUploadedEvidence", "getEvidenceContext", "getMemorySourceEvidence"}:
            visit(trace.get("result"))
    return found
