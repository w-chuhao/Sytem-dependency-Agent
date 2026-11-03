"""Deterministic query hints; inferred hints never become access or lifecycle filters."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class EvidenceRetrievalIntent:
    query: str
    system_ids: tuple[str, ...]
    filters: tuple[tuple[str, str], ...]
    exact_terms: tuple[str, ...]
    source_id: str | None = None

    @classmethod
    def build(cls, query: str, system_ids: list[str], filters: dict[str, str],
              source_id: str | None = None) -> "EvidenceRetrievalIntent":
        systems = tuple(dict.fromkeys(str(value).strip() for value in system_ids if str(value).strip()))
        # Technical identifiers, dotted configuration keys/versions, and explicitly
        # quoted component names are useful exact hints. Ordinary prose is not.
        terms = re.findall(r"(?<![\w.-])[\w]+(?:[-_.:/][\w]+)+(?![\w-]|\.[\w])|\b[A-Z]{2,}\d+\b", query)
        terms += re.findall(r'[`"]([^`"\n]{1,100})[`"]', query)
        terms += list(systems)
        return cls(query, systems, tuple(sorted(filters.items())), tuple(dict.fromkeys(
            value.casefold() for value in terms if len(value) <= 100
        ))[:32], source_id)

    def matched_terms(self, text: str) -> list[str]:
        """Match complete identifiers, so E-123 cannot boost E-1234."""
        return [term for term in self.exact_terms if re.search(
            r"(?<![\w.-])" + re.escape(term) + r"(?![\w-]|\.[\w])", text, re.IGNORECASE
        )]

    def diagnostics(self) -> dict:
        return {"query": self.query, "systemIds": list(self.system_ids), "sourceId": self.source_id,
                "filters": dict(self.filters), "exactTerms": list(self.exact_terms)}
