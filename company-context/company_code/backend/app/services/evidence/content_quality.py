"""Recognize document structure without discarding short operational facts.

Headings remain citation metadata. Legacy chunks may also contain an inline
heading prefix; inspect their body before deciding whether they answer a query.
"""

import re
from typing import Any


class EvidenceContentQuality:
    SECTION_TITLES = {
        "executive summary", "impact", "timeline", "root cause", "evidence",
        "resolution", "follow-up actions", "follow up actions", "lessons learned",
        "communication", "past incident report", "incident report", "table of contents",
    }
    DATE_OR_TIME = re.compile(
        r"(?:(?:date|time)\s*:\s*)?(?:\d{4}-\d{2}-\d{2}|"
        r"\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}|"
        r"\d{1,2}:\d{2}(?::\d{2})?(?:\s*(?:UTC|GMT))?)", re.IGNORECASE,
    )

    @staticmethod
    def normalize(text: str) -> str:
        return " ".join(str(text or "").split())

    @classmethod
    def body(cls, text: str, metadata: dict[str, Any] | None = None) -> str:
        """Strip only a known leading heading, keeping stored/cited text intact."""
        text = cls.normalize(text)
        metadata = metadata or {}
        headings = [cls.normalize(value) for value in metadata.get("headings") or [] if value]
        prefixes = [metadata.get("headingPrefix") or "", " > ".join(headings), " ".join(headings), *headings]
        for prefix in sorted(set(prefixes), key=len, reverse=True):
            prefix = cls.normalize(prefix)
            if prefix and text.casefold() == prefix.casefold():
                return ""
            if prefix and text.casefold().startswith(prefix.casefold() + " "):
                text = text[len(prefix):].strip()
        return text

    @classmethod
    def is_section_title(cls, text: str) -> bool:
        """Recover conventional report headings mislabelled as ordinary text."""
        title = cls.normalize(text).strip("# :")
        title = re.sub(r"^\d+(?:\.\d+)*[.)]?\s+", "", title)
        return title.casefold() in cls.SECTION_TITLES

    @classmethod
    def is_structural_only(cls, text: str, metadata: dict[str, Any] | None = None) -> bool:
        lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]
        if not lines or all(
            re.fullmatch(r"#+\s+.+", line) or re.fullmatch(r"Table\s+\d+:", line, re.IGNORECASE)
            for line in lines
        ):
            return True
        body = cls.body(text, metadata)
        return not body or cls.is_section_title(body)

    @classmethod
    def is_context_only(cls, text: str, metadata: dict[str, Any] | None = None) -> bool:
        """Dates and empty field labels need neighboring content for ordinary search."""
        body = cls.body(text, metadata)
        return bool(cls.DATE_OR_TIME.fullmatch(body) or re.fullmatch(r"[\w /()-]{1,60}:\s*", body))

    @classmethod
    def heading_prefix(cls, headings: list[str]) -> str:
        """Keep one local heading for search context rather than repeating the full path."""
        if not headings:
            return ""
        heading = cls.normalize(headings[-1])
        # An outer annex heading is often inherited by unrelated embedded reports.
        if len(heading) > 120 or re.match(r"^(?:\d+[.)]?\s+)?(?:annex|appendix)\b", heading, re.IGNORECASE):
            return ""
        return heading
