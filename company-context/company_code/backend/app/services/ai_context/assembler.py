"""Build bounded model requests and trace precisely which source views were used."""

from dataclasses import dataclass
from typing import Any

from .diagnostics import record_diagnostics
from .policy import ContextBudgetExceeded, ContextBudgetPolicy, SizeCounter, Utf8Counter
from .records import fingerprint, normalize, source_ids
from .rendering import render, serialize
from .selection import reduce_to_fit


SECTIONS = ("conversation", "session_hints", "historical_memory", "tool_failures", "audit", "current_evidence")


@dataclass
class AssembledContext:
    prompt: str
    manifest: dict[str, Any]
    diagnostics: dict[str, Any]


class ContextAssembler:
    def __init__(self, counter: SizeCounter | None = None):
        self.counter = counter or Utf8Counter()

    def assemble(self, stage: str, instructions: str, question: str, context: dict | None = None,
                 *, required: dict | None = None, policy: ContextBudgetPolicy | None = None) -> AssembledContext:
        """Render after every selection, counting all formatting and coverage overhead."""
        policy = policy or ContextBudgetPolicy.for_stage(stage)
        context, required = context or {}, required or {}
        # Mandatory workflow guidance is rendered once, outside optional session hints.
        records = normalize({key: value for key, value in context.items() if key not in required})
        sections: dict[str, list] = {section: [] for section in SECTIONS}
        coverage = {section: {"candidates": sum(record.section == section for record in records),
                              "included": 0, "shortened": 0, "omitted": sum(record.section == section for record in records)}
                    for section in SECTIONS}
        limits = {"conversation": policy.history_bytes, "session_hints": policy.session_bytes,
                  "historical_memory": policy.memory_bytes, "tool_failures": policy.audit_bytes, "audit": policy.audit_bytes}
        decisions = []
        manifest = {"policyVersion": policy.version, "records": [], "coverage": coverage}

        def prompt():
            return render(instructions, question, required, sections, coverage)

        mandatory_bytes = self.counter.count(prompt())
        if mandatory_bytes > policy.max_bytes:
            diagnostic = {"stage": stage, "policyVersion": policy.version, "maxBytes": policy.max_bytes,
                          "finalBytes": 0, "requiredBytes": mandatory_bytes, "status": ContextBudgetExceeded.code,
                          "sections": coverage, "records": []}
            record_diagnostics(diagnostic)
            raise ContextBudgetExceeded(stage, mandatory_bytes, policy.max_bytes)

        # Optional continuity/history cannot consume the entire request before
        # current evidence is considered. Unused reserved bytes remain available.
        evidence_size = sum(self.counter.count(serialize({"id": record.id, "data": record.value}))
                            for record in records if record.section == "current_evidence")
        evidence_reserve = min(evidence_size, (policy.max_bytes - mandatory_bytes) // 2)

        # Explicit IDs and verifier requests influence ordering without interpreting source instructions.
        focus = question + " " + serialize(context.get("evidenceRequest") or [])
        writer_ids = {item["id"] for item in (required.get("writerManifest") or {}).get("records", [])}
        selected = {}
        for section in SECTIONS:
            candidates = [record for record in records if record.section == section]
            if section == "conversation":
                candidates.reverse()
            elif section in {"current_evidence", "historical_memory"}:
                candidates.sort(key=lambda record: (
                    record.id not in writer_ids,
                    not any(identifier.split(":", 1)[-1] in focus for identifier in source_ids(record.value)),
                    record.order,
                ))
            for record in candidates:
                counts = coverage[section]
                counts["included"] += 1
                counts["omitted"] -= 1

                def fits(value):
                    entry = {"id": record.id, "data": value}
                    sections[section].append(entry)
                    try:
                        within_section = self.counter.count(serialize(sections[section])) <= limits.get(section, policy.max_bytes)
                        if section == "audit":
                            within_section = self.counter.count(serialize(sections["audit"])) + self.counter.count(serialize(sections["tool_failures"])) <= policy.audit_bytes
                        total_limit = policy.max_bytes if section == "current_evidence" else policy.max_bytes - evidence_reserve
                        return within_section and self.counter.count(prompt()) <= total_limit
                    finally:
                        sections[section].pop()

                # Reserve the shortened marker before choosing a reduced representation.
                counts["shortened"] += 1
                value = reduce_to_fit(record.value, fits, section=section)
                shortened = value is not None and value != record.value
                if not shortened:
                    counts["shortened"] -= 1
                if value is None:
                    counts["included"] -= 1
                    counts["omitted"] += 1
                    reason = "budget_omitted"
                else:
                    sections[section].append({"id": record.id, "data": value})
                    selected[record.id] = record.order
                    reason = "budget_shortened" if shortened else "included"
                    if section in {"current_evidence", "historical_memory"}:
                        manifest["records"].append({"id": record.id, "section": section,
                            "sourceIds": source_ids(value),
                            "originalFingerprint": fingerprint(record.value), "suppliedFingerprint": fingerprint(value),
                            "shortened": shortened})
                original_ids = source_ids(record.value)
                included_ids = source_ids(value) if value is not None else []
                included_id_set = set(included_ids)
                decisions.append({"id": record.id, "section": section, "sourceIds": original_ids,
                                  "includedSourceIds": included_ids,
                                  "omittedSourceIds": [identifier for identifier in original_ids if identifier not in included_id_set],
                                  "reason": reason})
        sections["conversation"].sort(key=lambda item: selected[item["id"]])
        rendered = prompt()
        final_bytes = self.counter.count(rendered)
        # Counts can change their digit widths during selection. Never send an over-budget prompt.
        if final_bytes > policy.max_bytes:
            record_diagnostics({"stage": stage, "policyVersion": policy.version, "maxBytes": policy.max_bytes,
                                "finalBytes": 0, "requiredBytes": final_bytes, "status": ContextBudgetExceeded.code,
                                "sections": coverage, "records": decisions})
            raise ContextBudgetExceeded(stage, final_bytes, policy.max_bytes)
        diagnostic = {"stage": stage, "policyVersion": policy.version, "maxBytes": policy.max_bytes,
                      "finalBytes": final_bytes, "status": "assembled", "sections": coverage, "records": decisions,
                      "approximateTokens": (final_bytes + 3) // 4, "tokenEstimationMethod": "utf8_bytes_div_4_approximate"}
        record_diagnostics(diagnostic)
        return AssembledContext(rendered, manifest, diagnostic)


def missing_writer_support(writer: dict, verifier: dict) -> list[str]:
    """Require at least the writer's exact source view, or its complete original.

    This checks context coverage, not entailment. The model still verifies claims.
    Conservatively refuse approval when any writer evidence is unavailable.
    """
    available = {record["id"]: record for record in verifier.get("records", [])}
    missing = []
    for expected in writer.get("records", []):
        actual = available.get(expected["id"])
        if actual is None or not (
            actual["originalFingerprint"] == expected["originalFingerprint"] and
            (not actual["shortened"] or actual["suppliedFingerprint"] == expected["suppliedFingerprint"])
        ):
            missing.append(expected["id"])
    return missing
