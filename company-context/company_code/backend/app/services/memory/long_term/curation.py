"""Service-layer logic for graph chat memory curation."""

import json
from typing import Any

from ...ai_model import AITextClient
from ...graph import SystemReferenceResolver, extract_json
from .constants import LONG_TERM_MEMORY_TYPES
from .metadata import normalize_optional_metadata


MEMORY_CURATION_INSTRUCTIONS = [
    "Extract only a concrete user-reported outcome/action not yet documented in the knowledge base.",
    "Use resolution_note only. Plain reports, summaries, preferences and unsupported patterns must return shouldStore=false.",
    "Do not invent facts or systems. Attribute the outcome to the user and quote the exact current userStatement.",
    "Proposal details.admission must include candidateKind=undocumented_outcome, userStatement, reportedOutcome, action, noveltyRationale, conditions, uncertainties and cases=[].",
    "Require at least one grounded subject systemId, title, summary and numeric confidence. Human review is always required.",
    "Return JSON only with shouldStore, reason, proposal. Never include secrets or raw transcripts.",
]



class MemoryCurationService:
    """Encapsulates memory curation service behavior."""

    def __init__(
        self,
        model_client: AITextClient | None = None,
        resolver: SystemReferenceResolver | None = None,
    ):
        """Internal helper for initialize the instance."""
        self.model_client = model_client or AITextClient()
        self.resolver = resolver

    def curate(
        self,
        question: str,
        history: list[dict[str, Any]],
        resolver: SystemReferenceResolver,
    ) -> dict[str, Any]:
        """Extract manually supplied incident/postmortem text into long-term memory proposals."""
        active_resolver = self.resolver or resolver
        proposal_result = self._extract_proposal(question, history)
        if not proposal_result.get("shouldStore"):
            return self._unsupported_response(
                proposal_result.get("reason") or "The submitted text is not specific enough for long-term memory."
            )

        proposal = proposal_result.get("proposal") if isinstance(proposal_result.get("proposal"), dict) else {}
        proposal = self._normalize_proposal(question, proposal, active_resolver)
        if not proposal:
            return self._unsupported_response("The submitted text did not produce a valid long-term memory proposal.")

        return {
            "status": "ok",
            "intent": "memoryCuration",
            "message": "Prepared a long-term memory proposal from the submitted operational report.",
            "answer": "I prepared this report for long-term memory validation. It requires backend validation and explicit human approval before recall.",
            "data": {"proposal": self._display_proposal(proposal)},
            "toolTrace": [
                {
                    "step": 1,
                    "tool": "proposeLongTermMemory",
                    "status": "ok",
                    "args": {
                        "memoryType": proposal["memoryType"],
                        "title": proposal["title"],
                        "systemIds": proposal.get("systemIds") or [],
                    },
                    "reason": "Curated a user-provided operational report into an advisory long-term memory proposal.",
                    "result": {"status": "proposed"},
                    "source": "long_term_memory",
                }
            ],
            "longTermMemoryProposals": [proposal],
        }

    def _extract_proposal(self, question: str, history: list[dict[str, Any]]) -> dict[str, Any]:
        """Internal helper for extract proposal."""
        try:
            parsed = extract_json(
                self.model_client.generate_text(
                    self._build_prompt(question, history),
                    "memory curation extraction",
                )
            )
        except Exception as error:
            return {"shouldStore": False, "reason": str(error) or "Memory curation extraction failed."}

        if not isinstance(parsed, dict):
            return {"shouldStore": False, "reason": "Memory curation returned a non-object response."}
        return parsed

    def _build_prompt(self, question: str, history: list[dict[str, Any]]) -> str:
        """Internal helper for build prompt."""
        return "\n".join(
            [
                *MEMORY_CURATION_INSTRUCTIONS,
                "",
                "",
                f"Recent conversation: {json.dumps(history[-6:], ensure_ascii=True)}",
                f"User submitted report: {question}",
            ]
        )

    def _normalize_proposal(
        self,
        question: str,
        proposal: dict[str, Any],
        resolver: SystemReferenceResolver,
    ) -> dict[str, Any]:
        """Internal helper for normalize proposal."""
        memory_type = str(proposal.get("memoryType") or "").strip()
        if memory_type != "resolution_note":
            return {}

        title = " ".join(str(proposal.get("title") or "").split())
        summary = " ".join(str(proposal.get("summary") or "").split())
        if not title or not summary:
            return {}

        system_ids = self._resolve_system_ids(question, proposal.get("systemIds"), resolver)
        if not system_ids:
            return {}
        metadata = normalize_optional_metadata(proposal)
        dependency_path_system_ids = self._resolve_system_ids(
            question, metadata["dependencyPathSystemIds"], resolver
        )
        source_timestamp = metadata["sourceTimestamp"]

        return {
            "memoryType": memory_type,
            "title": title,
            "summary": summary,
            "confidence": self._bounded_confidence(proposal.get("confidence")),
            "systemIds": system_ids,
            "symptomLabels": metadata["symptomLabels"],
            "causeLabels": metadata["causeLabels"],
            "resolutionLabels": metadata["resolutionLabels"],
            "incidentClass": metadata["incidentClass"],
            "dependencyPathSystemIds": dependency_path_system_ids,
            "sourceTimestamp": source_timestamp.isoformat() if source_timestamp else "",
            "details": proposal.get("details") if isinstance(proposal.get("details"), dict) else {},
            "evidenceReferences": [
                {
                    "type": "manual_incident_report",
                    "source": "user_provided_historic_report",
                    "description": "User explicitly submitted this operational report for long-term memory curation.",
                }
            ],
            "sourceText": question,
            "embeddingText": self._build_embedding_text(
                memory_type, title, summary, proposal.get("details"), metadata, dependency_path_system_ids
            ),
        }

    def _resolve_system_ids(
        self,
        question: str,
        value: Any,
        resolver: SystemReferenceResolver,
    ) -> list[str]:
        """Internal helper for resolve system ids."""
        if not isinstance(value, list):
            return []

        system_ids = []
        for item in value[:20]:
            raw_system_id = str(item or "").strip()
            if not raw_system_id:
                continue
            try:
                resolved = resolver.resolve(question, raw_system_id)
            except Exception:
                resolved = {}
            system_id = str(resolved.get("resolvedSystemId") or raw_system_id).strip()
            if system_id:
                system_ids.append(system_id)
        return list(dict.fromkeys(system_ids))

    def _build_embedding_text(
        self,
        memory_type: str,
        title: str,
        summary: str,
        details: Any,
        metadata: dict[str, Any],
        dependency_path_system_ids: list[str],
    ) -> str:
        """Internal helper for build embedding text."""
        parts = [f"type: {memory_type}", f"title: {title}", f"summary: {summary}"]
        if isinstance(details, dict):
            for key in ("likelyCause", "impact", "resolution", "dependencyPath", "observedSignals"):
                value = details.get(key)
                if value:
                    parts.append(f"{key}: {value}")
        for key in ("symptomLabels", "causeLabels", "resolutionLabels"):
            if metadata.get(key):
                parts.append(f"{key}: {', '.join(metadata[key])}")
        if metadata.get("incidentClass"):
            parts.append(f"incidentClass: {metadata['incidentClass']}")
        if dependency_path_system_ids:
            parts.append(f"dependencyPathSystemIds: {', '.join(dependency_path_system_ids)}")
        if metadata.get("sourceTimestamp"):
            parts.append(f"sourceTimestamp: {metadata['sourceTimestamp'].isoformat()}")
        return "\n".join(parts)

    def _display_proposal(self, proposal: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for display proposal."""
        return {
            key: proposal.get(key)
            for key in [
                "memoryType",
                "title",
                "summary",
                "confidence",
                "systemIds",
                "symptomLabels",
                "causeLabels",
                "resolutionLabels",
                "incidentClass",
                "dependencyPathSystemIds",
                "sourceTimestamp",
                "evidenceReferences",
            ]
        }

    def _bounded_confidence(self, value: Any) -> float:
        """Internal helper for bounded confidence."""
        try:
            return max(0.0, min(1.0, float(value)))
        except (TypeError, ValueError):
            return 0.0

    def _unsupported_response(self, reason: str) -> dict[str, Any]:
        """Internal helper for unsupported response."""
        return {
            "status": "unsupported",
            "intent": "memoryCuration",
            "message": "The submitted report was not stored as long-term memory.",
            "answer": reason,
            "data": None,
            "toolTrace": [],
            "longTermMemoryProposals": [],
        }
